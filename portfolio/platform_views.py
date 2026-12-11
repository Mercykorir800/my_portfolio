import json
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Case, IntegerField, Q, Value, When
from django.http import HttpResponseForbidden, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.text import slugify
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import (
    BlockedPeriodForm,
    BusinessProfileForm,
    CheckoutForm,
    ContactInquiryForm,
    ProductForm,
    RegistrationForm,
    ReviewForm,
    ServiceForm,
    WorkingHoursForm,
)
from . import mpesa
from .availability import available_slots, parse_requested_datetime
from .models import (
    AccountProfile,
    Appointment,
    BlockedPeriod,
    BusinessProfile,
    BookingMutex,
    FAQ,
    FavoriteProfessional,
    FavoriteService,
    Order,
    OrderItem,
    Product,
    Review,
    Service,
    ServiceCategory,
    WorkingHours,
)


FEATURED_SERVICE_ORDER = [
    "Selfie Curls",
    "Sister Locs",
    "Bonjour Curls",
    "Kids Hair",
    "Knotless Braids",
    "Havana Plus",
    "Dreadlocks",
]


def _public_service_order(queryset):
    ranking = Case(
        *[When(name=name, then=Value(index)) for index, name in enumerate(FEATURED_SERVICE_ORDER)],
        default=Value(len(FEATURED_SERVICE_ORDER)),
        output_field=IntegerField(),
    )
    return queryset.order_by(ranking, "name")


def _active_categories():
    return ServiceCategory.objects.filter(
        is_active=True,
        services__is_available=True,
        services__business__status=BusinessProfile.Status.APPROVED,
    ).distinct()


def _user_role(user):
    profile = getattr(user, "account_profile", None)
    return profile.role if profile else None


def _owned_business(user):
    return get_object_or_404(BusinessProfile, owner=user)


def home(request):
    context = {
        "categories": _active_categories(),
        "popular_services": _public_service_order(
            Service.objects.filter(
                is_available=True,
                business__status=BusinessProfile.Status.APPROVED,
                category__is_active=True,
            ).select_related("business", "category").prefetch_related("images")
        )[:8],
        "featured_professionals": BusinessProfile.objects.filter(
            status=BusinessProfile.Status.APPROVED
        ).select_related("owner")[:6],
        "featured_reviews": Review.objects.filter(
            is_published=True,
            is_verified=True,
        ).select_related("service", "appointment__business")[:3],
        "shop_products": Product.objects.filter(
            is_active=True,
            business__status=BusinessProfile.Status.APPROVED,
        ).select_related("business", "category")[:4],
    }
    return render(request, "glomora/home.html", context)


def services_directory(request):
    services = Service.objects.filter(
        is_available=True,
        business__status=BusinessProfile.Status.APPROVED,
        category__is_active=True,
    ).select_related("business", "category").prefetch_related("images")
    selected_category = request.GET.get("category", "")
    query = request.GET.get("q", "").strip()
    price_range = request.GET.get("price_range", "")
    location = request.GET.get("location", "")
    professional = request.GET.get("professional", "")
    rating = request.GET.get("rating", "")

    if selected_category:
        services = services.filter(category__slug=selected_category)
    if query:
        services = services.filter(
            Q(name__icontains=query)
            | Q(description__icontains=query)
            | Q(business__name__icontains=query)
            | Q(category__name__icontains=query)
        )
    if price_range:
        if price_range == "0-1500":
            services = services.filter(
                Q(pricing_type="fixed", price__lte=1500)
                | Q(pricing_type="starting_from", price_min__lte=1500)
                | Q(pricing_type="price_range", price_min__lte=1500)
            )
        elif price_range == "1500-3000":
            services = services.filter(
                Q(pricing_type="fixed", price__gt=1500, price__lte=3000)
                | Q(pricing_type="starting_from", price_min__gt=1500, price_min__lte=3000)
                | Q(pricing_type="price_range", price_min__gt=1500, price_min__lte=3000)
            )
        elif price_range == "3000-5000":
            services = services.filter(
                Q(pricing_type="fixed", price__gt=3000, price__lte=5000)
                | Q(pricing_type="starting_from", price_min__gt=3000, price_min__lte=5000)
                | Q(pricing_type="price_range", price_min__gt=3000, price_min__lte=5000)
            )
        elif price_range == "5000+":
            services = services.filter(
                Q(pricing_type="fixed", price__gt=5000)
                | Q(pricing_type="starting_from", price_min__gt=5000)
                | Q(pricing_type="price_range", price_min__gt=5000)
            )
    if location:
        services = services.filter(
            Q(business__county__icontains=location)
            | Q(business__town__icontains=location)
            | Q(business__address__icontains=location)
        )
    if professional:
        services = services.filter(business__name__icontains=professional)
    if rating:
        # Filter by services that have reviews with average rating >= threshold
        from django.db.models import Avg
        services = services.filter(
            reviews__rating__gte=int(rating),
            reviews__is_published=True,
        ).distinct()

    # Get unique locations for filter dropdown
    locations = BusinessProfile.objects.filter(
        status=BusinessProfile.Status.APPROVED
    ).exclude(county="").values_list("county", flat=True).distinct()

    # Get unique business names for professional filter
    professionals = BusinessProfile.objects.filter(
        status=BusinessProfile.Status.APPROVED
    ).values_list("name", flat=True).distinct()

    return render(request, "glomora/services.html", {
        "categories": _active_categories(),
        "selected_category": selected_category,
        "query": query,
        "price_range": price_range,
        "location": location,
        "professional": professional,
        "rating": rating,
        "locations": locations,
        "professionals_list": professionals,
        "services": _public_service_order(services),
    })


def service_detail(request, pk):
    service = get_object_or_404(
        Service.objects.select_related("business", "category").prefetch_related("images"),
        pk=pk,
        is_available=True,
        business__status=BusinessProfile.Status.APPROVED,
    )
    related = Service.objects.filter(
        category=service.category,
        is_available=True,
        business__status=BusinessProfile.Status.APPROVED,
    ).exclude(pk=service.pk).select_related("business")[:4]
    return render(request, "glomora/service_detail.html", {"service": service, "related_services": related})


def professionals_directory(request):
    professionals = BusinessProfile.objects.filter(status=BusinessProfile.Status.APPROVED)
    query = request.GET.get("q", "").strip()
    business_type = request.GET.get("type", "")
    if query:
        professionals = professionals.filter(
            Q(name__icontains=query) | Q(description__icontains=query) | Q(services__name__icontains=query)
        ).distinct()
    if business_type:
        professionals = professionals.filter(business_type=business_type)
    return render(request, "glomora/professionals.html", {
        "professionals": professionals,
        "business_types": BusinessProfile.BusinessType.choices,
        "selected_type": business_type,
        "query": query,
    })


def professional_detail(request, slug):
    professional = get_object_or_404(
        BusinessProfile.objects.prefetch_related("services__category", "services__images"),
        slug=slug,
        status=BusinessProfile.Status.APPROVED,
    )
    reviews = Review.objects.filter(
        is_published=True,
        is_verified=True,
        appointment__business=professional,
    ).select_related("service", "customer")
    services = _public_service_order(
        professional.services.filter(is_available=True).select_related("category").prefetch_related("images")
    )
    return render(request, "glomora/professional_detail.html", {
        "professional": professional,
        "services": services,
        "reviews": reviews,
    })


def shop(request):
    products = Product.objects.filter(
        is_active=True,
        business__status=BusinessProfile.Status.APPROVED,
        category__is_active=True,
    ).select_related("business", "category")
    category = request.GET.get("category", "")
    query = request.GET.get("q", "").strip()
    if category:
        products = products.filter(category__slug=category)
    if query:
        products = products.filter(Q(name__icontains=query) | Q(description__icontains=query))
    return render(request, "glomora/shop.html", {
        "products": products,
        "categories": ServiceCategory.objects.filter(is_active=True),
        "selected_category": category,
        "query": query,
    })


def about(request):
    return render(request, "glomora/about.html")


@require_POST
def assistant_reply(request):
    question = request.POST.get("question", "").strip()
    if not question or len(question) > 500:
        return JsonResponse({"error": "Ask a question up to 500 characters."}, status=400)
    normalized = question.casefold()
    businesses = list(BusinessProfile.objects.filter(status=BusinessProfile.Status.APPROVED))
    business = next((item for item in businesses if item.name.casefold() in normalized), None)
    services = list(
        Service.objects.filter(
            is_available=True,
            business__status=BusinessProfile.Status.APPROVED,
            category__is_active=True,
        ).select_related("business", "category")
    )
    matching_services = [item for item in services if item.name.casefold() in normalized]
    if matching_services:
        lines = []
        for service in matching_services[:4]:
            price = f"KES {service.price:,}" if service.is_price_configured else "Price not configured yet"
            duration = f"{service.duration_minutes} minutes" if service.is_duration_configured else "Duration not configured yet"
            lines.append(f"{service.name} with {service.business.name}: {price}; estimated time {duration}.")
        answer = " ".join(lines)
    elif any(word in normalized for word in ("price", "cost", "how much")):
        answer = "Prices are set by each professional. Open a service listing to see a confirmed price, or contact the provider if it says price to be confirmed."
    elif any(word in normalized for word in ("available", "services", "offer", "do you do")):
        names = ", ".join(item.name for item in services[:12])
        answer = f"Services currently listed on Glomora include: {names}." if names else "There are no services published yet. Please check back soon."
    elif any(word in normalized for word in ("hour", "open", "opening", "schedule")):
        if business:
            hours = business.working_hours.filter(is_open=True).order_by("weekday")
            answer = "; ".join(
                f"{item.get_weekday_display()}: {item.opens_at.strftime('%H:%M')}–{item.closes_at.strftime('%H:%M')}"
                for item in hours
            ) or f"{business.name} has not published opening hours yet."
        else:
            answer = "Opening hours are set by each professional. Visit a professional's profile to see their published availability."
    elif any(word in normalized for word in ("where", "location", "address", "directions")):
        answer = (
            f"{business.name}: {business.address or 'Location not provided yet.'}"
            if business else
            "Each professional lists their location on their profile when they have provided one. Glomora does not guess addresses."
        )
    elif any(word in normalized for word in ("phone", "contact", "call")):
        answer = (
            f"Contact {business.name} at {business.phone}."
            if business and business.phone else
            "Open the professional's profile for their contact details. If no details are listed, please send us a message on the Contact page."
        )
    elif any(word in normalized for word in ("book", "appointment", "cancel", "reschedule")):
        answer = "Choose a service to see its live availability and request a time. Existing bookings can be managed using the booking reference and phone number."
    else:
        faq = FAQ.objects.filter(is_published=True).filter(
            Q(question__icontains=question) | Q(answer__icontains=question)
        ).first()
        answer = faq.answer if faq else "I don't have a confirmed answer for that yet. Please contact the professional from their profile, or send Glomora a message through the Contact page."
    return JsonResponse({"answer": answer, "book_url": "/services/"})


def contact(request):
    form = ContactInquiryForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Thanks for reaching out. The Glomora team will be in touch.")
        return redirect("contact")
    return render(request, "glomora/contact.html", {"form": form})


def register(request):
    initial = {}
    if request.GET.get("role") == AccountProfile.Role.PROFESSIONAL:
        initial["role"] = AccountProfile.Role.PROFESSIONAL
    form = RegistrationForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        role = form.cleaned_data["role"]
        with transaction.atomic():
            user = form.save(commit=False)
            user.email = form.cleaned_data["email"]
            user.first_name = form.cleaned_data["first_name"]
            user.last_name = form.cleaned_data["last_name"]
            user.save()
            AccountProfile.objects.create(user=user, role=role, phone=form.cleaned_data["phone"])
            if role == AccountProfile.Role.PROFESSIONAL:
                business_name = form.cleaned_data["business_name"].strip()
                base_slug = slugify(business_name) or f"professional-{user.pk}"
                slug = base_slug
                suffix = 2
                while BusinessProfile.objects.filter(slug=slug).exists():
                    slug = f"{base_slug}-{suffix}"
                    suffix += 1
                BusinessProfile.objects.create(
                    owner=user,
                    name=business_name,
                    slug=slug,
                    business_type=form.cleaned_data.get("business_type") or BusinessProfile.BusinessType.INDEPENDENT,
                    phone=form.cleaned_data["phone"],
                    status=BusinessProfile.Status.PENDING,
                )
        login(request, user)
        messages.success(
            request,
            "Your professional profile is ready and awaiting admin approval."
            if role == AccountProfile.Role.PROFESSIONAL else "Welcome to Glomora. Your account is ready.",
        )
        return redirect("dashboard")
    return render(request, "glomora/accounts/register.html", {"form": form})


def sign_in(request):
    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.get_user())
        next_url = request.POST.get("next") or request.GET.get("next", "")
        if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
            return redirect(next_url)
        return redirect("dashboard")
    return render(request, "glomora/accounts/login.html", {
        "form": form,
        "next": request.GET.get("next", ""),
    })


@require_POST
def sign_out(request):
    logout(request)
    return redirect("home")


@login_required
def dashboard(request):
    if request.user.is_staff:
        return redirect("admin:index")
    role = _user_role(request.user)
    if role == AccountProfile.Role.PROFESSIONAL:
        return redirect("professional-dashboard")
    if role == AccountProfile.Role.CUSTOMER:
        return redirect("customer-dashboard")
    return HttpResponseForbidden("This account needs a customer or professional profile.")


@login_required
def professional_dashboard(request):
    if _user_role(request.user) != AccountProfile.Role.PROFESSIONAL:
        return HttpResponseForbidden("Professional accounts only.")
    business = _owned_business(request.user)
    profile_form = BusinessProfileForm(request.POST or None, request.FILES or None, instance=business)
    if request.method == "POST" and request.POST.get("form_name") == "business" and profile_form.is_valid():
        profile_form.save()
        messages.success(request, "Business profile updated.")
        return redirect("professional-dashboard")
    appointments = business.appointments.filter(
        starts_at__gte=timezone.now(),
        status__in=[Appointment.Status.PENDING, Appointment.Status.CONFIRMED],
    ).select_related("customer", "service").order_by("starts_at")[:30]
    return render(request, "glomora/dashboards/professional.html", {
        "business": business,
        "profile_form": profile_form,
        "services": business.services.select_related("category"),
        "appointments": appointments,
        "working_hours": business.working_hours.all(),
        "blocked_periods": business.blocked_periods.filter(date__gte=timezone.localdate()),
        "products": business.products.select_related("category"),
    })


@login_required
def professional_service(request, pk=None):
    if _user_role(request.user) != AccountProfile.Role.PROFESSIONAL:
        return HttpResponseForbidden("Professional accounts only.")
    business = _owned_business(request.user)
    instance = get_object_or_404(Service, pk=pk, business=business) if pk else None
    form = ServiceForm(request.POST or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        service = form.save(commit=False)
        service.business = business
        service.save()
        messages.success(request, "Service saved. Confirm its price and duration before enabling online booking.")
        return redirect("professional-dashboard")
    return render(request, "glomora/dashboards/service_form.html", {"form": form, "service": instance})


@login_required
@require_POST
def professional_service_delete(request, pk):
    if _user_role(request.user) != AccountProfile.Role.PROFESSIONAL:
        return HttpResponseForbidden("Professional accounts only.")
    service = get_object_or_404(Service, pk=pk, business=_owned_business(request.user))
    if service.appointments.exists():
        service.is_available = False
        service.save(update_fields=["is_available", "updated_at"])
        messages.success(request, "This service has active bookings, so it was hidden instead of deleted.")
    else:
        service.delete()
        messages.success(request, "Service removed.")
    return redirect("professional-dashboard")


@login_required
def professional_hours(request):
    if _user_role(request.user) != AccountProfile.Role.PROFESSIONAL:
        return HttpResponseForbidden("Professional accounts only.")
    business = _owned_business(request.user)
    form = WorkingHoursForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        hours = form.save(commit=False)
        WorkingHours.objects.update_or_create(
            business=business,
            weekday=hours.weekday,
            defaults={
                "is_open": hours.is_open,
                "opens_at": hours.opens_at,
                "closes_at": hours.closes_at,
                "break_starts_at": hours.break_starts_at,
                "break_ends_at": hours.break_ends_at,
            },
        )
        messages.success(request, "Availability updated.")
        return redirect("professional-dashboard")
    return render(request, "glomora/dashboards/hours_form.html", {"form": form})


@login_required
def professional_blocked_period(request):
    if _user_role(request.user) != AccountProfile.Role.PROFESSIONAL:
        return HttpResponseForbidden("Professional accounts only.")
    business = _owned_business(request.user)
    form = BlockedPeriodForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        blocked = form.save(commit=False)
        blocked.business = business
        blocked.save()
        messages.success(request, "Unavailable time was blocked.")
        return redirect("professional-dashboard")
    return render(request, "glomora/dashboards/blocked_form.html", {
        "form": form,
        "blocked_periods": business.blocked_periods.filter(date__gte=timezone.localdate()),
    })


@login_required
@require_POST
def professional_blocked_period_delete(request, pk):
    if _user_role(request.user) != AccountProfile.Role.PROFESSIONAL:
        return HttpResponseForbidden("Professional accounts only.")
    blocked = get_object_or_404(BlockedPeriod, pk=pk, business=_owned_business(request.user))
    blocked.delete()
    messages.success(request, "Unavailable time removed.")
    return redirect("professional-dashboard")


@login_required
@require_POST
def professional_appointment_action(request, pk, action):
    if _user_role(request.user) != AccountProfile.Role.PROFESSIONAL:
        return HttpResponseForbidden("Professional accounts only.")
    business = _owned_business(request.user)
    appointment = get_object_or_404(Appointment, pk=pk, business=business)
    if appointment.status != Appointment.Status.PENDING:
        messages.error(request, "Only pending appointments can be confirmed or declined.")
    elif action == "confirm":
        appointment.status = Appointment.Status.CONFIRMED
        appointment.save(update_fields=["status", "updated_at"])
        messages.success(request, "Appointment confirmed.")
    elif action == "decline":
        appointment.status = Appointment.Status.CANCELLED
        appointment.save(update_fields=["status", "updated_at"])
        messages.success(request, "Appointment declined.")
    else:
        messages.error(request, "Unknown appointment action.")
    return redirect("professional-dashboard")


@login_required
def professional_product(request, pk=None):
    if _user_role(request.user) != AccountProfile.Role.PROFESSIONAL:
        return HttpResponseForbidden("Professional accounts only.")
    business = _owned_business(request.user)
    instance = get_object_or_404(Product, pk=pk, business=business) if pk else None
    form = ProductForm(request.POST or None, request.FILES or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        product = form.save(commit=False)
        product.business = business
        base_slug = slugify(product.name) or "product"
        slug = base_slug
        suffix = 2
        while Product.objects.filter(business=business, slug=slug).exclude(pk=product.pk).exists():
            slug = f"{base_slug}-{suffix}"
            suffix += 1
        product.slug = slug
        product.save()
        messages.success(request, "Product saved.")
        return redirect("professional-dashboard")
    return render(request, "glomora/dashboards/product_form.html", {"form": form, "product": instance})


@login_required
@require_POST
def professional_product_delete(request, pk):
    if _user_role(request.user) != AccountProfile.Role.PROFESSIONAL:
        return HttpResponseForbidden("Professional accounts only.")
    product = get_object_or_404(Product, pk=pk, business=_owned_business(request.user))
    product.delete()
    messages.success(request, "Product removed.")
    return redirect("professional-dashboard")


@login_required
def customer_dashboard(request):
    if _user_role(request.user) != AccountProfile.Role.CUSTOMER:
        return HttpResponseForbidden("Customer accounts only.")
    appointments = request.user.appointments.select_related("service", "business").order_by("-starts_at")
    return render(request, "glomora/dashboards/customer.html", {
        "appointments": appointments,
        "orders": request.user.orders.prefetch_related("items"),
        "favorite_professionals": request.user.favorite_professionals.select_related("business"),
        "favorite_services": request.user.favorite_services.select_related("service", "service__business"),
        "reviewable_appointments": appointments.filter(
            status=Appointment.Status.COMPLETED,
            review__isnull=True,
        ),
    })


@login_required
@require_POST
def customer_appointment_action(request, pk, action):
    if _user_role(request.user) != AccountProfile.Role.CUSTOMER:
        return HttpResponseForbidden("Customer accounts only.")
    try:
        with transaction.atomic():
            mutex, _ = BookingMutex.objects.get_or_create(name="appointment-booking")
            BookingMutex.objects.select_for_update().get(pk=mutex.pk)
            appointment = get_object_or_404(
                Appointment.objects.select_related("service", "business"),
                pk=pk,
                customer=request.user,
            )
            if appointment.status not in (Appointment.Status.PENDING, Appointment.Status.CONFIRMED):
                messages.error(request, "This appointment can no longer be changed.")
            elif action == "cancel":
                cutoff = timezone.now() + timedelta(
                    hours=settings.BUSINESS_CONFIG["cancellation_notice_hours"]
                )
                if appointment.starts_at <= cutoff:
                    messages.error(request, "This appointment is within the cancellation notice period. Please contact the professional.")
                else:
                    appointment.status = Appointment.Status.CANCELLED
                    appointment.save(update_fields=["status", "updated_at"])
                    messages.success(request, "Appointment cancelled.")
            elif action == "reschedule":
                cutoff = timezone.now() + timedelta(
                    hours=settings.BUSINESS_CONFIG["reschedule_notice_hours"]
                )
                if appointment.starts_at <= cutoff:
                    messages.error(request, "This appointment is within the rescheduling notice period. Please contact the professional.")
                else:
                    day, start = parse_requested_datetime(
                        request.POST.get("date", ""),
                        request.POST.get("time", ""),
                    )
                    if start <= timezone.now():
                        raise ValueError("Appointments must be booked in the future.")
                    if not any(
                        slot == start
                        for slot in available_slots(day, appointment.service, exclude_appointment=appointment)
                    ):
                        raise ValueError("Sorry, this time slot has just been booked. Please select another available time.")
                    appointment.starts_at = start
                    appointment.ends_at = start + timedelta(
                        minutes=appointment.service.duration_minutes
                    )
                    appointment.status = Appointment.Status.PENDING
                    appointment.full_clean()
                    appointment.save(update_fields=["starts_at", "ends_at", "status", "updated_at"])
                    messages.success(request, "Reschedule request sent. Your professional will confirm the new time.")
            else:
                messages.error(request, "Unknown appointment action.")
    except ValueError as exc:
        messages.error(request, str(exc))
    except ValidationError as exc:
        messages.error(request, "; ".join(exc.messages))
    return redirect("customer-dashboard")


@login_required
@require_POST
def submit_review(request):
    if _user_role(request.user) != AccountProfile.Role.CUSTOMER:
        return HttpResponseForbidden("Customer accounts only.")
    form = ReviewForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Add a valid rating and review.")
        return redirect("customer-dashboard")
    appointment = get_object_or_404(
        Appointment,
        reference=form.cleaned_data["appointment_reference"].strip().upper(),
        customer=request.user,
        status=Appointment.Status.COMPLETED,
    )
    if Review.objects.filter(appointment=appointment).exists():
        messages.error(request, "A review has already been submitted for this appointment.")
        return redirect("customer-dashboard")
    Review.objects.create(
        customer=request.user,
        customer_name=request.user.get_full_name() or request.user.get_username(),
        appointment=appointment,
        service=appointment.service,
        rating=form.cleaned_data["rating"],
        quote=form.cleaned_data["quote"],
        is_verified=True,
        is_published=False,
    )
    messages.success(request, "Thank you. Your verified review is awaiting moderation.")
    return redirect("customer-dashboard")


@login_required
@require_POST
def toggle_favorite(request, kind, pk):
    if _user_role(request.user) != AccountProfile.Role.CUSTOMER:
        return HttpResponseForbidden("Customer accounts only.")
    if kind == "professional":
        target = get_object_or_404(BusinessProfile, pk=pk, status=BusinessProfile.Status.APPROVED)
        favorite, _ = FavoriteProfessional.objects.get_or_create(customer=request.user, business=target)
    elif kind == "service":
        target = get_object_or_404(Service, pk=pk, is_available=True)
        favorite, _ = FavoriteService.objects.get_or_create(customer=request.user, service=target)
    else:
        return HttpResponseForbidden("Unknown favorite type.")
    favorite.delete()
    return redirect(request.META.get("HTTP_REFERER") or "customer-dashboard")


@require_POST
def add_to_cart(request, product_id):
    product = get_object_or_404(
        Product,
        pk=product_id,
        is_active=True,
        business__status=BusinessProfile.Status.APPROVED,
    )
    try:
        quantity = int(request.POST.get("quantity", "1"))
    except ValueError:
        quantity = 0
    if quantity < 1 or quantity > 20:
        messages.error(request, "Choose a quantity between 1 and 20.")
        return redirect("shop")
    cart = request.session.get("market_cart", {})
    if not isinstance(cart, dict):
        cart = {}
    product_key = str(product.pk)
    try:
        old_quantity = int(cart.get(product_key, 0))
    except (TypeError, ValueError):
        old_quantity = 0
    cart[product_key] = min(20, max(old_quantity, 0) + quantity)
    request.session["market_cart"] = cart
    messages.success(request, f"{product.name} added to your cart.")
    return redirect(request.META.get("HTTP_REFERER") or "shop")


@require_POST
def remove_from_cart(request, product_id):
    cart = request.session.get("market_cart", {})
    if not isinstance(cart, dict):
        cart = {}
    cart.pop(str(product_id), None)
    request.session["market_cart"] = cart
    return redirect("checkout")


def cart(request):
    stored = request.session.get("market_cart", {})
    if not isinstance(stored, dict):
        stored = {}
        request.session["market_cart"] = {}
    product_ids = [int(key) for key in stored if str(key).isdigit()]
    products = Product.objects.filter(
        pk__in=product_ids,
        is_active=True,
        business__status=BusinessProfile.Status.APPROVED,
    ).select_related("business")
    items = []
    for product in products:
        try:
            quantity = int(stored.get(str(product.pk), 0))
        except (TypeError, ValueError):
            quantity = 0
        if 1 <= quantity <= 20:
            items.append({"product": product, "quantity": quantity})
    return render(request, "glomora/cart.html", {
        "cart_items": items,
        "total": sum(item["product"].price * item["quantity"] for item in items),
        "mpesa_ready": mpesa.configured(),
    })


@login_required
def checkout(request):
    if _user_role(request.user) != AccountProfile.Role.CUSTOMER:
        return HttpResponseForbidden("Customer accounts only.")
    cart = request.session.get("market_cart", {})
    if not isinstance(cart, dict):
        cart = {}
        request.session["market_cart"] = {}
    products = Product.objects.filter(
        pk__in=[int(key) for key in cart if str(key).isdigit()],
        is_active=True,
        business__status=BusinessProfile.Status.APPROVED,
    ).select_related("business", "category")
    cart_items = []
    for product in products:
        try:
            quantity = int(cart.get(str(product.pk), 1))
        except (TypeError, ValueError):
            quantity = 0
        if 1 <= quantity <= 20:
            cart_items.append({"product": product, "quantity": quantity})
    total = sum(item["product"].price * item["quantity"] for item in cart_items)
    phone_initial = request.user.account_profile.phone
    form = CheckoutForm(request.POST or None, initial={"phone": phone_initial})
    if request.method == "POST":
        if not cart_items:
            messages.error(request, "Your cart is empty.")
        elif form.is_valid() and any(
            item["quantity"] > item["product"].stock_quantity for item in cart_items
        ):
            messages.error(request, "A cart quantity exceeds the seller's current stock. Update your cart.")
        elif form.is_valid():
            if mpesa.configured():
                try:
                    payer_phone = mpesa.normalize_msisdn(form.cleaned_data["phone"])
                except mpesa.MpesaError as exc:
                    form.add_error("phone", str(exc))
                    payer_phone = ""
            else:
                payer_phone = form.cleaned_data["phone"]
            if form.is_valid():
                with transaction.atomic():
                    order = Order.objects.create(
                        customer=request.user,
                        status=Order.Status.AWAITING_PAYMENT if mpesa.configured() else Order.Status.CHECKOUT_STARTED,
                        payment_status=Order.PaymentStatus.PENDING if mpesa.configured() else Order.PaymentStatus.NOT_CONFIGURED,
                        total_price=total,
                        contact_phone=form.cleaned_data["phone"],
                        delivery_address=form.cleaned_data["delivery_address"],
                    )
                    OrderItem.objects.bulk_create([
                        OrderItem(
                            order=order,
                            product=item["product"],
                            product_name=item["product"].name,
                            unit_price=item["product"].price,
                            quantity=item["quantity"],
                        )
                        for item in cart_items
                    ])
                if mpesa.configured():
                    try:
                        prompt = mpesa.stk_push(
                            phone=payer_phone,
                            amount=total,
                            reference=order.reference,
                            callback_url=mpesa.callback_url_for(request),
                        )
                    except mpesa.MpesaError as exc:
                        order.payment_status = Order.PaymentStatus.FAILED
                        order.status = Order.Status.CHECKOUT_STARTED
                        order.mpesa_result_desc = str(exc)[:255]
                        order.save(update_fields=["payment_status", "status", "mpesa_result_desc"])
                        messages.error(request, str(exc))
                    else:
                        order.mpesa_merchant_request_id = prompt.get("MerchantRequestID", "")[:64]
                        order.mpesa_checkout_request_id = prompt.get("CheckoutRequestID", "")[:64]
                        order.mpesa_result_desc = prompt.get("CustomerMessage", "")[:255]
                        order.save(update_fields=[
                            "mpesa_merchant_request_id", "mpesa_checkout_request_id", "mpesa_result_desc",
                        ])
                        request.session["market_cart"] = {}
                        messages.info(request, "Check your phone and enter your M-Pesa PIN to approve the payment.")
                else:
                    request.session["market_cart"] = {}
                    messages.warning(
                        request,
                        "Checkout request saved. No payment was taken; Glomora's payment gateway is not connected yet.",
                    )
                return render(request, "glomora/checkout.html", {
                    "order": order,
                    "cart_items": [],
                    "total": total,
                    "form": form,
                })
    return render(request, "glomora/checkout.html", {
        "cart_items": cart_items,
        "total": total,
        "mpesa_ready": mpesa.configured(),
        "form": form,
    })


@login_required
def mpesa_order_status(request, pk):
    if _user_role(request.user) != AccountProfile.Role.CUSTOMER:
        return HttpResponseForbidden("Customer accounts only.")
    order = get_object_or_404(Order, pk=pk, customer=request.user)
    if order.payment_status == Order.PaymentStatus.PENDING and order.mpesa_checkout_request_id:
        try:
            payload = mpesa.query_stk(order.mpesa_checkout_request_id)
            code, description, receipt = mpesa.result_from_payload(payload)
            mpesa.record_result(order, code, description, receipt)
            order.refresh_from_db()
        except mpesa.MpesaError:
            pass
    return JsonResponse({
        "payment_status": order.payment_status,
        "status": order.status,
        "receipt": order.mpesa_receipt,
        "detail": order.mpesa_result_desc,
    })


@csrf_exempt
@require_POST
def mpesa_callback(request):
    try:
        payload = json.loads(request.body.decode() or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"ResultCode": 1, "ResultDesc": "Invalid payload."}, status=400)
    callback = payload.get("Body", {}).get("stkCallback", {})
    checkout_id = callback.get("CheckoutRequestID", "")
    order = Order.objects.filter(mpesa_checkout_request_id=checkout_id).first() if checkout_id else None
    if order is None:
        return JsonResponse({"ResultCode": 0, "ResultDesc": "Accepted."})
    code, description, receipt = mpesa.result_from_payload(payload)
    mpesa.record_result(order, code, description, receipt)
    return JsonResponse({"ResultCode": 0, "ResultDesc": "Accepted."})
