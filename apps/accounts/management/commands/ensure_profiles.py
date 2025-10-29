from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.db import transaction
from apps.accounts.models import Profile

class Command(BaseCommand):
    help = "既存ユーザーに対して不足しているProfileを作成します（冪等）。"

    def handle(self, *args, **options):
        User = get_user_model()
        qs = User.objects.filter(profile__isnull=True)
        created = 0
        with transaction.atomic():
            for u in qs.iterator():
                _, was_created = Profile.objects.get_or_create(user=u)
                created += int(was_created)
        self.stdout.write(self.style.SUCCESS(f"Profiles created: {created}"))
