import uuid
from decimal import Decimal
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator


class TourDay(models.Model):
    """
    Represents a single day in the 7-day Norway itinerary from tour.md.
    Stores both the initial summary ('The Atmosphere') and the dynamic
    expandable details ('Your Experience': Morning / Afternoon / Evening),
    plus geographic coordinates for the external Weather API & Map.
    """
    day_number = models.PositiveSmallIntegerField(unique=True, help_text="Day number in the itinerary (1-7)")
    title = models.CharField(max_length=200)
    location = models.CharField(max_length=120)
    latitude = models.FloatField(help_text="Latitude for Weather API and interactive map")
    longitude = models.FloatField(help_text="Longitude for Weather API and interactive map")
    atmosphere_text = models.TextField(help_text="Short initial description ('The Atmosphere')")

    morning_label = models.CharField(max_length=60, default="Morning")
    morning_text = models.TextField(help_text="First part of 'Your Experience'")

    afternoon_label = models.CharField(max_length=60, blank=True, default="Afternoon")
    afternoon_text = models.TextField(blank=True, help_text="Second part of 'Your Experience'")

    evening_label = models.CharField(max_length=60, blank=True, default="Evening")
    evening_text = models.TextField(blank=True, help_text="Third part of 'Your Experience'")

    image_filename = models.CharField(
        max_length=150,
        help_text="Relative static path under static/ (e.g. 'images/day1_oslo.jpeg')"
    )

    class Meta:
        ordering = ['day_number']
        verbose_name = "Tour Day"
        verbose_name_plural = "Tour Days"

    def __str__(self):
        return f"Day {self.day_number}: {self.title}"


class TourDateSlot(models.Model):
    """
    Represents an available departure date window (May - August) for the 7-day tour.
    """
    start_date = models.DateField()
    end_date = models.DateField()
    season_label = models.CharField(max_length=100, default="Midnight Sun Season")
    price_eur = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=Decimal('2450.00'),
        validators=[MinValueValidator(Decimal('0.01'))]
    )
    max_guests = models.PositiveSmallIntegerField(default=16)
    booked_guests = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['start_date']
        verbose_name = "Tour Date Slot"
        verbose_name_plural = "Tour Date Slots"

    @property
    def available_seats(self) -> int:
        return max(0, self.max_guests - self.booked_guests)

    @property
    def date_range_display(self) -> str:
        return f"{self.start_date.strftime('%d.%m.%Y')} – {self.end_date.strftime('%d.%m.%Y')}"

    @property
    def short_date_display(self) -> str:
        return f"{self.start_date.strftime('%d.%m')} – {self.end_date.strftime('%d.%m.%Y')}"

    def __str__(self):
        return f"{self.date_range_display} (€{self.price_eur})"


class Booking(models.Model):
    """
    Stores a customer's confirmed tour reservation in PostgreSQL.
    Linked to Django's authenticated User and a specific TourDateSlot.
    """
    CURRENCY_CHOICES = [
        ('EUR', 'EUR (€)'),
        ('NOK', 'NOK (kr)'),
        ('USD', 'USD ($)'),
    ]
    STATUS_CHOICES = [
        ('CONFIRMED', 'Confirmed'),
        ('CANCELLED', 'Cancelled'),
    ]

    booking_reference = models.CharField(max_length=20, unique=True, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings')
    date_slot = models.ForeignKey(TourDateSlot, on_delete=models.PROTECT, related_name='bookings')
    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=40, blank=True)
    guests_count = models.PositiveSmallIntegerField(
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(12)]
    )
    currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default='EUR')
    total_price_eur = models.DecimalField(max_digits=10, decimal_places=2)
    total_price_converted = models.DecimalField(max_digits=12, decimal_places=2)
    special_requests = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='CONFIRMED')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Booking"
        verbose_name_plural = "Bookings"

    def save(self, *args, **kwargs):
        if not self.booking_reference:
            short_uid = uuid.uuid4().hex[:6].upper()
            self.booking_reference = f"NOR-26-{short_uid}"
        if not self.total_price_eur and self.date_slot_id:
            self.total_price_eur = self.date_slot.price_eur * Decimal(self.guests_count)
        if not self.total_price_converted:
            self.total_price_converted = self.total_price_eur
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.booking_reference} - {self.full_name} ({self.guests_count} guests)"


class Review(models.Model):
    """
    Stores traveler reviews and star ratings (1-5) displayed on the Reviews page.
    """
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviews'
    )
    author_name = models.CharField(max_length=100)
    country = models.CharField(max_length=80, default="United Kingdom")
    rating = models.PositiveSmallIntegerField(
        default=5,
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    title = models.CharField(max_length=150)
    comment = models.TextField()
    travel_month = models.CharField(max_length=40, default="June 2026")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Review"
        verbose_name_plural = "Reviews"

    def __str__(self):
        return f"{self.author_name} ({self.rating}/5): {self.title}"
