from django.urls import path
from . import views

app_name = "tours"

urlpatterns = [
    path("", views.home_view, name="home"),
    path("about/", views.about_view, name="about"),
    path("reviews/", views.reviews_view, name="reviews"),
    path("reservation/", views.reservation_view, name="reservation"),
    path("auth/", views.auth_view, name="auth"),
    path("logout/", views.logout_view, name="logout"),
    path("my-bookings/", views.my_bookings_view, name="my_bookings"),
    path("booking/<str:booking_reference>/", views.booking_confirmation_view, name="booking_confirmation"),
    path("booking/<str:booking_reference>/pdf/", views.download_booking_pdf_view, name="download_booking_pdf"),
    path("api/map-tile/<int:z>/<int:x>/<int:y>.png", views.api_map_tile_proxy_view, name="api_map_tile"),
    path("api/weather/", views.api_weather_view, name="api_weather"),
    path("api/exchange-rates/", views.api_exchange_rates_view, name="api_exchange_rates"),
]
