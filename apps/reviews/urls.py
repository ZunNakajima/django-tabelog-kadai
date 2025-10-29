# apps/reviews/urls.py
from django.urls import path
from . import views

app_name = "reviews"

urlpatterns = [
    #ルーティングは /reviews/new/<restaurant_id>/
    path("new/<int:restaurant_id>/", views.review_create, name="review_create"),
    path("<int:pk>/edit/", views.review_edit, name="review_edit"),
    path("<int:pk>/delete/", views.review_delete, name="review_delete"),
    path("<int:pk>/like/", views.review_like_toggle, name="review_like"),#いいね！機能
    path("<int:pk>/report/", views.review_report, name="review_report"),#通報機能
]