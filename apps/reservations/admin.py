from django.contrib import admin
from .models import Reservation

@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ('id', 'restaurant', 'user', 'start_at', 'party_size', 'status', 'created_at')
    list_filter = ('status', 'restaurant')
    search_fields = ('restaurant__name', 'user__email', 'user__username')
    ordering = ('-start_at',)
