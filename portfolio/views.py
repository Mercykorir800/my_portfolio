import json
import re

from datetime import datetime, timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import FileResponse, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST

from .availability import available_slots, parse_requested_datetime
from .models import (
    Appointment,
    BookingMutex,
    FAQ,
    GalleryImage,
    Review,
    Service,
    WorkingHours,
)


def _json_body(request):
    try:
        body = json.loads(request.body or b"{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise ValueError("Send valid JSON.")
    if not isinstance(body, dict):
        raise ValueError("Send a JSON object.")
    return body


def _error(message, status=400):
    return JsonResponse({"error": message}, status=status)


def _appointment_data(appointment):
    location = appointment.business.address if appointment.business else ""
    if not location and appointment.business and appointment.business.slug == "mercy-jelimo":
        location = settings.BUSINESS_CONFIG["address"]
    location = location or "Location to be confirmed"
    return {
        "reference": appointment.reference,
        "service_id": appointment.service_id,
        "service": appointment.service.name,
        "provider": appointment.business.name if appointment.business_id else "",
        "date": timezone.localtime(appointment.starts_at).date().isoformat(),
        "time": timezone.localtime(appointment.starts_at).strftime("%H:%M"),
        "status": appointment.get_status_display(),
        "price": appointment.price_at_booking,
        "location": location,
        "provider_phone": appointment.business.phone if appointment.business_id else "",
    }


def _service_data(service):
    images = []
    for image in service.images.all():
        src = image.image.url if image.image else image.image_url
        if src or image.video_url:
            images.append({
                "url": src,
                "video": image.video_url,
                "alt": image.alt_text or service.name,
                "is_inspiration": image.is_inspiration,
            })
    return {
        "id": service.pk,
        "name": service.name,
        "description": service.description,
        "price": service.price if service.is_price_configured else None,
        "price_min": service.price_min if service.is_price_configured else None,
        "price_max": service.price_max if service.is_price_configured else None,
        "pricing_type": service.pricing_type if service.is_price_configured else None,
        "price_configured": service.is_price_configured,
        "display_price": service.display_price if service.is_price_configured else None,
        "duration_minutes": service.duration_minutes if service.is_duration_configured else None,
        "duration_configured": service.is_duration_configured,
        "available": service.is_available,
        "bookable": service.bookable,
        "images": images,
        "business": service.business.name if service.business_id else "",
        "business_slug": service.business.slug if service.business_id else "",
        "business_phone": service.business.phone if service.business_id else "",
        "business_address": service.business.address if service.business_id else "",
        "business_county": service.business.county if service.business_id else "",
        "business_town": service.business.town if service.business_id else "",
        "category": service.category.name if service.category_id else "",
        "category_slug": service.category.slug if service.category_id else "",
    }


def _parse_slot(data, service, *, exclude_appointment=None):
    day, start = parse_requested_datetime(data.get("date", ""), data.get("time", ""))
    if start <= timezone.now():
        raise ValueError("Appointments must be booked in the future.")
    if not any(slot == start for slot in available_slots(day, service, exclude_appointment=exclude_appointment)):
        raise LookupError("Sorry, this time slot has just been booked. Please select another available time.")
    return start


def _find_customer_booking(reference, phone):
    cleaned_reference = (reference or "").strip().upper()
    cleaned_phone = re.sub(r"\D", "", phone or "")
    if not cleaned_reference or not cleaned_phone:
        return None
    for appointment in Appointment.objects.select_related("service").filter(reference=cleaned_reference):
        if re.sub(r"\D", "", appointment.phone_number) == cleaned_phone:
            return appointment
    return None


@ensure_csrf_cookie
def home_page(request):
    return FileResponse(open(settings.BASE_DIR / "index.html", "rb"))


@ensure_csrf_cookie
def booking_page(request):
    return FileResponse(open(settings.BASE_DIR / "book" / "index.html", "rb"))


def platform_booking_page(request, service_id):
    service = get_object_or_404(
        Service.objects.select_related("business", "category").prefetch_related("images"),
        pk=service_id,
        is_available=True,
        business__status="approved",
    )
    return render(request, "glomora/booking.html", {"service": service})


@ensure_csrf_cookie
def customer_booking_page(request):
    return FileResponse(open(settings.BASE_DIR / "book" / "manage.html", "rb"))


@ensure_csrf_cookie
@require_GET
def site_config(request):
    day_names = dict(WorkingHours.WEEKDAYS)
    hours = [
        {
            "weekday": weekday,
            "name": day_names[weekday],
            "is_open": is_open,
            "opens_at": opens_at.strftime("%H:%M") if opens_at else None,
            "closes_at": closes_at.strftime("%H:%M") if closes_at else None,
        }
        for weekday, is_open, opens_at, closes_at in WorkingHours.objects.filter(
            business__slug="mercy-jelimo"
        ).values_list(
            "weekday", "is_open", "opens_at", "closes_at"
        )
    ]
    return JsonResponse({
        **settings.BUSINESS_CONFIG,
        "timezone": settings.TIME_ZONE,
        "working_hours": hours,
        "faq": list(FAQ.objects.filter(is_published=True).values("question", "answer")),
    })


@require_GET
def services(request):
    return JsonResponse({"services": [
        _service_data(service)
        for service in Service.objects.filter(
            is_available=True,
            business__status="approved",
            category__is_active=True,
        ).select_related("business", "category").prefetch_related("images")
    ]})


@require_GET
def availability(request):
    try:
        service_id = int(request.GET.get("service", ""))
        service = Service.objects.select_related("business", "category").get(pk=service_id, is_available=True)
        day = datetime.strptime(request.GET.get("date", ""), "%Y-%m-%d").date()
    except (Service.DoesNotExist, TypeError, ValueError):
        return _error("Choose a valid service and appointment date.")
    if day < timezone.localdate():
        return _error("Appointments must be booked in the future.")
    return JsonResponse({
        "date": day.isoformat(),
        "slots": [slot.strftime("%H:%M") for slot in available_slots(day, service)],
        "timezone": settings.TIME_ZONE,
    })


@require_GET
def gallery(request):
    images = []
    for image in GalleryImage.objects.filter(is_published=True).select_related("service"):
        src = image.image.url if image.image else image.image_url
        if src:
            images.append({
                "title": image.title,
                "category": image.category,
                "service": image.service.name if image.service else "",
                "url": src,
                "is_inspiration": image.is_inspiration,
            })
    return JsonResponse({"images": images})


@require_GET
def reviews(request):
    return JsonResponse({"reviews": list(
        Review.objects.filter(is_published=True)
        .select_related("service")
        .values("customer_name", "quote", "rating", "service__name")
    )})


@require_POST
def create_booking(request):
    try:
        data = _json_body(request)
        name = str(data.get("name", "")).strip()
        phone = str(data.get("phone", "")).strip()
        email = str(data.get("email", "")).strip()
        notes = str(data.get("notes", "")).strip()
        if not name or len(name) > 120:
            return _error("Enter your name (up to 120 characters).")
        if not re.fullmatch(r"[+\d][\d\s().-]{6,22}", phone):
            return _error("Enter a valid phone number.")
        if len(notes) > 2000:
            return _error("Special instructions must be 2,000 characters or fewer.")
        try:
            service_id = int(data.get("service"))
        except (TypeError, ValueError):
            return _error("Choose a valid available service.")
        service = Service.objects.select_related("business", "category").get(pk=service_id, is_available=True)
        if not service.bookable:
            provider = service.business.name if service.business_id else "the professional"
            return _error(f"This service is not ready to book yet. Please contact {provider}.")
        if data.get("website"):
            return _error("Unable to process this request.")
        idempotency_key = request.headers.get("X-Idempotency-Key", "").strip()[:80] or None

        with transaction.atomic():
            mutex, _ = BookingMutex.objects.get_or_create(name="appointment-booking")
            BookingMutex.objects.select_for_update().get(pk=mutex.pk)
            if idempotency_key:
                existing = Appointment.objects.filter(idempotency_key=idempotency_key).first()
                if existing:
                    _, replay_start = parse_requested_datetime(
                        data.get("date", ""), data.get("time", "")
                    )
                    if (
                        existing.customer_name != name
                        or existing.phone_number != phone
                        or existing.service_id != service.pk
                        or existing.starts_at != replay_start
                    ):
                        return _error("This submission key was already used for a different request.", status=409)
                    return JsonResponse({"booking": _appointment_data(existing), "replayed": True})
            start = _parse_slot(data, service)
            appointment = Appointment(
                business=service.business,
                customer=(
                    request.user
                    if request.user.is_authenticated
                    and getattr(getattr(request.user, "account_profile", None), "role", None) == "customer"
                    else None
                ),
                service=service,
                customer_name=name,
                phone_number=phone,
                email=email,
                starts_at=start,
                ends_at=start + timedelta(minutes=service.duration_minutes),
                price_at_booking=service.price,
                notes=notes,
                idempotency_key=idempotency_key,
            )
            appointment.full_clean()
            appointment.save()
        return JsonResponse({"booking": _appointment_data(appointment)}, status=201)
    except Service.DoesNotExist:
        return _error("Choose a valid available service.")
    except ValueError as exc:
        return _error(str(exc))
    except LookupError as exc:
        return _error(str(exc), status=409)
    except ValidationError as exc:
        return _error("; ".join(exc.messages), status=409)
    except IntegrityError:
        return _error("Sorry, this time slot has just been booked. Please select another available time.", status=409)


@require_POST
def lookup_booking(request):
    try:
        data = _json_body(request)
    except ValueError as exc:
        return _error(str(exc))
    appointment = _find_customer_booking(data.get("reference"), data.get("phone"))
    if not appointment:
        return _error("We could not find a booking with those details.", status=404)
    return JsonResponse({"booking": _appointment_data(appointment)})


@require_POST
def update_booking(request):
    try:
        data = _json_body(request)
    except ValueError as exc:
        return _error(str(exc))
    try:
        with transaction.atomic():
            mutex, _ = BookingMutex.objects.get_or_create(name="appointment-booking")
            BookingMutex.objects.select_for_update().get(pk=mutex.pk)
            appointment = _find_customer_booking(data.get("reference"), data.get("phone"))
            if not appointment:
                return _error("We could not find a booking with those details.", status=404)
            if appointment.status in (Appointment.Status.CANCELLED, Appointment.Status.COMPLETED):
                return _error("This booking can no longer be changed.", status=409)
            now = timezone.now()
            if data.get("action") == "cancel":
                cutoff = now + timedelta(hours=settings.BUSINESS_CONFIG["cancellation_notice_hours"])
                if appointment.starts_at <= cutoff:
                    return _error("This appointment is within the cancellation notice period. Please contact Mercy.")
                appointment.status = Appointment.Status.CANCELLED
                appointment.save(update_fields=["status", "updated_at"])
            elif data.get("action") == "reschedule":
                cutoff = now + timedelta(hours=settings.BUSINESS_CONFIG["reschedule_notice_hours"])
                if appointment.starts_at <= cutoff:
                    return _error("This appointment is within the rescheduling notice period. Please contact Mercy.")
                start = _parse_slot(data, appointment.service, exclude_appointment=appointment)
                appointment.starts_at = start
                appointment.ends_at = start + timedelta(minutes=appointment.service.duration_minutes)
                appointment.status = Appointment.Status.PENDING
                appointment.save(update_fields=["starts_at", "ends_at", "status", "updated_at"])
            else:
                return _error("Choose cancel or reschedule.")
        return JsonResponse({"booking": _appointment_data(appointment)})
    except ValueError as exc:
        return _error(str(exc))
    except LookupError as exc:
        return _error(str(exc), status=409)
    except ValidationError as exc:
        return _error("; ".join(exc.messages), status=409)
    except IntegrityError:
        return _error("Sorry, this time slot has just been booked. Please select another available time.", status=409)
