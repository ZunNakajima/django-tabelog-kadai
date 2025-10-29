# apps/favorites/models.py
from django.conf import settings
from django.db import models

class Favorite(models.Model):
  user = models.ForeignKey(
      settings.AUTH_USER_MODEL,
      on_delete=models.CASCADE,
      related_name="favorites",
  )
  restaurant = models.ForeignKey(
      "restaurants.Restaurant",
      on_delete=models.CASCADE,
      related_name="favorited",
  )
  created_at = models.DateTimeField(auto_now_add=True)

  class Meta:
    unique_together = ("user", "restaurant")
    ordering = ["-created_at"]
    verbose_name = "お気に入り"
    verbose_name_plural = "お気に入りs"

  def __str__(self):
      return f"{self.user} → {self.restaurant}"