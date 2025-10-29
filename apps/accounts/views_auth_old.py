# nagoyameshi\apps\accounts\views_auth.py
from django.contrib import messages
from django.contrib.auth import login, logout as auth_logout, get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.sites.shortcuts import get_current_site
from django.core.mail import send_mail
from django.http import HttpResponse
from django.shortcuts import render, redirect
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from .forms import SignupForm
from .tokens import email_verification_token
from django.conf import settings
from django.utils.decorators import method_decorator
from django.views import View
import stripe
from .forms import AccountDeleteForm
from .models import Profile 
from django.core.mail import EmailMultiAlternatives
from email.header import Header

User = get_user_model()

def signup(request):
    if request.method == "POST":
        form = SignupForm(request.POST)
        if form.is_valid():
            # 1) ユーザー作成（認証完了まで無効化）
            user = form.save(commit=False)
            user.is_active = False
            user.email = form.cleaned_data["email"].lower()
            user.save()

            # 2) 認証メール送信
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = email_verification_token.make_token(user)
            verify_url = request.build_absolute_uri(
                reverse("accounts:verify", kwargs={"uidb64": uid, "token": token})
            )
            subject = "【NagoyaMeshi】メール認証のお願い"
            message = render_to_string(
                "accounts/email_verify.txt",
                {"user": user, "verify_url": verify_url, "site": get_current_site(request)},
            )
            send_mail(subject, message, None, [user.email])

            messages.success(request, "認証メールを送信しました。メール内のリンクをクリックしてください。")
            return redirect("login")
    else:
        form = SignupForm()
    return render(request, "accounts/signup.html", {"form": form})

def verify_email(request, uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except Exception:
        user = None

    if user and email_verification_token.check_token(user, token):
        user.is_active = True
        user.save()
        login(request, user)
        messages.success(request, "メール認証が完了しました。ようこそNagoyaMeshiへ！")
        target = request.GET.get("next") or reverse("restaurants:index")
        return redirect(target)
    return HttpResponse("リンクが無効です。再度サインアップをお試しください。", status=400)

from django import forms
from .models import Profile

class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ("display_name",)

@login_required
def profile_view(request):
    return render(request, "accounts/profile.html")

@login_required
def profile_update(request):
    
    if request.method == "POST":
        user = request.user
        profile = getattr(request.user, "profile", None)
        if profile is None:
            from .models import Profile
            profile, _ = Profile.objects.get_or_create(user=request.user)

        # ① 姓・名の更新
        user.last_name = request.POST.get("last_name", "").strip()
        user.first_name = request.POST.get("first_name", "").strip()
        user.save()

        # ② Display Name の更新
        profile.display_name = request.POST.get("display_name", "").strip()
        profile.save()

        messages.success(request, "表示名を更新しました。")
        return redirect("accounts:profile_view")

    return redirect("accounts:profile_view")

# 登録解除
stripe.api_key = getattr(settings, "STRIPE_SECRET_KEY", None)

@method_decorator(login_required, name="dispatch")
class AccountDeleteView(View):
    template_name = "accounts/account_delete_confirm.html"

    def get(self, request):
        form = AccountDeleteForm(request.user)
        return render(request, self.template_name, {"form": form})

    def post(self, request):
        form = AccountDeleteForm(request.user, request.POST)
        if not form.is_valid():
            return render(request, self.template_name, {"form": form})

        user = request.user

        # --- Stripeサブスクの即時キャンセル（あれば） ---
        try:
            profile = getattr(user, "profile", None)  # リレーション名に合わせて
            if profile and getattr(profile, "is_paid_member", False):
                sub_id = getattr(profile, "stripe_subscription_id", "") or getattr(profile, "subscription_id", "")
                if sub_id and stripe.api_key:
                    # 即時キャンセル（以後の請求を止める）
                    stripe.Subscription.delete(sub_id)
                # ローカルも念のため即反映
                profile.is_paid_member = False
                # subscription_idは残してもOKだが、再加入時の混乱防止で空にしておく
                if hasattr(profile, "stripe_subscription_id"):
                    profile.stripe_subscription_id = ""
                profile.save()
        except Exception as e:
            # Stripeエラー時は退会自体は続行、メッセージだけ表示
            messages.warning(request, f"サブスクリプションのキャンセルで問題が発生しました：{e}")

        # --- 論理削除 ---
        user.is_active = False
        user.save(update_fields=["is_active"])

        try:
            # メールアドレスがあれば送信
            to_email = (user.email or "").strip()
            if to_email:
                ctx = {
                    "display_name": getattr(getattr(user, "profile", None), "display_name", "") or user.get_username(),
                    "current_period_end": getattr(getattr(user, "profile", None), "current_period_end", None),
                }
                subject = render_to_string("accounts/account_deleted_subject.txt", ctx).strip()
                # デバッグ: 生の件名を表示（コンソールにそのまま出ます）
                if settings.DEBUG:
                    print("DEBUG subject:", subject)
                
                text_body = render_to_string("accounts/account_deleted.txt", ctx)
                html_body = None
                try:
                    html_body = render_to_string("accounts/account_deleted.html", ctx)
                except Exception:
                    pass  # HTMLテンプレが無ければテキストのみで送る

                from_email = getattr(settings, "DEFAULT_FROM_EMAIL", "no-reply@nagoyameshi.local")

                msg = EmailMultiAlternatives(subject, text_body, from_email, [to_email])
                if html_body:
                    msg.attach_alternative(html_body, "text/html")
                msg.send(fail_silently=True)
        except Exception:
            # 送信失敗でも退会は続行。ログやSentry等があればそこで捕捉
            pass

        # セッション終了
        auth_logout(request)
        request.session.flush()

        messages.success(request, "退会が完了しました。ご利用ありがとうございました。")
        return redirect(reverse("accounts:account_delete_done"))

