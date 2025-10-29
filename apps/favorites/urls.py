# apps/favorites/urls.py
from django.urls import path
from . import views

app_name = "favorites"

urlpatterns = [
    path("toggle/<int:restaurant_id>/", views.toggle_favorite, name="toggle"),
    path("mine/", views.my_favorites, name="mine"),
]
