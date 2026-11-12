from django.contrib import admin

from .models import Appointment


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'hairstyle', 'appointment_date', 'appointment_time', 'status')
    list_filter = ('status', 'hairstyle', 'appointment_date')
    search_fields = ('full_name', 'phone_number')
    ordering = ('appointment_date', 'appointment_time')
