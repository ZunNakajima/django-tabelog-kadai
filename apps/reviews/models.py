#nagoyameshi\apps\reviews\models.py
from django.conf import settings
from django.db import models, transaction
from django.db.models import Q, Avg, Count
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.core.validators import MinValueValidator, MaxValueValidator
from django.apps import apps as django_apps

# 本体（★評価・本文・公開/下書き・訪問日・価格帯）
class PriceRange(models.TextChoices):
    CHEAP = "cheap", "〜1,000円"
    MID   = "mid",   "1,000〜3,000円"
    HIGH  = "high",  "3,000円〜"

class Review(models.Model):
    #restaurants.Restaurant
    restaurant = models.ForeignKey(
        "restaurants.Restaurant", on_delete=models.CASCADE,
        related_name="reviews", db_index=True, verbose_name="店舗"
    )
    #settings.AUTH_USER_MODEL
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="reviews", db_index=True, verbose_name="ユーザー"
    )
    #ratingは1〜5 に限定（Min/MaxValueValidator）。検索・並び替えに備えて index 付け。
    rating = models.IntegerField(
        choices=[(i, f"★{i}") for i in range(1, 6)],
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        default=3,
        verbose_name="評価(★1～5)",
    )
    # rating = models.SmallIntegerField(
    #     validators=[MinValueValidator(1), MaxValueValidator(5)],
    #     verbose_name="評価(★1〜5)", db_index=True
    # )
    #title / body：本文の文字数制限はフォーム側で入れる想定（モデルは柔軟）。
    title = models.CharField("タイトル", max_length=80, blank=True)
    body = models.TextField("本文")
    #visited_at：訪問日（並び替え・絞り込みの軸にできる）。
    visited_at = models.DateField("訪問日", null=True, blank=True)
    #price_range：TextChoices（表示名つき）。マスタを別表にせず軽量運用。
    price_range = models.CharField("価格帯", max_length=10, choices=PriceRange.choices, blank=True)

    # is_published（公開）と is_draft（下書き）の 同時True禁止 を CheckConstraint で担保。
    is_published = models.BooleanField("公開", default=True)
    is_draft = models.BooleanField("下書き", default=False)

    # デノーマライズ（一覧高速化用）like_count / report_count：正規化違反だが、表示の速さ最優先のため採用。値はシグナルで再集計して常に正を保つ。
    like_count = models.PositiveIntegerField("いいね数", default=0)
    report_count = models.PositiveIntegerField("通報数", default=0)

    created_at = models.DateTimeField("作成日時", auto_now_add=True)
    updated_at = models.DateTimeField("更新日時", auto_now=True)

    class Meta:
        verbose_name = "レビュー"
        verbose_name_plural = "レビューs"
        #UniqueConstraint(['restaurant','user']) で 1ユーザー×1店舗＝1レビュー を強制。
        constraints = [
            models.UniqueConstraint(
                fields=["restaurant", "user"],
                name="uniq_review_per_user_per_restaurant",
            ),
            models.CheckConstraint(
                check=~(Q(is_published=True) & Q(is_draft=True)),
                name="review_not_both_published_and_draft",
            ),
        ]
        #よく使う並び替え/フィルタに合わせて複合index（restaurant,-created_at など）
        indexes = [
            models.Index(fields=["restaurant", "-created_at"]),
            models.Index(fields=["user", "-created_at"]),
            models.Index(fields=["rating", "-created_at"]),
        ]
        ordering = ["-created_at"]

    def __str__(self):
        # 例: [店:3] らーめんドラゴン / [u:5] taro / ★4
        return f"[{self.restaurant_id}] {self.restaurant.name} / " \
                f"[{self.user_id}] {self.user.username} / ★{self.rating}"


# 1ユーザー=1票の「いいね」
class ReviewLike(models.Model):
    review = models.ForeignKey(
        Review, on_delete=models.CASCADE, related_name="likes", verbose_name="レビュー"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="review_likes", verbose_name="ユーザー"
    )
    #作成日時を保持：将来「最近いいねされた順」などで利用可。
    created_at = models.DateTimeField("作成日時", auto_now_add=True)

    class Meta:
        verbose_name = "レビューいいね"
        verbose_name_plural = "レビューいいね"
        #('review','user') の UniqueConstraint により 一人一票。
        constraints = [
            models.UniqueConstraint(
                fields=["review", "user"], name="uniq_like_per_user_per_review"
            )
        ]
        indexes = [
            models.Index(fields=["review", "-created_at"]),
            models.Index(fields=["user", "-created_at"]),
        ]

    def __str__(self):
        return f"Like u={self.user_id} r={self.review_id}"

class ReportStatus(models.TextChoices):
    RECEIVED = "received", "受付"
    UNDER_REVIEW = "under_review", "確認中"
    ACCEPTED = "accepted", "措置済"
    REJECTED = "rejected", "却下"

# 通報（受付→確認中→措置済/却下）
class ReviewReport(models.Model):
    review = models.ForeignKey(
        Review, on_delete=models.CASCADE, related_name="reports", verbose_name="レビュー"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="review_reports", verbose_name="通報者"
    )
    reason = models.TextField("理由", max_length=500)
    # status：received → under_review → accepted/rejected の運用を想定。
    status = models.CharField(
        "ステータス", max_length=20, choices=ReportStatus.choices, default=ReportStatus.RECEIVED
    )
    # limit_choices_to={"is_staff": True} でスタッフのみ選択可。
    handled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="handled_review_reports",
        verbose_name="対応者(スタッフ)", limit_choices_to={"is_staff": True},
    )
    handled_at = models.DateTimeField("対応日時", null=True, blank=True)
    created_at = models.DateTimeField("作成日時", auto_now_add=True)
    updated_at = models.DateTimeField("更新日時", auto_now=True)

    class Meta:
        verbose_name = "レビュー通報"
        verbose_name_plural = "レビュー通報"
        #同一ユーザーが同一レビューを重複通報できないよう UniqueConstraint(['review','user'])
        constraints = [
            models.UniqueConstraint(
                fields=["review", "user"], name="uniq_report_per_user_per_review"
            )
        ]
        indexes = [
            models.Index(fields=["review", "status", "-created_at"]),
            models.Index(fields=["user", "-created_at"]),
        ]

    def __str__(self):
        return f"Report u={self.user_id} r={self.review_id} ({self.status})"

# ---- 集計ユーティリティ & シグナル ----

#モジュール直 import を避け、循環 import を防止
def _get_restaurant_model():
    return django_apps.get_model("restaurants", "Restaurant")

#店舗の平均評価とレビュー件数を再計算
def recalc_restaurant_review_stats(restaurant_id: int):
    Restaurant = _get_restaurant_model()
    agg = (Review.objects
          .filter(restaurant_id=restaurant_id, is_published=True, is_draft=False)
          .aggregate(avg=Avg("rating"), cnt=Count("id")))
    avg_1 = round(float(agg["avg"] or 0.0), 1)
    cnt = agg["cnt"] or 0
    with transaction.atomic():
        Restaurant.objects.filter(id=restaurant_id).update(avg_rating=avg_1, review_count=cnt)

#Review.like_count を再計算。
def _recalc_like_count(review_id: int):
    cnt = ReviewLike.objects.filter(review_id=review_id).count()
    Review.objects.filter(id=review_id).update(like_count=cnt)

#Review.report_count を再計算。
def _recalc_report_count(review_id: int):
    cnt = ReviewReport.objects.filter(review_id=review_id).count()
    Review.objects.filter(id=review_id).update(report_count=cnt)

#レビューが追加・編集・削除されるたびに店舗の平均評価とレビュー件数を再計算。
@receiver([post_save, post_delete], sender=Review)
def _review_changed(sender, instance: Review, **kwargs):
    recalc_restaurant_review_stats(instance.restaurant_id)

#いいね数が変わるたびに Review.like_count を再計算
@receiver([post_save, post_delete], sender=ReviewLike)
def _review_like_changed(sender, instance: ReviewLike, **kwargs):
    _recalc_like_count(instance.review_id)

#通報が増減するたびに Review.report_count を再計算
@receiver([post_save, post_delete], sender=ReviewReport)
def _review_report_changed(sender, instance: ReviewReport, **kwargs):
    _recalc_report_count(instance.review_id)
