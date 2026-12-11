from datetime import timedelta

from django.contrib import admin
from django.db import transaction
from django.utils import timezone

from .models import (
    AccountProfile,
    Appointment,
    BlockedPeriod,
    BookingMutex,
    BusinessProfile,
    ContactInquiry,
    ContentReport,
    FAQ,
    FavoriteProfessional,
    FavoriteService,
    GalleryImage,
    Order,
    OrderItem,
    Product,
    Review,
    Service,
    ServiceCategory,
    ServiceImage,
    WorkingHours,
)


class MercyAdminSite(admin.AdminSite):
    site_header = "Glomora marketplace dashboard"
    site_title = "Glomora Admin"
    index_title = "Marketplace, appointments and community"

    def index(self, request, extra_context=None):
        context = dict(extra_context or {})
        today = timezone.localdate()
        context["today_appointments"] = Appointment.objects.filter(starts_at__date=today).exclude(
            status=Appointment.Status.CANCELLED
        ).select_related("service", "business")
        context["upcoming_appointments"] = Appointment.objects.filter(
            starts_at__date__gt=today,
            status__in=[Appointment.Status.PENDING, Appointment.Status.CONFIRMED],
        ).select_related("service", "business")[:10]
        context["today_date"] = today
        return super().index(request, extra_context=context)


admin_site = MercyAdminSite(name="admin")


class ServiceImageInline(admin.TabularInline):
    model = ServiceImage
    extra = 1


@admin.register(Service, site=admin_site)
class ServiceAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "business",
        "category",
        "price",
        "duration_minutes",
        "is_available",
        "is_price_configured",
        "is_duration_configured",
    )
    list_editable = ("price", "duration_minutes", "is_available", "is_price_configured", "is_duration_configured")
    list_filter = ("category", "business", "is_available", "is_price_configured", "is_duration_configured")
    search_fields = ("name", "description", "business__name")
    inlines = [ServiceImageInline]


@admin.action(description="Confirm selected appointments")
def confirm_appointments(modeladmin, request, queryset):
    queryset.exclude(status__in=[Appointment.Status.CANCELLED, Appointment.Status.COMPLETED]).update(
        status=Appointment.Status.CONFIRMED,
        updated_at=timezone.now(),
    )


@admin.action(description="Cancel selected appointments")
def cancel_appointments(modeladmin, request, queryset):
    queryset.exclude(status=Appointment.Status.COMPLETED).update(
        status=Appointment.Status.CANCELLED,
        updated_at=timezone.now(),
    )


@admin.action(description="Mark selected appointments completed")
def complete_appointments(modeladmin, request, queryset):
    queryset.exclude(status=Appointment.Status.CANCELLED).update(
        status=Appointment.Status.COMPLETED,
        updated_at=timezone.now(),
    )


@admin.register(Appointment, site=admin_site)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ("reference", "customer_name", "business", "service", "starts_at", "status", "price_at_booking")
    list_filter = ("status", "business", "service", "starts_at")
    search_fields = ("reference", "customer_name", "phone_number", "email", "business__name")
    date_hierarchy = "starts_at"
    readonly_fields = ("reference", "created_at", "updated_at")
    fieldsets = (
        ("Customer", {"fields": ("customer_name", "phone_number", "email")}),
        ("Appointment", {"fields": ("business", "customer", "service", "starts_at", "ends_at", "price_at_booking", "status", "notes")}),
        ("Record", {"fields": ("reference", "created_at", "updated_at")}),
    )
    actions = [confirm_appointments, cancel_appointments, complete_appointments]

    def get_fieldsets(self, request, obj=None):
        if obj:
            return self.fieldsets
        return (
            ("Customer", {"fields": ("customer_name", "phone_number", "email")}),
            ("Appointment", {"fields": ("business", "customer", "service", "starts_at", "status", "notes")}),
        )

    def get_readonly_fields(self, request, obj=None):
        if obj:
            return self.readonly_fields + ("ends_at", "price_at_booking")
        return self.readonly_fields

    def save_model(self, request, obj, form, change):
        with transaction.atomic():
            mutex, _ = BookingMutex.objects.get_or_create(name="appointment-booking")
            BookingMutex.objects.select_for_update().get(pk=mutex.pk)
            if not change or "starts_at" in form.changed_data or "service" in form.changed_data:
                obj.ends_at = obj.starts_at + timedelta(minutes=obj.service.duration_minutes)
            if obj.service_id:
                obj.business = obj.service.business
            if not change:
                obj.price_at_booking = obj.service.price
            obj.full_clean()
            super().save_model(request, obj, form, change)


@admin.register(WorkingHours, site=admin_site)
class WorkingHoursAdmin(admin.ModelAdmin):
    list_display = ("business", "weekday", "is_open", "opens_at", "closes_at", "break_starts_at", "break_ends_at")
    list_editable = ("is_open", "opens_at", "closes_at", "break_starts_at", "break_ends_at")
    list_filter = ("business", "is_open")
    ordering = ("weekday",)


@admin.register(BlockedPeriod, site=admin_site)
class BlockedPeriodAdmin(admin.ModelAdmin):
    list_display = ("business", "date", "is_all_day", "starts_at", "ends_at", "reason")
    list_filter = ("business", "is_all_day", "date")
    date_hierarchy = "date"


@admin.register(GalleryImage, site=admin_site)
class GalleryImageAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "service", "is_inspiration", "is_published", "sort_order")
    list_filter = ("category", "is_inspiration", "is_published")
    search_fields = ("title",)


@admin.register(Review, site=admin_site)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("customer_name", "service", "rating", "is_published", "created_at")
    list_filter = ("is_published", "rating")
    search_fields = ("customer_name", "quote")
    actions = ["publish_reviews"]

    @admin.action(description="Publish selected reviews")
    def publish_reviews(self, request, queryset):
        queryset.update(is_published=True)


@admin.register(FAQ, site=admin_site)
class FAQAdmin(admin.ModelAdmin):
    list_display = ("question", "is_published", "sort_order")
    list_editable = ("is_published", "sort_order")
    search_fields = ("question", "answer")


@admin.register(BusinessProfile, site=admin_site)
class BusinessProfileAdmin(admin.ModelAdmin):
    list_display = ("name", "business_type", "owner", "status", "is_featured", "created_at")
    list_filter = ("status", "business_type", "is_featured")
    search_fields = ("name", "owner__username", "owner__email", "phone")
    list_editable = ("status", "is_featured")


@admin.register(ServiceCategory, site=admin_site)
class ServiceCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "sort_order", "is_active")
    list_editable = ("sort_order", "is_active")
    search_fields = ("name", "description")


@admin.register(Product, site=admin_site)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "business", "category", "price", "stock_quantity", "is_active")
    list_filter = ("business", "category", "is_active")
    search_fields = ("name", "business__name")


@admin.register(Order, site=admin_site)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("reference", "customer", "status", "payment_status", "total_price", "created_at")
    list_filter = ("status", "payment_status", "created_at")
    search_fields = ("reference", "customer__username", "customer__email", "mpesa_receipt")
    readonly_fields = (
        "reference", "status", "payment_status", "created_at",
        "mpesa_merchant_request_id", "mpesa_checkout_request_id", "mpesa_receipt", "mpesa_result_desc",
    )


@admin.register(OrderItem, site=admin_site)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ("order", "product_name", "unit_price", "quantity")
    search_fields = ("order__reference", "product_name")


@admin.register(AccountProfile, site=admin_site)
class AccountProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "phone", "created_at")
    list_filter = ("role",)
    search_fields = ("user__username", "user__email", "phone")


@admin.register(ContactInquiry, site=admin_site)
class ContactInquiryAdmin(admin.ModelAdmin):
    list_display = ("subject", "name", "email", "is_resolved", "created_at")
    list_filter = ("is_resolved", "created_at")
    search_fields = ("subject", "name", "email")
    list_editable = ("is_resolved",)


@admin.register(ContentReport, site=admin_site)
class ContentReportAdmin(admin.ModelAdmin):
    list_display = ("reason", "business", "service", "reporter", "is_resolved", "created_at")
    list_filter = ("is_resolved", "created_at")
    search_fields = ("reason", "details")
    list_editable = ("is_resolved",)


admin_site.register(FavoriteProfessional)
admin_site.register(FavoriteService)


@admin.register(BookingMutex, site=admin_site)
class BookingMutexAdmin(admin.ModelAdmin):
    list_display = ("name",)
    actions = None

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
