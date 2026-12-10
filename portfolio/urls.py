from django.urls import path

from . import views


urlpatterns = [
    path("config/", views.site_config, name="site-config"),
    path("services/", views.services, name="services"),
    path("availability/", views.availability, name="availability"),
    path("bookings/", views.create_booking, name="create-booking"),
    path("customer-bookings/lookup/", views.lookup_booking, name="lookup-booking"),
    path("customer-bookings/update/", views.update_booking, name="update-booking"),
    path("gallery/", views.gallery, name="gallery"),
    path("reviews/", views.reviews, name="reviews"),
]
