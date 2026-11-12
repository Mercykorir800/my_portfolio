from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class Appointment(models.Model):
    """A client's request for a hair appointment."""

    class Style(models.TextChoices):
        KNOTLESS_BRAIDS = 'knotless-braids', 'Knotless Braids'
        MIRACLE_KNOTS = 'miracle-knots', 'Miracle Knots'
        GODDESS_BRAIDS = 'goddess-braids', 'Goddess Braids'
        COCO_TWISTS = 'coco-twists', 'Coco Twists'
        CUTE_CURLS = 'cute-curls', 'Cute Curls'
        SASHA_LOCS = 'sasha-locs', 'Sasha Locs'
        DREADLOCKS_RETOUCH = 'dreadlocks-retouch', 'Dreadlocks Retouch'
        TWIST_RETOUCH = 'twist-retouch', 'Twist Retouch'

    class Status(models.TextChoices):
        NEW = 'new', 'New'
        CONFIRMED = 'confirmed', 'Confirmed'
        COMPLETED = 'completed', 'Completed'
        CANCELLED = 'cancelled', 'Cancelled'

    full_name = models.CharField(max_length=120)
    phone_number = models.CharField(max_length=30)
    hairstyle = models.CharField(max_length=40, choices=Style.choices)
    appointment_date = models.DateField(validators=[MinValueValidator(timezone.localdate)])
    appointment_time = models.TimeField()
    message = models.TextField(blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.NEW)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['appointment_date', 'appointment_time']

    def __str__(self):
        return f'{self.full_name} — {self.get_hairstyle_display()} ({self.appointment_date})'
