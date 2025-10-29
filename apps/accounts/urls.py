# apps\accounts\urls.py
from django.urls import path
from . import views_auth, views_pay
from django.contrib.auth import views as auth_views
from django.views.generic import TemplateView
from .views_auth import AccountDeleteView

app_name = 'accounts'

urlpatterns = [
    path('signup/', views_auth.signup, name='signup'),
    path("verify/<uidb64>/<token>/", views_auth.verify_email, name="verify"),
    
    path("mypage/", views_auth.profile_view, name="profile_view"),
    path("mypage/update/", views_auth.profile_update, name="profile_update"), 
    # Stripe関連
    path("subscribe/", views_pay.create_checkout_session, name="subscribe"),
    path("billing-portal/", views_pay.billing_portal, name="billing_portal"),
    path("stripe/webhook/", views_pay.stripe_webhook, name="stripe_webhook"),
    path("success/", views_pay.success, name="success"),
    path("cancel/", views_pay.cancel, name="cancel"),
    # パスワード変更（ログイン必須）
    path("password_change/",
        auth_views.PasswordChangeView.as_view(
            template_name="accounts/password_change.html",
            success_url="/accounts/password_change/done/",
        ),
        name="password_change",
    ),
    path("password_change/done/",
        auth_views.PasswordChangeDoneView.as_view(
            template_name="accounts/password_change_done.html",
        ),
        name="password_change_done",
    ),
    # パスワードリセット関連
    path("password_reset/", auth_views.PasswordResetView.as_view(
        template_name="accounts/password_reset.html",
        email_template_name="accounts/password_reset_email.txt",
        subject_template_name="accounts/password_reset_subject.txt",
        success_url="/accounts/password_reset/done/"
    ), name="password_reset"),

    path("password_reset/done/", auth_views.PasswordResetDoneView.as_view(
        template_name="accounts/password_reset_done.html"
    ), name="password_reset_done"),

    path("reset/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(
        template_name="accounts/password_reset_confirm.html",
        success_url="/accounts/reset/done/"
    ), name="password_reset_confirm"),

    path("reset/done/", auth_views.PasswordResetCompleteView.as_view(
        template_name="accounts/password_reset_complete.html"
    ), name="password_reset_complete"),
    # アカウント登録解除
    path("delete/", AccountDeleteView.as_view(), name="account_delete"),
    path("delete/done/",
        TemplateView.as_view(template_name="accounts/account_delete_done.html"),
        name="account_delete_done",
    ),
]