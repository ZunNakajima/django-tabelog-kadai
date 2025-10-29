# apps/accounts/decorators.py
from functools import wraps
from django.contrib import messages
from django.shortcuts import redirect
from django.urls import reverse
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse

def paid_required(view_func=None, *, redirect_to="accounts:profile_view"):
    """
    有料会員のみアクセス可。
    - 未ログイン: 通常の login_required に任せる（next付きでログインへ）
    - ログイン済みかつ無料会員: マイページへリダイレクトして案内
    """
    def decorator(func):
        @login_required
        @wraps(func)
        def _wrapped(request, *args, **kwargs):
            profile = getattr(request.user, "profile", None)
            if profile and profile.is_paid_member:
                return func(request, *args, **kwargs)
            
            # ← Ajax のときは JSON で返す
            if request.headers.get("x-requested-with") == "XMLHttpRequest":
                return JsonResponse(
                    {
                        "ok": False,
                        "reason": "paid_required",
                        "message": "この機能は有料会員限定です。マイページからご登録ください。",
                        "redirect_url": reverse(redirect_to),
                    },
                    status=403,
                )

            # ← 通常リクエストはメッセージ＋リダイレクト
            messages.warning(request, "この機能は有料会員限定です。マイページからご登録ください。")
            return redirect(reverse(redirect_to))
        return _wrapped
    return decorator(view_func) if view_func else decorator
