from django.urls import include, path
from django.conf import settings
from django.conf.urls.static import static
from django.http import HttpResponse

from portfolio.admin import admin_site
from portfolio import views
from portfolio import platform_views


def healthz(request):
    return HttpResponse("ok")


urlpatterns = [
    path("healthz/", healthz, name="healthz"),
    path("admin/", admin_site.urls),
    path("api/", include("portfolio.urls")),
    path("api/assistant/", platform_views.assistant_reply, name="assistant-reply"),
    path("accounts/register/", platform_views.register, name="register"),
    path("accounts/login/", platform_views.sign_in, name="login"),
    path("accounts/logout/", platform_views.sign_out, name="logout"),
    path("dashboard/", platform_views.dashboard, name="dashboard"),
    path("dashboard/customer/", platform_views.customer_dashboard, name="customer-dashboard"),
    path("dashboard/professional/", platform_views.professional_dashboard, name="professional-dashboard"),
    path("dashboard/professional/services/new/", platform_views.professional_service, name="professional-service-create"),
    path("dashboard/professional/services/<int:pk>/edit/", platform_views.professional_service, name="professional-service-edit"),
    path("dashboard/professional/services/<int:pk>/delete/", platform_views.professional_service_delete, name="professional-service-delete"),
    path("dashboard/professional/hours/", platform_views.professional_hours, name="professional-hours"),
    path("dashboard/professional/blocked/new/", platform_views.professional_blocked_period, name="professional-blocked-create"),
    path("dashboard/professional/blocked/<int:pk>/delete/", platform_views.professional_blocked_period_delete, name="professional-blocked-delete"),
    path("dashboard/professional/products/new/", platform_views.professional_product, name="professional-product-create"),
    path("dashboard/professional/products/<int:pk>/edit/", platform_views.professional_product, name="professional-product-edit"),
    path("dashboard/professional/products/<int:pk>/delete/", platform_views.professional_product_delete, name="professional-product-delete"),
    path("dashboard/professional/appointments/<int:pk>/<str:action>/", platform_views.professional_appointment_action, name="professional-appointment-action"),
    path("dashboard/customer/reviews/", platform_views.submit_review, name="submit-review"),
    path("dashboard/customer/appointments/<int:pk>/<str:action>/", platform_views.customer_appointment_action, name="customer-appointment-action"),
    path("favorites/<str:kind>/<int:pk>/toggle/", platform_views.toggle_favorite, name="toggle-favorite"),
    path("services/", platform_views.services_directory, name="services-directory"),
    path("services/<int:pk>/", platform_views.service_detail, name="service-detail"),
    path("professionals/", platform_views.professionals_directory, name="professionals"),
    path("professionals/<slug:slug>/", platform_views.professional_detail, name="professional-detail"),
    path("shop/", platform_views.shop, name="shop"),
    path("cart/", platform_views.cart, name="cart"),
    path("cart/add/<int:product_id>/", platform_views.add_to_cart, name="add-to-cart"),
    path("cart/remove/<int:product_id>/", platform_views.remove_from_cart, name="remove-from-cart"),
    path("checkout/", platform_views.checkout, name="checkout"),
    path("payments/mpesa/callback/", platform_views.mpesa_callback, name="mpesa-callback"),
    path("payments/mpesa/orders/<int:pk>/status/", platform_views.mpesa_order_status, name="mpesa-order-status"),
    path("book/service/<int:service_id>/", views.platform_booking_page, name="platform-booking"),
    path("book/", views.booking_page, name="booking-page"),
    path("manage-booking/", views.customer_booking_page, name="customer-booking-page"),
    path("about/", platform_views.about, name="about"),
    path("contact/", platform_views.contact, name="contact"),
    path("", platform_views.home, name="home"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
