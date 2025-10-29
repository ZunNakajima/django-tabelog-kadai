# apps\accounts\forms.py
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import get_user_model

# 新規登録用
class SignupForm(UserCreationForm):
    email = forms.EmailField(required=True, help_text="有効なメールアドレスを入力してください。")

    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ("username", "email")  # password1/2 は親クラスが自動で含めます

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        User = get_user_model()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("このメールアドレスは既に登録されています。")
        return email

# 登録解除用
class AccountDeleteForm(forms.Form):
    password = forms.CharField(
        label="現在のパスワード",
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
        help_text="退会にはパスワード確認が必要です。"
    )

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_password(self):
        pwd = self.cleaned_data["password"]
        if not self.user.check_password(pwd):
            raise forms.ValidationError("パスワードが正しくありません。")
        return pwd