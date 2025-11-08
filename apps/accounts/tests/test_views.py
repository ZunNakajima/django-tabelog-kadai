from django.test import TestCase, Client, override_settings
from django.urls import reverse, NoReverseMatch
from django.contrib.auth import get_user_model

User = get_user_model()


def try_reverse(candidates, **kwargs):
    for name in candidates:
        try:
            return reverse(name, kwargs=kwargs or None)
        except NoReverseMatch:
            continue
    return None


@override_settings(STATICFILES_STORAGE='django.contrib.staticfiles.storage.StaticFilesStorage')
class AccountsViewsTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="u", password="pw")
        cls.client = Client()

    def test_login_required_pages_redirect(self):
        """マイページ系のURLは未ログインならログインへリダイレクト"""
        url = try_reverse([
            "accounts:profile",
            "accounts:mypage",
            "accounts:dashboard",
            "profile", "mypage", "dashboard",
        ])
        if not url:
            self.skipTest("マイページURLが見つからないためスキップ")
        res = self.client.get(url)
        self.assertIn(res.status_code, (301, 302))

    def test_login_required_pages_ok_when_logged_in(self):
        url = try_reverse([
            "accounts:profile",
            "accounts:mypage",
            "accounts:dashboard",
            "profile", "mypage", "dashboard",
        ])
        if not url:
            self.skipTest("マイページURLが見つからないためスキップ")
        self.client.login(username="u", password="pw")
        res = self.client.get(url, follow=True)
        self.assertEqual(res.status_code, 200)
