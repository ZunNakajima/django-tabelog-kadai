#nagoyameshi\apps\reviews\admin.py
from django import forms
from django.utils.html import format_html
from django.contrib import admin
from .models import Review, ReviewLike, ReviewReport, ReportStatus
from import_export.admin import ImportExportModelAdmin
from .resources import ReviewResource

# Register your models here.
# ------ 共通: Review の選択肢ラベル ------
# class ReviewChoiceField(forms.ModelChoiceField):
#   def label_from_instance(self, obj: Review) -> str:
#     # 例: [473] らーめんドラゴン / [12] test_user1 / ★5
#     return f"[{obj.restaurant_id}] {obj.restaurant.name} / " \
#       f"[{obj.user_id}] {obj.user.username} / ★{obj.rating}"

# ------ ReviewReport 用フォーム ------
# class ReviewReportAdminForm(forms.ModelForm):
#   # select_related で店名・ユーザー名アクセス時のN+1を防ぐ
#   review = ReviewChoiceField(
#     queryset=Review.objects.select_related("restaurant", "user").all()
#   )
#   class Meta:
#     model = ReviewReport
#     fields = "__all__"

# ------ ReviewLike 用フォーム ------
# class ReviewLikeAdminForm(forms.ModelForm):
#     review = ReviewChoiceField(
#         queryset=Review.objects.select_related("restaurant", "user").all()
#     )

#     class Meta:
#         model = ReviewLike
#         fields = "__all__"

# ------ 共通: よく使う絞り込み・検索 ------
class CreatedUpdatedReadonly(admin.ModelAdmin):
    def get_readonly_fields(self, request, obj=None):
        """
        モデルに存在する created_at / updated_at を readonly に追加しつつ、
        サブクラス側の readonly_fields も尊重してマージする。
        """
        # まずはサブクラスで定義された readonly_fields を取得
        base = list(super().get_readonly_fields(request, obj))  # ← ここがポイント
        # モデルに存在するかチェックして動的に足す
        field_names = {f.name for f in self.model._meta.get_fields()}
        for name in ("created_at", "updated_at"):
            if name in field_names and name not in base:
                base.append(name)
        return tuple(base)

# ------ Review ------
@admin.register(Review)
class ReviewAdmin(ImportExportModelAdmin, CreatedUpdatedReadonly):
    #CSV取込のためのコード
    resource_class = ReviewResource

    # 取り扱うフォーマット（CSVのみ許可にしたい場合）
    def get_import_formats(self):
        from import_export.formats.base_formats import CSV
        return [CSV]

    def get_export_formats(self):
        from import_export.formats.base_formats import CSV
        return [CSV]
    #ここまで（CSV取込のためのコード）

    list_display = (
        "id", "restaurant", "user", "rating",
        "is_published", "is_draft",
        "like_count", "report_count",
        "created_at",
    )
    list_filter = (
        "is_published", "is_draft",
        "rating", "price_range",
        ("created_at", admin.DateFieldListFilter),
    )
    search_fields = ("title", "body", "user__username", "restaurant__name")
    autocomplete_fields = ("restaurant", "user")
    ordering = ("-created_at",)
    date_hierarchy = "created_at"

    fieldsets = (
        (None, {
            "fields": (
                ("restaurant", "user"),
                ("rating", "price_range"),
                "title", "body",
            )
        }),
        ("公開設定", {"fields": (("is_published", "is_draft"),)}),
        ("メタ", {"fields": (("like_count", "report_count"), "created_at", "updated_at")}),
    )
    #読み取り専用
    readonly_fields = ("like_count", "report_count")

    # パフォーマンス: 一覧で related をまとめて取得
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related("restaurant", "user")

    # 一括操作（公開/非公開/下書き切替）
    @admin.action(description="選択したレビューを『公開』にする")
    def make_published(self, request, queryset):
        updated = queryset.update(is_published=True, is_draft=False)
        self.message_user(request, f"{updated} 件を公開にしました。")

    @admin.action(description="選択したレビューを『非公開』にする")
    def make_unpublished(self, request, queryset):
        updated = queryset.update(is_published=False)
        self.message_user(request, f"{updated} 件を非公開にしました。")

    @admin.action(description="選択したレビューを『下書き』にする")
    def make_draft(self, request, queryset):
        updated = queryset.update(is_draft=True, is_published=False)
        self.message_user(request, f"{updated} 件を下書きにしました。")

    actions = ["make_published", "make_unpublished", "make_draft"]


# ------ ReviewLike ------
@admin.register(ReviewLike)
class ReviewLikeAdmin(CreatedUpdatedReadonly):
    #form = ReviewLikeAdminForm
    list_display = ("id", "review", "user", "created_at")
    list_filter = (("created_at", admin.DateFieldListFilter),)
    search_fields = ("review__title", "review__body", "user__username", "review__restaurant__name")
    autocomplete_fields = ("review", "user")
    ordering = ("-created_at",)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related("review__restaurant", "user")


# ------ ReviewReport ------
@admin.register(ReviewReport)
class ReviewReportAdmin(CreatedUpdatedReadonly):
    #form = ReviewReportAdminForm
    list_display = ("id", "review", "user", "status", "handled_by", "handled_at", "created_at")
    list_filter = ("status", ("created_at", admin.DateFieldListFilter))
    search_fields = ("reason", "review__title", "review__body", "user__username", "review__restaurant__name")
    autocomplete_fields = ("review", "user", "handled_by")
    ordering = ("-created_at",)

    fieldsets = (
        (None, {"fields": ("review", "user", "reason")}),
        ("対応", {"fields": ("status", "handled_by", "handled_at")}),
        ("メタ", {"fields": ("created_at", "updated_at")}),
    )

    # ステータス一括変更
    @admin.action(description="選択した通報を『確認中』にする")
    def set_under_review(self, request, queryset):
        n = queryset.update(status=ReportStatus.UNDER_REVIEW)
        self.message_user(request, f"{n} 件を確認中にしました。")

    @admin.action(description="選択した通報を『措置済』にする")
    def set_accepted(self, request, queryset):
        n = queryset.update(status=ReportStatus.ACCEPTED)
        self.message_user(request, f"{n} 件を措置済にしました。")

    @admin.action(description="選択した通報を『却下』にする")
    def set_rejected(self, request, queryset):
        n = queryset.update(status=ReportStatus.REJECTED)
        self.message_user(request, f"{n} 件を却下にしました。")

    actions = ["set_under_review", "set_accepted", "set_rejected"]

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related("review__restaurant", "user", "handled_by")