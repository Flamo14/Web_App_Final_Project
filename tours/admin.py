from django.contrib import admin
from .models import TourDay, TourDateSlot, Booking, Review


@admin.register(TourDay)
class TourDayAdmin(admin.ModelAdmin):
    list_display = ('day_number', 'title', 'location', 'latitude', 'longitude', 'image_filename')
    ordering = ('day_number',)


@admin.register(TourDateSlot)
class TourDateSlotAdmin(admin.ModelAdmin):
    list_display = ('start_date', 'end_date', 'season_label', 'price_eur', 'max_guests', 'booked_guests', 'available_seats')
    list_filter = ('season_label',)


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        'booking_reference',
        'full_name',
        'user',
        'date_slot',
        'guests_count',
        'currency',
        'total_price_converted',
        'status',
        'created_at',
    )
    list_filter = ('status', 'currency', 'date_slot')
    search_fields = ('booking_reference', 'full_name', 'email')
    readonly_fields = ('booking_reference', 'created_at')


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('author_name', 'country', 'rating', 'title', 'travel_month', 'created_at')
    list_filter = ('rating', 'travel_month')
    search_fields = ('author_name', 'title', 'comment')
