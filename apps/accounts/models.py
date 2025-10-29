# nagoyameshi\apps\accounts\models.py
from django.conf import settings
from django.db import models

class Profile(models.Model):
    """ User と 1対1 の紐づけ。on_delete=models.CASCADE でユーザー削除時にProfileも削除。
    request.user.profile のように参照できる"""
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    """Stripe 上の Customer ID（例: cus_***）を保存。
    初回 Checkout 前後で発行し、以後の課金情報の起点になる。
    blank=True, null=True は「フォームでもDBでも未設定を許容」。初期は空のため。"""
    stripe_customer_id = models.CharField(max_length=255, blank=True, null=True)
    """現在（または直近）の Subscription ID（例: sub_***）。
    解約済みや未契約の期間は空でOK。Webhook で更新する。"""
    stripe_subscription_id = models.CharField(max_length=255, blank=True, null=True)
    """アプリ側の高速チェック用フラグ。実態は Stripe の subscription_status に依存するが、
    テンプレートやデコレータで毎回文字列比較をしないためのキャッシュ的ブール値。
    Webhook で active→True / canceled→False に同期。"""
    is_paid_member = models.BooleanField(default=False)
    """Stripe のサブスク状態（active, trialing, past_due, canceled など）を保存。
    画面表示（「更新日」「請求失敗」などの説明）に使えます。既定値は 'inactive'（未加入）。"""
    subscription_status = models.CharField(max_length=50, default='inactive')
    """Stripe の 現在の課金期間終了日時（UTC を timezone-aware に変換して保存）。
    「次回更新日まであと○日」を出したり、支払い状態のヘルスチェックに使う。"""
    current_period_end = models.DateTimeField(blank=True, null=True)
    """任意の表示名。プロフィール編集画面のサンプル用に1つ置いておく。"""
    display_name = models.CharField(max_length=150, blank=True)

    """Stripe のIDで検索する場面（Webhook処理）が多いので、索引を貼っておく"""
    class Meta:
      indexes = [
          models.Index(fields=['stripe_customer_id']),
          models.Index(fields=['stripe_subscription_id']),
      ]
    
    """管理画面やシェルでの見え方を分かりやすくするための表現。"""
    def __str__(self):
        return f"{self.user} ({'PAID' if self.is_paid_member else 'FREE'})"
