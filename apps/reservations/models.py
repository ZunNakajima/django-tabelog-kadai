# nagoyameshi\apps\reservations\models.py
from django.conf import settings
from django.db import models
from django.utils import timezone

class Reservation(models.Model):
    class Status(models.TextChoices):
        CONFIRMED = 'confirmed', '確定'
        CANCELED = 'canceled', 'キャンセル'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reservations'
    )
    restaurant = models.ForeignKey(
        'restaurants.Restaurant',
        on_delete=models.CASCADE,
        related_name='reservations'
    )
    start_at = models.DateTimeField(verbose_name='来店日時')
    party_size = models.PositiveIntegerField(default=2, verbose_name='人数')
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.CONFIRMED
    )
    memo = models.CharField(max_length=200, blank=True, verbose_name='メモ')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-start_at']
        indexes = [
                models.Index(fields=['restaurant', 'start_at', 'status']),
        ]
        verbose_name = '店舗予約'
        verbose_name_plural = '店舗予約'

    def is_future(self):
        """予約が未来日時かどうか"""
        return self.start_at >= timezone.now()

    def __str__(self):
        return f'{self.restaurant} - {self.start_at:%Y-%m-%d %H:%M} - {self.party_size}名'
