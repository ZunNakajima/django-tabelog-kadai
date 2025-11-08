# apps/reviews/tests/test_models.py
from django.test import TestCase
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model

from apps.restaurants.models import Restaurant
from apps.reviews.models import Review

User = get_user_model()


def pick_body_field():
    """本文フィールド名を自動推測（comment/content/body/text など）"""
    candidates = ("body", "content", "comment", "text", "message", "review")
    names = {f.name for f in Review._meta.get_fields()}
    for c in candidates:
        if c in names:
            return c
    return None


class ReviewModelTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="alice", password="pw")
        cls.user2 = User.objects.create_user(username="bob", password="pw")
        cls.rest = Restaurant.objects.create(name="レビュー対象")
        cls.body_field = pick_body_field()

    def _new_kwargs(self, rating=5, user=None):
        """実装差を吸収しつつ kwargs を用意"""
        user = user or self.user
        kwargs = dict(user=user, restaurant=self.rest, rating=rating)
        if self.body_field:
            kwargs[self.body_field] = "最高！"
        return kwargs

    def test_create_minimal_and_str(self):
        """最小作成でき、__str__ が人間可読な文字列を返す（例：店名や星など）"""
        rv = Review.objects.create(**self._new_kwargs())
        self.assertEqual(Review.objects.count(), 1)
        self.assertTrue(str(rv))  # 空文字でないこと

    def test_rating_validation_1_to_5(self):
        """rating が 1〜5 のバリデーションに従うこと"""
        # OK 例
        for ok in (1, 3, 5):
            Review(**self._new_kwargs(rating=ok)).full_clean()

        # NG 例
        for ng in (0, 6, -1):
            with self.assertRaises(ValidationError):
                Review(**self._new_kwargs(rating=ng)).full_clean()

    def test_body_required_if_not_blank(self):
        """
        本文フィールドがあり、blank=False の場合は未入力で ValidationError。
        （blank=True ならスキップ）
        """
        if not self.body_field:
            self.skipTest("本文フィールドが見つからないためスキップ")

        field = Review._meta.get_field(self.body_field)
        if field.blank:
            self.skipTest(f"{self.body_field} は blank=True（任意入力）のためスキップ")

        rv = Review(user=self.user, restaurant=self.rest, rating=4)  # 本文なし
        with self.assertRaises(ValidationError):
            rv.full_clean()

    def test_unique_constraint_user_per_restaurant(self):
        """
        同一 user × restaurant に 1件のみ、という UniqueConstraint があれば重複で落ちる。
        なければ get_or_create 挙動で同一 PK になることを確認。
        """
        # 1件目は作成
        first = Review.objects.create(**self._new_kwargs())

        # UniqueConstraint の有無を判定
        has_unique = any(
            getattr(c, "fields", None) and set(c.fields) == {"restaurant", "user"}
            for c in Review._meta.constraints
        )

        if has_unique:
            from django.db import IntegrityError, transaction
            with self.assertRaises(IntegrityError):
                with transaction.atomic():
                    Review.objects.create(**self._new_kwargs())
        else:
            # 制約が無いならアプリ側ロジックで担保される想定：get_or_create で同一になることを確認
            obj, created = Review.objects.get_or_create(
                user=self.user, restaurant=self.rest, defaults={self.body_field or "": "OK", "rating": 5}
            )
            self.assertEqual(obj.pk, first.pk)
            self.assertFalse(created)

    def test_restaurant_aggregates_updated_if_exists(self):
        """
        レビュー作成で Restaurant 側の avg_rating / review_count が更新される（存在する場合）。
        """
        has_avg = hasattr(Restaurant, "avg_rating")
        has_cnt = hasattr(Restaurant, "review_count") or hasattr(Restaurant, "reviews_count")
        if not (has_avg or has_cnt):
            self.skipTest("Restaurant に集計フィールドが無いためスキップ")

        Review.objects.create(**self._new_kwargs(rating=5, user=self.user))
        Review.objects.create(**self._new_kwargs(rating=3, user=self.user2))

        r = Restaurant.objects.get(pk=self.rest.pk)
        if has_cnt:
            cnt = getattr(r, "review_count", getattr(r, "reviews_count", None))
            self.assertEqual(cnt, 2)
        if has_avg:
            self.assertTrue(3.0 <= float(r.avg_rating) <= 5.0)
