# apps\accounts\views_pay.py
import stripe
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from datetime import datetime
from django.utils import timezone as djtz
from django.views.decorators.csrf import csrf_exempt

stripe.api_key = settings.STRIPE_SECRET_KEY
ACTIVE_STATUSES = {"trialing", "active", "past_due"}

# current_period_endをの値を取得する関数う
def _get_cpe(sub: dict):
    """
    Subscription から current_period_end の epoch 秒を取得。
    Flexible Billing で items 側に入るケースも吸収する。
    """
    cpe = sub.get("current_period_end")
    if not cpe:
        try:
            items = sub.get("items", {}).get("data", [])
            if items:
                cpe = items[0].get("current_period_end")
        except Exception:
            pass
    return cpe

@login_required
def create_checkout_session(request):
    profile = request.user.profile

    # すでに有効なサブスクがあるなら Checkout を作らずポータルへ
    if profile.stripe_subscription_id and profile.subscription_status in ACTIVE_STATUSES:
        return redirect(reverse("accounts:billing_portal"))

    if not profile.stripe_customer_id:
        customer = stripe.Customer.create(email=request.user.email)
        profile.stripe_customer_id = customer.id
        profile.save()

    session = stripe.checkout.Session.create(
        mode="subscription",
        customer=profile.stripe_customer_id,
        line_items=[{"price": settings.STRIPE_PRICE_ID, "quantity": 1}],
        success_url=request.build_absolute_uri(reverse("accounts:success")),
        cancel_url=request.build_absolute_uri(reverse("accounts:cancel")),
    )
    return redirect(session.url)

def success(request): return render(request, "accounts/success.html")
def cancel(request):  return render(request, "accounts/cancel.html")

@login_required
def billing_portal(request):
    session = stripe.billing_portal.Session.create(
        customer=request.user.profile.stripe_customer_id,
        return_url=request.build_absolute_uri(reverse("accounts:profile_view")),
    )
    return redirect(session.url)

@csrf_exempt
def stripe_webhook(request):
    payload = request.body
    sig = request.META.get("HTTP_STRIPE_SIGNATURE")

    try:
        event = stripe.Webhook.construct_event(
            payload, sig, settings.STRIPE_WEBHOOK_SECRET
        )
    except Exception:
        return HttpResponse(status=400)

    et = event["type"]
    data = event["data"]["object"]

    # 1) Checkout 完了（最初の購読確定）
    if et == "checkout.session.completed":
        # session["subscription"] から Subscription を取る
        sub_id = data.get("subscription")
        cust_id = data.get("customer")
        if sub_id and cust_id:
            sub = stripe.Subscription.retrieve(sub_id)
            _upsert_profile_from_subscription(cust_id, sub)

    # 2) サブスクが作成/更新（ステータス変更や更新日延長など）
    elif et in ("customer.subscription.created", "customer.subscription.updated"):
        sub = data  # そのまま subscription オブジェクト
        cust_id = sub.get("customer")
        # print("cust_id=", cust_id)  # テスト用
        # print("subの中身は", sub)  # テスト用

        # Stripeの仕様によって cancel_at_period_end=False の代わりに cancel_at に日時が入ることがある
        will_cancel = (
            bool(sub.get("cancel_at"))                # ← cancel_at がセットされている場合
            or bool(sub.get("canceled_at"))           # ← すでにキャンセル日時が入っている場合
            or bool(sub.get("cancel_at_period_end"))  # ← 通常のフラグ
            or sub.get("status") in {"canceled", "incomplete_expired", "unpaid"}
        )

        if cust_id:
            if will_cancel:
                print("キャンセル予約を検知 → 即停止します")  # デバッグログ
                sub["status"] = "canceled"  # 強制的に canceled 扱いにする
                _deactivate_subscription(cust_id, sub)  # 即停止
            else:
                print("サブスクリプション継続中（アップデート）")  # デバッグログ
                _upsert_profile_from_subscription(cust_id, sub)

    # 3) サブスクが終了/キャンセル
    elif et in ("customer.subscription.deleted",):
        sub = data
        cust_id = sub.get("customer")
        if cust_id:
            _deactivate_subscription(cust_id, sub)

    # 4) 予備：請求書支払い成功（環境によってはこれが“確定イベント”になる）
    elif et in ("invoice.paid", "invoice.payment_succeeded"):
        inv = data
        cust_id = inv.get("customer")
        sub_id = inv.get("subscription")
        if cust_id and sub_id:
            sub = stripe.Subscription.retrieve(sub_id)
            _upsert_profile_from_subscription(cust_id, sub)

    return HttpResponse(status=200)

def _upsert_profile_from_subscription(customer_id, sub):
    """
    customer_id と subscription オブジェクトから Profile を更新。
    """
    from .models import Profile
    from django.utils import timezone as djtz
    from datetime import datetime

    profile = Profile.objects.filter(stripe_customer_id=customer_id).first()

    # 念のため：見つからないケース（古いデータ等）は Customer から email を辿ってユーザー特定
    if not profile:
        try:
            cust = stripe.Customer.retrieve(customer_id)
            from django.contrib.auth import get_user_model
            User = get_user_model()
            user = User.objects.filter(email__iexact=cust.get("email", "")).first()
            if user:
                profile = getattr(user, "profile", None)
        except Exception:
            profile = None

    # Profile があれば更新
    if profile:
        profile.stripe_subscription_id = sub.get("id") or profile.stripe_subscription_id
        status = sub.get("status") or "inactive"
        profile.subscription_status = status
        profile.is_paid_member = (status == "active")

        cpe = _get_cpe(sub)
        if cpe:
            # UTC の epoch を aware な datetime へ
            dt = datetime.fromtimestamp(int(cpe), tz=djtz.utc)
            profile.current_period_end = dt

        profile.save()

def _deactivate_subscription(customer_id, sub):
    from .models import Profile
    from django.utils import timezone as djtz
    from datetime import datetime

    status = sub.get("status", "canceled")
    updates = {
        "subscription_status": status,
        "is_paid_member": False,
    }

    cpe = _get_cpe(sub)
    # print(sub)
    if cpe:
        updates["current_period_end"] = datetime.fromtimestamp(int(cpe), tz=djtz.utc)
    # ここで else: を付けず、未提供なら current_period_end を触らない（保持）

    Profile.objects.filter(stripe_customer_id=customer_id).update(**updates)