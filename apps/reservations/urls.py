# apps\reservations\urls.py

from django.urls import path
from . import views

app_name = "reservations"

urlpatterns = [
    path("new/<int:restaurant_id>/", views.ReservationCreateView.as_view(), name="create"),
    path("my/", views.ReservationListView.as_view(), name="my_list"),
    path("<int:pk>/edit/", views.ReservationUpdateView.as_view(), name="edit"),
    path("<int:pk>/cancel/", views.ReservationCancelView.as_view(), name="cancel"),
]