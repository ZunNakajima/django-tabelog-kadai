from django.contrib import messages
from django.shortcuts import redirect

def paid_required(view_func):
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, "この機能はログインが必要です。")
            return redirect("login")
        if not getattr(request.user, "profile", None) or not request.user.profile.is_paid_member:
            messages.warning(request, "この機能は有料会員限定です。")
            return redirect("accounts:subscribe")
        return view_func(request, *args, **kwargs)
    return _wrapped
