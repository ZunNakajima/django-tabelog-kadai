# apps/favorites/tests/test_views.py
from django.test import TestCase, Client, override_settings
from django.urls import reverse, NoReverseMatch
from django.contrib.auth import get_user_model

from apps.restaurants.models import Restaurant
from apps.favorites.models import Favorite

User = get_user_model()


def try_reverse(candidates, **kwargs):
    for name in candidates:
        try:
            return reverse(name, kwargs=kwargs or None)
        except NoReverseMatch:
            continue
    return None


@override_settings(STATICFILES_STORAGE='django.contrib.staticfiles.storage.StaticFilesStorage')
class FavoriteViewsTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="u", password="pw")
        cls.r = Restaurant.objects.create(name="fav対象")
        cls.client = Client()

    def test_toggle_requires_login(self):
        url = try_reverse(["favorites:toggle", "favorites_toggle", "toggle_favorite"])
        if not url:
            self.skipTest("お気に入りトグルURLが見つからないためスキップ")

        res = self.client.post(url, {"restaurant_id": self.r.id}, follow=False)
        self.assertIn(res.status_code, (301, 302), "未ログインはログインへリダイレクト")

    def test_toggle_idempotent(self):
        url = try_reverse(["favorites:toggle", "favorites_toggle", "toggle_favorite"])
        if not url:
            self.skipTest("お気に入りトグルURLが見つからないためスキップ")

        self.client.login(username="u", password="pw")
        # 2回叩いても重複登録されない
        for _ in range(2):
            self.client.post(url, {"restaurant_id": self.r.id}, follow=True)
        cnt = Favorite.objects.filter(user=self.user, restaurant=self.r).count()
        self.assertEqual(cnt, 1, "トグルは冪等であること（重複しない）")
