import json
from concurrent.futures import ThreadPoolExecutor
from datetime import time, timedelta
from threading import Barrier
from unittest import skipUnless
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import close_old_connections, connection
from django.test import Client, TestCase, TransactionTestCase, override_settings
from django.utils import timezone

from .models import (
    AccountProfile,
    Appointment,
    BlockedPeriod,
    BusinessProfile,
    Order,
    Product,
    Service,
    ServiceCategory,
    WorkingHours,
)


class BookingApiTests(TestCase):
    def setUp(self):
        self.service = Service.objects.get(name="Knotless Braids")
        self.service.price = 4500
        self.service.duration_minutes = 90
        self.service.is_price_configured = True
        self.service.is_duration_configured = True
        self.service.save()
        self.day = timezone.localdate() + timedelta(days=14)
        self.next_day = self.day + timedelta(days=1)
        self._set_working_hours(self.day)
        self._set_working_hours(self.next_day)

    def _set_working_hours(self, day):
        WorkingHours.objects.update_or_create(
            business=self.service.business,
            weekday=day.weekday(),
            defaults={
                "is_open": True,
                "opens_at": time(9),
                "closes_at": time(17),
                "break_starts_at": time(12),
                "break_ends_at": time(13),
            },
        )

    def _request(self, path, data, **headers):
        return self.client.post(
            path,
            data=json.dumps(data),
            content_type="application/json",
            **headers,
        )

    def _create_booking(self, *, day=None, at="10:00", key="booking-1"):
        day = day or self.day
        return self._request(
            "/api/bookings/",
            {
                "name": "Amina Client",
                "phone": "+254 712 345 678",
                "service": self.service.pk,
                "date": day.isoformat(),
                "time": at,
                "notes": "Medium length",
            },
            HTTP_X_IDEMPOTENCY_KEY=key,
        )

    def test_seeded_service_catalogue_has_all_requested_styles_unconfigured(self):
        service = Service.objects.get(name="Wig Installation")
        self.assertFalse(service.is_price_configured)
        self.assertFalse(service.is_duration_configured)
        self.assertFalse(service.bookable)
        mercy_services = Service.objects.filter(business__slug="mercy-jelimo")
        self.assertEqual(mercy_services.count(), 18)
        self.assertEqual(
            set(Service.objects.filter(is_available=True).values_list("name", flat=True)),
            set(
                Service.objects.filter(
                    business__status="approved",
                ).values_list("name", flat=True)
            ),
        )
        self.assertTrue(Service.objects.filter(name="Manicure", business__isnull=True).exists())

    def test_hair_service_photos_match_their_style_names(self):
        expected_images = {
            "Knotless Braids": "/static/images/work/knotless-braids.jpg",
            "Selfie Curls": "/static/images/work/selfie-curls.jpg",
            "Sister Locs": "/static/images/work/sister-locs.jpg",
            "Havana Plus": "/static/images/work/bonjour-curls.jpg",
            "Bonjour Curls": "/static/images/work/bonjour-curls-user.jpeg",
            "Kids Hair": "/static/images/work/kids-hair.jpg",
            "Dreadlocks": "/static/images/work/dreadlocks.jpg",
        }
        for name, image_url in expected_images.items():
            service = Service.objects.get(name=name)
            self.assertEqual(service.images.first().image_url, image_url)

    def test_unverified_hair_services_do_not_show_mismatched_photos(self):
        unverified_names = {
            "Coco Twists",
            "Cute Curls",
            "Goddess Braids",
            "Miracle Knots",
            "Wash and Blow Dry",
            "Twist Retouch",
            "Box Braids",
        }
        for name in unverified_names:
            images = Service.objects.get(name=name).images.all()
            self.assertFalse(any(image.image or image.image_url for image in images))

    def test_customer_photo_mappings(self):
        expected_images = {
            "Sasha Locs": "/static/images/work/sasha-locs.jpeg",
            "Wig Installation": "/static/images/work/wig-installation.jpeg",
            "Eyelash Extensions": "/static/images/work/lash-installation.jpeg",
            "Swedish Massage": "/static/images/work/massage.jpeg",
            "Soft Glam": "/static/images/work/soft-glam.jpeg",
            "Nail Art": "/static/images/work/nail-art.jpeg",
            "Acrylic Nails": "/static/images/work/acrylic-nails.jpeg",
            "Nail Extensions": "/static/images/work/nail-extensions.jpeg",
        }
        for name, image_url in expected_images.items():
            service = Service.objects.get(name=name)
            image = service.images.first()
            self.assertEqual(image.image_url, image_url)
            self.assertFalse(image.is_inspiration)

    def test_miracle_knots_and_havana_plus_have_videos(self):
        expected_videos = {
            "Miracle Knots": "/static/videos/miracle-knots.mp4",
            "Havana Plus": "/static/videos/havana-curls.mp4",
            "Goddess Braids": "/static/videos/goddess-braids.mp4",
        }
        for name, video_url in expected_videos.items():
            self.assertEqual(Service.objects.get(name=name).images.first().video_url, video_url)

    def test_marketplace_pages_and_provider_booking_render(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Glomora")
        self.assertEqual(self.client.get("/services/").status_code, 200)
        self.assertEqual(self.client.get("/professionals/").status_code, 200)
        self.assertEqual(self.client.get("/shop/").status_code, 200)
        self.assertEqual(
            self.client.get(f"/services/{self.service.pk}/").status_code,
            200,
        )
        self.assertEqual(
            self.client.get(f"/book/service/{self.service.pk}/").status_code,
            200,
        )
        assistant = self.client.post(
            "/api/assistant/",
            {"question": "How much is Knotless Braids?"},
        )
        self.assertEqual(assistant.status_code, 200)
        self.assertIn("KES 4,500", assistant.json()["answer"])

    def test_booking_available_slot_and_duplicate_submission(self):
        response = self._create_booking()
        self.assertEqual(response.status_code, 201)
        payload = response.json()["booking"]
        self.assertEqual(payload["service"], self.service.name)
        self.assertEqual(payload["price"], 4500)
        self.assertEqual(payload["status"], "Pending")
        appointment = Appointment.objects.get(reference=payload["reference"])
        self.assertEqual(appointment.business_id, self.service.business_id)

        duplicate = self._create_booking()
        self.assertEqual(duplicate.status_code, 200)
        self.assertTrue(duplicate.json()["replayed"])
        self.assertEqual(Appointment.objects.count(), 1)

    def test_overlapping_appointment_is_rejected(self):
        self.assertEqual(self._create_booking().status_code, 201)
        response = self._create_booking(at="10:30", key="booking-2")
        self.assertEqual(response.status_code, 409)
        self.assertIn("just been booked", response.json()["error"])
        self.assertEqual(Appointment.objects.count(), 1)

    def test_blocked_date_has_no_available_slots(self):
        BlockedPeriod.objects.create(
            business=self.service.business,
            date=self.day,
            is_all_day=True,
            reason="Holiday",
        )
        response = self.client.get(
            "/api/availability/",
            {"service": self.service.pk, "date": self.day.isoformat()},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["slots"], [])

    def test_customer_can_cancel_and_reschedule(self):
        response = self._create_booking()
        reference = response.json()["booking"]["reference"]
        identity = {"reference": reference, "phone": "+254712345678"}
        config = {
            **settings.BUSINESS_CONFIG,
            "cancellation_notice_hours": 0,
            "reschedule_notice_hours": 0,
        }
        with patch("django.conf.settings.BUSINESS_CONFIG", config):
            rescheduled = self._request(
                "/api/customer-bookings/update/",
                {**identity, "action": "reschedule", "date": self.next_day.isoformat(), "time": "10:00"},
            )
            self.assertEqual(rescheduled.status_code, 200)
            self.assertEqual(rescheduled.json()["booking"]["date"], self.next_day.isoformat())
            self.assertEqual(rescheduled.json()["booking"]["status"], "Pending")

            cancelled = self._request(
                "/api/customer-bookings/update/",
                {**identity, "action": "cancel"},
            )
        self.assertEqual(cancelled.status_code, 200)
        self.assertEqual(cancelled.json()["booking"]["status"], "Cancelled")

    def test_signed_in_customer_can_reschedule_and_cancel_their_appointment(self):
        user = get_user_model().objects.create_user(
            username="appointment-customer",
            password="secure-test-password",
        )
        AccountProfile.objects.create(user=user, role=AccountProfile.Role.CUSTOMER)
        created = self._create_booking()
        appointment = Appointment.objects.get(reference=created.json()["booking"]["reference"])
        appointment.customer = user
        appointment.save(update_fields=["customer"])
        config = {
            **settings.BUSINESS_CONFIG,
            "cancellation_notice_hours": 0,
            "reschedule_notice_hours": 0,
        }
        client = Client()
        client.force_login(user)
        self.assertEqual(client.get("/dashboard/customer/").status_code, 200)
        with patch("django.conf.settings.BUSINESS_CONFIG", config):
            rescheduled = client.post(
                f"/dashboard/customer/appointments/{appointment.pk}/reschedule/",
                {"date": self.next_day.isoformat(), "time": "10:00"},
            )
            self.assertEqual(rescheduled.status_code, 302)
            appointment.refresh_from_db()
            self.assertEqual(appointment.starts_at.date(), self.next_day)
            self.assertEqual(appointment.status, Appointment.Status.PENDING)
            cancelled = client.post(
                f"/dashboard/customer/appointments/{appointment.pk}/cancel/",
            )
        self.assertEqual(cancelled.status_code, 302)
        appointment.refresh_from_db()
        self.assertEqual(appointment.status, Appointment.Status.CANCELLED)

    def test_past_date_is_rejected_by_availability_and_booking(self):
        past_day = timezone.localdate() - timedelta(days=1)
        response = self.client.get(
            "/api/availability/",
            {"service": self.service.pk, "date": past_day.isoformat()},
        )
        self.assertEqual(response.status_code, 400)
        booking = self._request(
            "/api/bookings/",
            {
                "name": "Amina Client",
                "phone": "+254712345678",
                "service": self.service.pk,
                "date": past_day.isoformat(),
                "time": "10:00",
            },
        )
        self.assertEqual(booking.status_code, 400)

    @override_settings(STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    })
    def test_admin_dashboard_requires_login_and_renders_upcoming_appointments(self):
        self._create_booking()
        response = self.client.get("/admin/")
        self.assertEqual(response.status_code, 302)
        user = get_user_model().objects.create_superuser(
            username="mercy-admin",
            email="admin@example.com",
            password="secure-test-password",
        )
        self.client.force_login(user)
        response = self.client.get("/admin/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Appointments today")
        self.assertContains(response, "Upcoming appointments")
    def test_customer_can_save_order_request_without_claiming_payment(self):
        user = get_user_model().objects.create_user(
            username="market-customer",
            password="secure-test-password",
            email="customer@example.com",
        )
        AccountProfile.objects.create(user=user, role=AccountProfile.Role.CUSTOMER, phone="+254712345678")
        category = ServiceCategory.objects.get(name="Beauty Products & Accessories")
        product = Product.objects.create(
            business=self.service.business,
            category=category,
            name="Test hair oil",
            slug="test-hair-oil",
            price=800,
            stock_quantity=3,
        )
        client = Client()
        client.force_login(user)
        added = client.post(f"/cart/add/{product.pk}/", {"quantity": 2})
        self.assertEqual(added.status_code, 302)
        response = client.post(
            "/checkout/",
            {"phone": "+254712345678", "delivery_address": "Nairobi"},
        )
        self.assertEqual(response.status_code, 200)
        order = Order.objects.get(customer=user)
        self.assertEqual(order.total_price, 1600)
        self.assertEqual(order.payment_status, Order.PaymentStatus.NOT_CONFIGURED)
        self.assertEqual(order.status, Order.Status.CHECKOUT_STARTED)
        self.assertEqual(Product.objects.get(pk=product.pk).stock_quantity, 3)
        self.assertContains(response, "No payment was taken")

    def test_professional_can_only_edit_owned_services_and_hours(self):
        user = get_user_model().objects.create_user(
            username="market-professional",
            password="secure-test-password",
        )
        AccountProfile.objects.create(user=user, role=AccountProfile.Role.PROFESSIONAL)
        business = BusinessProfile.objects.create(
            owner=user,
            name="My Beauty Studio",
            slug="my-beauty-studio",
            status=BusinessProfile.Status.APPROVED,
        )
        service = Service.objects.create(
            business=business,
            category=ServiceCategory.objects.get(name="Hairdressing & Hair Care"),
            name="My service",
            slug="my-service",
        )
        client = Client()
        client.force_login(user)
        self.assertEqual(client.get("/dashboard/professional/").status_code, 200)
        response = client.get(f"/dashboard/professional/services/{self.service.pk}/edit/")
        self.assertEqual(response.status_code, 404)
        response = client.post(
            f"/dashboard/professional/services/{service.pk}/edit/",
            {
                "category": service.category_id,
                "name": service.name,
                "description": "A test service.",
                "price": "2500",
                "duration_minutes": "75",
                "is_price_configured": "on",
                "is_duration_configured": "on",
                "is_available": "on",
            },
        )
        self.assertEqual(response.status_code, 302)
        service.refresh_from_db()
        self.assertTrue(service.bookable)
        self.assertEqual(service.price, 2500)
        self.assertEqual(service.duration_minutes, 75)
        response = client.post(
            "/dashboard/professional/hours/",
            {
                "weekday": self.day.weekday(),
                "is_open": "on",
                "opens_at": "09:00",
                "closes_at": "17:00",
                "break_starts_at": "",
                "break_ends_at": "",
            },
        )
        self.assertEqual(response.status_code, 302)
        hours = WorkingHours.objects.get(business=business, weekday=self.day.weekday())
        self.assertEqual(hours.opens_at, time(9))
        self.assertEqual(service.business_id, business.pk)

    def test_registration_creates_customer_and_pending_professional_accounts(self):
        customer = self.client.post("/accounts/register/", {
            "username": "new-customer",
            "email": "new-customer@example.com",
            "first_name": "Amina",
            "last_name": "",
            "phone": "+254712345678",
            "role": AccountProfile.Role.CUSTOMER,
            "business_name": "",
            "business_type": "",
            "password1": "Strong-password-493!",
            "password2": "Strong-password-493!",
        })
        self.assertEqual(customer.status_code, 302)
        customer_user = get_user_model().objects.get(username="new-customer")
        self.assertEqual(customer_user.account_profile.role, AccountProfile.Role.CUSTOMER)

        professional = self.client.post("/accounts/register/", {
            "username": "new-professional",
            "email": "new-professional@example.com",
            "first_name": "Nia",
            "last_name": "Maker",
            "phone": "+254722345678",
            "role": AccountProfile.Role.PROFESSIONAL,
            "business_name": "Nia Beauty Studio",
            "business_type": BusinessProfile.BusinessType.SALON,
            "password1": "Strong-password-842!",
            "password2": "Strong-password-842!",
        })
        self.assertEqual(professional.status_code, 302)
        business = BusinessProfile.objects.get(owner__username="new-professional")
        self.assertEqual(business.status, BusinessProfile.Status.PENDING)

    @override_settings(MPESA={
        "consumer_key": "test-key",
        "consumer_secret": "test-secret",
        "passkey": "test-passkey",
        "shortcode": "174379",
        "callback_url": "https://example.com/payments/mpesa/callback/",
        "base_url": "https://sandbox.safaricom.co.ke",
    })
    @patch("portfolio.platform_views.mpesa.stk_push")
    def test_checkout_sends_stk_push_and_stays_unpaid_until_callback(self, stk_push):
        stk_push.return_value = {
            "MerchantRequestID": "merchant-1",
            "CheckoutRequestID": "ws_CO_test",
            "ResponseCode": "0",
            "CustomerMessage": "Success. Request accepted for processing",
        }
        user = get_user_model().objects.create_user(
            username="mpesa-customer",
            password="secure-test-password",
        )
        AccountProfile.objects.create(user=user, role=AccountProfile.Role.CUSTOMER, phone="0712345678")
        category = ServiceCategory.objects.get(name="Beauty Products & Accessories")
        product = Product.objects.create(
            business=self.service.business,
            category=category,
            name="Test satin bonnet",
            slug="test-satin-bonnet",
            price=650,
            stock_quantity=4,
        )
        client = Client()
        client.force_login(user)
        client.post(f"/cart/add/{product.pk}/", {"quantity": 1})
        response = client.post("/checkout/", {"phone": "0712345678", "delivery_address": "Westlands"})
        self.assertEqual(response.status_code, 200)
        order = Order.objects.get(customer=user)
        self.assertEqual(order.payment_status, Order.PaymentStatus.PENDING)
        self.assertEqual(order.mpesa_checkout_request_id, "ws_CO_test")
        self.assertEqual(stk_push.call_args.kwargs["phone"], "254712345678")
        self.assertEqual(stk_push.call_args.kwargs["amount"], 650)
        self.assertEqual(Product.objects.get(pk=product.pk).stock_quantity, 4)
        self.assertContains(response, "Enter your M-Pesa PIN")

        paid = client.post(
            "/payments/mpesa/callback/",
            data=json.dumps({
                "Body": {
                    "stkCallback": {
                        "CheckoutRequestID": "ws_CO_test",
                        "ResultCode": 0,
                        "ResultDesc": "The service request is processed successfully.",
                        "CallbackMetadata": {"Item": [{"Name": "MpesaReceiptNumber", "Value": "NLJ7RT61SV"}]},
                    }
                }
            }),
            content_type="application/json",
        )
        self.assertEqual(paid.status_code, 200)
        order.refresh_from_db()
        self.assertEqual(order.payment_status, Order.PaymentStatus.PAID)
        self.assertEqual(order.mpesa_receipt, "NLJ7RT61SV")
        self.assertEqual(Product.objects.get(pk=product.pk).stock_quantity, 4)

        declined = Order.objects.create(
            customer=user,
            total_price=100,
            payment_status=Order.PaymentStatus.PENDING,
            status=Order.Status.AWAITING_PAYMENT,
            mpesa_checkout_request_id="ws_CO_declined",
        )
        client.post(
            "/payments/mpesa/callback/",
            data=json.dumps({
                "Body": {
                    "stkCallback": {
                        "CheckoutRequestID": "ws_CO_declined",
                        "ResultCode": 1032,
                        "ResultDesc": "Request cancelled by user",
                    }
                }
            }),
            content_type="application/json",
        )
        declined.refresh_from_db()
        self.assertEqual(declined.payment_status, Order.PaymentStatus.FAILED)
        self.assertNotEqual(declined.status, Order.Status.PAID)


@skipUnless(connection.vendor == "postgresql", "PostgreSQL row-lock concurrency test")
class ConcurrentBookingTests(TransactionTestCase):
    reset_sequences = True

    def setUp(self):
        self.service = Service.objects.get(name="Knotless Braids")
        self.service.price = 4500
        self.service.duration_minutes = 90
        self.service.is_price_configured = True
        self.service.is_duration_configured = True
        self.service.save()
        self.day = timezone.localdate() + timedelta(days=14)
        WorkingHours.objects.update_or_create(
            business=self.service.business,
            weekday=self.day.weekday(),
            defaults={"is_open": True, "opens_at": time(9), "closes_at": time(17)},
        )
        self.barrier = Barrier(2)

    def _submit_concurrent_request(self, key):
        close_old_connections()
        try:
            self.barrier.wait(timeout=5)
            client = Client()
            response = client.post(
                "/api/bookings/",
                data=json.dumps({
                    "name": f"Client {key}",
                    "phone": "+254712345678",
                    "service": self.service.pk,
                    "date": self.day.isoformat(),
                    "time": "10:00",
                }),
                content_type="application/json",
                HTTP_X_IDEMPOTENCY_KEY=key,
            )
            return response.status_code
        finally:
            close_old_connections()

    def test_simultaneous_requests_for_same_slot_only_create_one_booking(self):
        with ThreadPoolExecutor(max_workers=2) as executor:
            statuses = list(executor.map(self._submit_concurrent_request, ["parallel-a", "parallel-b"]))
        self.assertCountEqual(statuses, [201, 409])
        self.assertEqual(Appointment.objects.count(), 1)
