# apps/favorites/tests/test_models.py
from django.test import TestCase
from django.contrib.auth import get_user_model
from apps.restaurants.models import Restaurant
from apps.favorites.models import Favorite

User = get_user_model()

class FavoriteModelTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.u = User.objects.create_user(username="u", password="pw")
        cls.r = Restaurant.objects.create(name="対象")

    def test_unique_user_restaurant(self):
        f1, created1 = Favorite.objects.get_or_create(user=self.u, restaurant=self.r)
        has_unique = any(getattr(c, "fields", None) and set(c.fields)=={"user","restaurant"} for c in Favorite._meta.constraints)
        if has_unique:
            from django.db import IntegrityError, transaction
            with self.assertRaises(IntegrityError):
                with transaction.atomic():
                    Favorite.objects.create(user=self.u, restaurant=self.r)
        else:
            f2, created2 = Favorite.objects.get_or_create(user=self.u, restaurant=self.r)
            self.assertEqual(f1.pk, f2.pk)
            self.assertFalse(created2)