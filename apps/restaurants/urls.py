#nagoyameshi\apps\restaurants\urls.py
from django.urls import path
from django.views.generic import RedirectView
from . import views, views_debug

app_name = "restaurants"

urlpatterns = [
  path("", views.index, name="index"),
  path("index.html", RedirectView.as_view(url="/", permanent=True)),
  path("restaurant/<int:pk>/", views.RestaurantDetailView.as_view(), name="detail"),
  path("debug/", views_debug.debug_restaurant, name="debug"),# デバッグ用。最後に削除する
]