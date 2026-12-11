import re
import secrets
import string

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.utils.text import slugify


def booking_reference():
    alphabet = string.ascii_uppercase + string.digits
    return "GL-" + "".join(secrets.choice(alphabet) for _ in range(8))


class ServiceCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=110, unique=True)
    description = models.TextField(blank=True)
    image_url = models.URLField(blank=True)
    icon = models.CharField(max_length=50, blank=True)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "name"]
        verbose_name_plural = "service categories"

    def __str__(self):
        return self.name


class BusinessProfile(models.Model):
    class BusinessType(models.TextChoices):
        SALON = "salon", "Salon"
        SPA = "spa", "Spa"
        NAIL_STUDIO = "nail_studio", "Nail studio"
        BARBER_SHOP = "barber_shop", "Barber shop"
        MAKEUP_STUDIO = "makeup_studio", "Makeup studio"
        FASHION_BOUTIQUE = "fashion_boutique", "Fashion boutique"
        WELLNESS = "wellness", "Wellness & fitness"
        INDEPENDENT = "independent", "Independent professional"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending approval"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    owner = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        related_name="business_profile",
        on_delete=models.SET_NULL,
    )
    name = models.CharField(max_length=160)
    slug = models.SlugField(max_length=180, unique=True)
    business_type = models.CharField(max_length=24, choices=BusinessType.choices, default=BusinessType.INDEPENDENT)
    description = models.TextField(blank=True)
    logo = models.ImageField(upload_to="business-logos/", blank=True)
    image_url = models.URLField(blank=True)
    phone = models.CharField(max_length=24, blank=True)
    whatsapp_number = models.CharField(
        max_length=24,
        blank=True,
        validators=[RegexValidator(
            regex=r"^\+?[\d\s()-]{7,24}$",
            message="Enter a phone number with country code and digits.",
        )],
        help_text="Include country code, e.g. 2547XXXXXXXX.",
    )
    address = models.CharField(max_length=240, blank=True)
    county = models.CharField(max_length=100, blank=True, help_text="Kenyan county, e.g. Nairobi, Mombasa.")
    town = models.CharField(max_length=100, blank=True, help_text="Town, suburb or estate within the county.")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_featured", "name"]
        verbose_name_plural = "businesses and professionals"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    @property
    def image_url_or_logo(self):
        return self.logo.url if self.logo else self.image_url

    @property
    def whatsapp_link_number(self):
        return re.sub(r"\D", "", self.whatsapp_number)


class AccountProfile(models.Model):
    class Role(models.TextChoices):
        CUSTOMER = "customer", "Customer"
        PROFESSIONAL = "professional", "Professional"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="account_profile")
    role = models.CharField(max_length=16, choices=Role.choices, default=Role.CUSTOMER)
    phone = models.CharField(max_length=24, blank=True)
    avatar = models.ImageField(upload_to="profile-images/", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.get_username()} ({self.get_role_display()})"


class Service(models.Model):
    class PricingType(models.TextChoices):
        FIXED = "fixed", "Fixed price"
        STARTING_FROM = "starting_from", "Starting from"
        PRICE_RANGE = "price_range", "Price range"

    business = models.ForeignKey(
        BusinessProfile, null=True, blank=True, on_delete=models.CASCADE, related_name="services"
    )
    category = models.ForeignKey(
        ServiceCategory, null=True, blank=True, on_delete=models.SET_NULL, related_name="services"
    )
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=120, blank=True)
    description = models.TextField(blank=True)
    price = models.PositiveIntegerField(default=0, help_text="Fixed price in KES (used when pricing_type is fixed).")
    price_min = models.PositiveIntegerField(default=0, help_text="Starting price in KES.")
    price_max = models.PositiveIntegerField(null=True, blank=True, help_text="Maximum price in KES (for price ranges).")
    pricing_type = models.CharField(
        max_length=16,
        choices=PricingType.choices,
        default=PricingType.FIXED,
        help_text="How the price is displayed to customers.",
    )
    duration_minutes = models.PositiveSmallIntegerField(default=120)
    is_price_configured = models.BooleanField(
        default=False, help_text="Turn on only after confirming the real price."
    )
    is_duration_configured = models.BooleanField(
        default=False, help_text="Turn on only after confirming the expected duration."
    )
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["business", "name"], name="unique_business_service_name"),
        ]

    def __str__(self):
        return self.name

    def clean(self):
        if self.is_duration_configured and self.duration_minutes <= 0:
            raise ValidationError("A configured service duration must be greater than zero.")
        if self.pricing_type == self.PricingType.PRICE_RANGE and self.price_max is not None:
            if self.price_max < self.price_min:
                raise ValidationError("Maximum price must be greater than or equal to starting price.")
        if self.pricing_type == self.PricingType.STARTING_FROM and self.price_min <= 0:
            raise ValidationError("Starting price must be greater than zero.")

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    @property
    def bookable(self):
        return (
            self.is_available
            and self.is_price_configured
            and self.is_duration_configured
            and bool(self.business_id)
            and self.business.status == BusinessProfile.Status.APPROVED
            and bool(self.category_id)
            and self.category.is_active
        )

    @property
    def display_price(self):
        """Return a human-readable price string in KSh."""
        if not self.is_price_configured:
            return None
        if self.pricing_type == self.PricingType.FIXED:
            return f"KSh {self.price:,}"
        if self.pricing_type == self.PricingType.STARTING_FROM:
            return f"KSh {self.price_min:,} starting"
        if self.pricing_type == self.PricingType.PRICE_RANGE and self.price_max is not None:
            return f"KSh {self.price_min:,} – KSh {self.price_max:,}"
        return f"KSh {self.price:,}"

    @property
    def price_display_raw(self):
        """Return the primary numeric price for sorting/display (uses price_min for ranges)."""
        if self.pricing_type == self.PricingType.STARTING_FROM:
            return self.price_min
        if self.pricing_type == self.PricingType.PRICE_RANGE:
            return self.price_min
        return self.price


class ServiceImage(models.Model):
    service = models.ForeignKey(Service, related_name="images", on_delete=models.CASCADE)
    image = models.ImageField(upload_to="gallery/", blank=True)
    image_url = models.URLField(blank=True)
    video_url = models.URLField(blank=True)
    alt_text = models.CharField(max_length=180, blank=True)
    is_inspiration = models.BooleanField(
        default=True, help_text="Mark false only for Mercy's own completed work."
    )
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "id"]

    def __str__(self):
        return f"{self.service.name} image"


class WorkingHours(models.Model):
    WEEKDAYS = [
        (0, "Monday"),
        (1, "Tuesday"),
        (2, "Wednesday"),
        (3, "Thursday"),
        (4, "Friday"),
        (5, "Saturday"),
        (6, "Sunday"),
    ]
    business = models.ForeignKey(
        BusinessProfile, null=True, blank=True, on_delete=models.CASCADE, related_name="working_hours"
    )
    weekday = models.PositiveSmallIntegerField(choices=WEEKDAYS)
    is_open = models.BooleanField(default=False)
    opens_at = models.TimeField(null=True, blank=True)
    closes_at = models.TimeField(null=True, blank=True)
    break_starts_at = models.TimeField(null=True, blank=True)
    break_ends_at = models.TimeField(null=True, blank=True)

    class Meta:
        ordering = ["weekday"]
        verbose_name_plural = "working hours"
        constraints = [
            models.UniqueConstraint(fields=["business", "weekday"], name="unique_business_working_day"),
        ]

    def clean(self):
        if self.is_open:
            if not self.opens_at or not self.closes_at or self.opens_at >= self.closes_at:
                raise ValidationError("Open days need a valid opening and closing time.")
            if bool(self.break_starts_at) != bool(self.break_ends_at):
                raise ValidationError("Set both break times or leave both blank.")
            if self.break_starts_at and not (
                self.opens_at < self.break_starts_at < self.break_ends_at < self.closes_at
            ):
                raise ValidationError("The break must fall within working hours.")

    def __str__(self):
        return f"{self.business or 'Unassigned'} · {self.get_weekday_display()}"


class BlockedPeriod(models.Model):
    business = models.ForeignKey(
        BusinessProfile, null=True, blank=True, on_delete=models.CASCADE, related_name="blocked_periods"
    )
    date = models.DateField(db_index=True)
    is_all_day = models.BooleanField(default=True)
    starts_at = models.TimeField(null=True, blank=True)
    ends_at = models.TimeField(null=True, blank=True)
    reason = models.CharField(max_length=160, blank=True)

    class Meta:
        ordering = ["date", "starts_at"]

    def clean(self):
        if self.is_all_day:
            if self.starts_at or self.ends_at:
                raise ValidationError("All-day blocks must not have start or end times.")
        elif not self.starts_at or not self.ends_at or self.starts_at >= self.ends_at:
            raise ValidationError("Timed blocks need a valid start and end time.")

    def __str__(self):
        return f"{self.business or 'Unassigned'} · {self.date} - {self.reason or 'Unavailable'}"


class BookingMutex(models.Model):
    name = models.CharField(max_length=40, unique=True, default="appointment-booking")

    def __str__(self):
        return self.name


class Appointment(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmed"
        CANCELLED = "cancelled", "Cancelled"
        COMPLETED = "completed", "Completed"

    business = models.ForeignKey(
        BusinessProfile, null=True, blank=True, on_delete=models.PROTECT, related_name="appointments"
    )
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="appointments"
    )
    reference = models.CharField(max_length=11, unique=True, default=booking_reference, editable=False)
    service = models.ForeignKey(Service, on_delete=models.PROTECT, related_name="appointments")
    customer_name = models.CharField(max_length=120)
    phone_number = models.CharField(max_length=24)
    email = models.EmailField(blank=True)
    starts_at = models.DateTimeField(db_index=True)
    ends_at = models.DateTimeField()
    price_at_booking = models.PositiveIntegerField(help_text="Price in KES, saved when booked.")
    idempotency_key = models.CharField(max_length=80, unique=True, null=True, blank=True)
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["starts_at"]
        indexes = [models.Index(fields=["status", "starts_at"])]

    def clean(self):
        if self.service_id and self.business_id and self.service.business_id != self.business_id:
            raise ValidationError("The appointment's provider must match the service provider.")
        if self.starts_at and self.ends_at and self.starts_at >= self.ends_at:
            raise ValidationError("Appointment end must be after its start.")
        if self.status not in (self.Status.CANCELLED, self.Status.COMPLETED):
            conflict = Appointment.objects.filter(
                business_id=self.business_id,
                starts_at__lt=self.ends_at,
                ends_at__gt=self.starts_at,
            ).exclude(status__in=[self.Status.CANCELLED, self.Status.COMPLETED])
            if self.pk:
                conflict = conflict.exclude(pk=self.pk)
            if conflict.exists():
                raise ValidationError("This time overlaps another active appointment.")

    def __str__(self):
        return f"{self.reference} · {self.customer_name} · {self.starts_at:%Y-%m-%d %H:%M}"


class GalleryImage(models.Model):
    CATEGORY_CHOICES = [
        ("braids", "Braids"),
        ("twists", "Twists"),
        ("curls", "Curls"),
        ("locs", "Locs"),
        ("care", "Hair care"),
        ("other", "Other"),
    ]
    title = models.CharField(max_length=120)
    category = models.CharField(max_length=12, choices=CATEGORY_CHOICES, default="other")
    service = models.ForeignKey(Service, null=True, blank=True, on_delete=models.SET_NULL)
    image = models.ImageField(upload_to="gallery/", blank=True)
    image_url = models.URLField(blank=True)
    is_inspiration = models.BooleanField(default=True)
    is_published = models.BooleanField(default=True)
    sort_order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["sort_order", "-created_at"]

    def clean(self):
        if not self.image and not self.image_url:
            raise ValidationError("Upload an image or provide an image URL.")

    def __str__(self):
        return self.title


class Review(models.Model):
    customer_name = models.CharField(max_length=100)
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="reviews"
    )
    service = models.ForeignKey(Service, null=True, blank=True, on_delete=models.SET_NULL)
    appointment = models.OneToOneField(
        Appointment, null=True, blank=True, on_delete=models.SET_NULL, related_name="review"
    )
    quote = models.TextField()
    rating = models.PositiveSmallIntegerField(
        default=5,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    is_published = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.customer_name} review"


class FAQ(models.Model):
    question = models.CharField(max_length=200)
    answer = models.TextField()
    is_published = models.BooleanField(default=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "id"]

    def __str__(self):
        return self.question


class Product(models.Model):
    business = models.ForeignKey(BusinessProfile, on_delete=models.CASCADE, related_name="products")
    category = models.ForeignKey(ServiceCategory, on_delete=models.PROTECT, related_name="products")
    name = models.CharField(max_length=140)
    slug = models.SlugField(max_length=160, blank=True)
    description = models.TextField(blank=True)
    price = models.PositiveIntegerField(help_text="Price in KES.")
    image = models.ImageField(upload_to="products/", blank=True)
    image_url = models.URLField(blank=True)
    stock_quantity = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["business", "slug"], name="unique_business_product_slug"),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Order(models.Model):
    class Status(models.TextChoices):
        CHECKOUT_STARTED = "checkout_started", "Checkout started"
        AWAITING_PAYMENT = "awaiting_payment", "Awaiting payment"
        PAID = "paid", "Paid"
        CANCELLED = "cancelled", "Cancelled"

    class PaymentStatus(models.TextChoices):
        NOT_CONFIGURED = "not_configured", "Payment gateway not configured"
        PENDING = "pending", "Payment pending"
        PAID = "paid", "Paid"
        FAILED = "failed", "Failed"

    reference = models.CharField(max_length=11, unique=True, default=booking_reference, editable=False)
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="orders")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.CHECKOUT_STARTED)
    payment_status = models.CharField(
        max_length=20, choices=PaymentStatus.choices, default=PaymentStatus.NOT_CONFIGURED
    )
    total_price = models.PositiveIntegerField(default=0)
    contact_phone = models.CharField(max_length=24, blank=True)
    delivery_address = models.CharField(max_length=240, blank=True)
    mpesa_merchant_request_id = models.CharField(max_length=64, blank=True)
    mpesa_checkout_request_id = models.CharField(max_length=64, blank=True)
    mpesa_receipt = models.CharField(max_length=32, blank=True)
    mpesa_result_desc = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.reference


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, null=True, blank=True, on_delete=models.SET_NULL)
    product_name = models.CharField(max_length=140)
    unit_price = models.PositiveIntegerField()
    quantity = models.PositiveSmallIntegerField(default=1)

    def __str__(self):
        return f"{self.product_name} × {self.quantity}"


class FavoriteProfessional(models.Model):
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="favorite_professionals")
    business = models.ForeignKey(BusinessProfile, on_delete=models.CASCADE, related_name="favorited_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["customer", "business"], name="unique_customer_favorite_business"),
        ]


class FavoriteService(models.Model):
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="favorite_services")
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name="favorited_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["customer", "service"], name="unique_customer_favorite_service"),
        ]


class ContactInquiry(models.Model):
    name = models.CharField(max_length=120)
    email = models.EmailField()
    subject = models.CharField(max_length=160)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_resolved = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.subject} · {self.name}"


class ContentReport(models.Model):
    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    business = models.ForeignKey(BusinessProfile, null=True, blank=True, on_delete=models.CASCADE)
    service = models.ForeignKey(Service, null=True, blank=True, on_delete=models.CASCADE)
    reason = models.CharField(max_length=160)
    details = models.TextField(blank=True)
    is_resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
