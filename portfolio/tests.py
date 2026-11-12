from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Appointment


class PortfolioPageTests(TestCase):
    def test_home_page_displays_portfolio_content(self):
        response = self.client.get(reverse('portfolio:home'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'A little more')
        self.assertContains(response, 'Knotless Braids')


class AppointmentBookingTests(TestCase):
    def test_valid_booking_is_saved(self):
        response = self.client.post(reverse('portfolio:book'), {
            'full_name': 'Alex Client',
            'phone_number': '+1234567890',
            'hairstyle': Appointment.Style.KNOTLESS_BRAIDS,
            'appointment_date': (timezone.localdate() + timedelta(days=1)).isoformat(),
            'appointment_time': '10:30',
            'message': 'Looking forward to my appointment.',
        })

        self.assertRedirects(response, reverse('portfolio:book'))
        self.assertEqual(Appointment.objects.count(), 1)
        self.assertEqual(Appointment.objects.get().full_name, 'Alex Client')

    def test_past_date_is_rejected(self):
        response = self.client.post(reverse('portfolio:book'), {
            'full_name': 'Alex Client',
            'phone_number': '+1234567890',
            'hairstyle': Appointment.Style.KNOTLESS_BRAIDS,
            'appointment_date': (timezone.localdate() - timedelta(days=1)).isoformat(),
            'appointment_time': '10:30',
            'message': '',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Please choose today or a future date.')
        self.assertEqual(Appointment.objects.count(), 0)
