from datetime import datetime, time, timedelta

from django.utils import timezone

from .models import Appointment, BlockedPeriod, WorkingHours


SLOT_INTERVAL_MINUTES = 30


def overlaps(start, end, other_start, other_end):
    return start < other_end and end > other_start


def available_slots(day, service, *, exclude_appointment=None):
    if not service.bookable:
        return []

    working_hours = WorkingHours.objects.filter(
        business_id=service.business_id,
        weekday=day.weekday(),
        is_open=True,
    ).first()
    if not working_hours or not working_hours.opens_at or not working_hours.closes_at:
        return []

    opening = timezone.make_aware(datetime.combine(day, working_hours.opens_at))
    closing = timezone.make_aware(datetime.combine(day, working_hours.closes_at))
    occupied = list(
        Appointment.objects.filter(
            business_id=service.business_id,
            starts_at__lt=closing,
            ends_at__gt=opening,
        )
        .exclude(status__in=[Appointment.Status.CANCELLED, Appointment.Status.COMPLETED])
        .exclude(pk=getattr(exclude_appointment, "pk", None))
        .values_list("starts_at", "ends_at")
    )
    blocked = list(BlockedPeriod.objects.filter(business_id=service.business_id, date=day))
    breaks = []
    if working_hours.break_starts_at and working_hours.break_ends_at:
        breaks.append((
            timezone.make_aware(datetime.combine(day, working_hours.break_starts_at)),
            timezone.make_aware(datetime.combine(day, working_hours.break_ends_at)),
        ))

    current_time = working_hours.opens_at
    step = timedelta(minutes=SLOT_INTERVAL_MINUTES)
    duration = timedelta(minutes=service.duration_minutes)
    now = timezone.localtime()
    result = []
    while True:
        start = timezone.make_aware(datetime.combine(day, current_time))
        end = start + duration
        if end > closing:
            break
        if start > now and not any(
            overlaps(start, end, other_start, other_end)
            for other_start, other_end in occupied + breaks
        ):
            blocked_out = False
            for period in blocked:
                if period.is_all_day:
                    blocked_out = True
                    break
                block_start = timezone.make_aware(datetime.combine(day, period.starts_at))
                block_end = timezone.make_aware(datetime.combine(day, period.ends_at))
                if overlaps(start, end, block_start, block_end):
                    blocked_out = True
                    break
            if not blocked_out:
                result.append(start)
        current_time = (datetime.combine(day, current_time) + step).time()

    return result


def parse_requested_datetime(day_value, time_value):
    day = datetime.strptime(day_value, "%Y-%m-%d").date()
    requested_time = time.fromisoformat(time_value)
    start = timezone.make_aware(datetime.combine(day, requested_time))
    return day, start
