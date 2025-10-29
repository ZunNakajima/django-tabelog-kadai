# apps/accounts/admin.py
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import Profile
# from django.contrib.auth.admin import UserAdmin
# from django.contrib.auth.models import User

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "display_name", "is_paid_member", "subscription_status",
                    "current_period_end", "stripe_customer_id")
    search_fields = ("user__username", "user__email",
                    "stripe_customer_id", "stripe_subscription_id")
    list_filter = ("is_paid_member", "subscription_status")
    ordering = ("-is_paid_member", "-current_period_end")
    list_per_page = 50
    date_hierarchy = "current_period_end"
    autocomplete_fields = ("user",)  # ユーザー選択が楽に

    # Stripeと実態の乖離を避けるため、基本は読み取り専用に
    # 一時的に編集したいのであれば、一時的に下記をコメントアウトする。
    readonly_fields = ("stripe_customer_id", "stripe_subscription_id",
                    "subscription_status", "current_period_end")

    # （テスト/サポート用）ワンクリック切替アクション
    @admin.action(description="選択を無料会員にする（手動）")
    def mark_free(self, request, queryset):
        queryset.update(is_paid_member=False, subscription_status="inactive")

    @admin.action(description="選択を有料会員にする（手動/テスト）")
    def mark_paid(self, request, queryset):
        queryset.update(is_paid_member=True, subscription_status="active")

    actions = ["mark_free", "mark_paid"]


# User 画面でも Profile を一緒に編集できるように Inline 追加（便利）
class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    fk_name = "user"
    extra = 0
    readonly_fields = ("stripe_customer_id", "stripe_subscription_id",
                    "subscription_status", "current_period_end")


# 既存のUserAdminを継承してカスタマイズ
User = get_user_model()

# 既定の登録を解除
try:
    admin.site.unregister(User)
except admin.sites.NotRegistered:
    pass

class CustomUserAdmin(BaseUserAdmin):
    inlines = (ProfileInline,)
    list_display = (
        "username", "email", "first_name", "last_name",
        "is_staff", "is_superuser", "is_active"
    )
    list_filter = ("is_staff", "is_superuser", "is_active")

admin.site.register(User, CustomUserAdmin)