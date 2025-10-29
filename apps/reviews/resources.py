# apps/reviews/resources.py
from import_export import resources, fields
from import_export.widgets import ForeignKeyWidget
from django.contrib.auth import get_user_model
from apps.restaurants.models import Restaurant
from .models import Review

User = get_user_model()

class ReviewResource(resources.ModelResource):
    # 店舗は ID で I/O
    restaurant_id = fields.Field(
        column_name="restaurant_id",
        attribute="restaurant",
        widget=ForeignKeyWidget(Restaurant, "id"),
    )
    # ユーザーは username で I/O
    username = fields.Field(
        column_name="username",
        attribute="user",
        widget=ForeignKeyWidget(User, "username"),
    )

    # 参考表示用（エクスポート専用）
    restaurant_name = fields.Field(column_name="restaurant_name", readonly=True)

    def dehydrate_restaurant_name(self, obj: Review) -> str:
        return obj.restaurant.name if obj.restaurant_id else ""

    # 集計列は出力のみ
    like_count = fields.Field(column_name="like_count", attribute="like_count", readonly=True)
    report_count = fields.Field(column_name="report_count", attribute="report_count", readonly=True)

    class Meta:
        model = Review
        # 共通の列構成
        fields = (
            "id",
            "restaurant_id", "restaurant_name",
            "username",
            "rating", "title", "body",
            "price_range",
            "is_published", "is_draft",
            "like_count", "report_count",
            "created_at", "updated_at",
        )
        export_order = fields

        # 本来は id をキーとするが、カスタム get_instance で複合キーに差し替える
        import_id_fields = ("id",)

        skip_unchanged = True
        report_skipped = True

    # --- 複合キー (restaurant_id + username) で既存レビューを特定 ---
    def get_instance(self, instance_loader, row):
        rest_id = row.get("restaurant_id")
        uname = row.get("username")
        if rest_id and uname:
            try:
                return Review.objects.get(restaurant_id=rest_id, user__username=uname)
            except Review.DoesNotExist:
                return None
        return None
