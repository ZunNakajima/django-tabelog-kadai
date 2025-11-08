# apps/accounts/tests/test_models.py
from django.test import TestCase
from django.contrib.auth import get_user_model
from apps.accounts.models import Profile

User = get_user_model()

class AccountsModelTest(TestCase):
    def test_profile_auto_created(self):
        u = User.objects.create_user(username="alice", password="pw")
        self.assertTrue(Profile.objects.filter(user=u).exists())
