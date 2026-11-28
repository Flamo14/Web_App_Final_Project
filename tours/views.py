from decimal import Decimal
import requests
from django.core.cache import cache
from django.db import transaction
from django.db.models import Avg
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_GET
from .models import TourDay, TourDateSlot, Booking, Review
from .forms import ReviewForm, BookingForm, TravelerRegistrationForm
from .pdf_generator import generate_booking_voucher_pdf
from .services import (
    fetch_norway_weather,
    fetch_exchange_rates,
    convert_price_from_eur,
    CURRENCY_SYMBOLS,
)


def home_view(request):
    """
    Renders the Home page ('7 Days in Norway: The Land of Midnight Sun & Emerald Fjords').
    Fetches all 7 TourDay objects from PostgreSQL, merges live/cached weather data for each
    location, and provides available departure slots.
    """
    tour_days = list(TourDay.objects.all().order_by("day_number"))
    weather_payload = fetch_norway_weather()
    weather_by_day = weather_payload.get("days", {})

    for day in tour_days:
        day.weather = weather_by_day.get(day.day_number) or weather_by_day.get(str(day.day_number))

    date_slots = TourDateSlot.objects.all().order_by("start_date")

    context = {
        "page_title": "7 Days in Norway — The Land of Midnight Sun & Emerald Fjords",
        "active_nav": "home",
        "tour_days": tour_days,
        "weather_source": weather_payload.get("source", "live_api"),
        "date_slots": date_slots,
    }
    return render(request, "tours/home.html", context)


def about_view(request):
    """
    Renders the 'About Us' page featuring the agency's Nordic philosophy,
    double-exposure visual storytelling, and the 'Why Choose This Journey?' pillars from tour.md.
    """
    pillars = [
        {
            "title": "Handpicked Seasonality",
            "subtitle": "May – August Odyssey",
            "description": (
                "Designed specifically for late spring and summer, when mountain passes like "
                "Trollstigen are open, waterfalls are at peak flow, and days stretch into endless golden twilight."
            ),
        },
        {
            "title": "Effortless Luxury & Logistics",
            "subtitle": "Seamless Fjord-to-Arctic Flow",
            "description": (
                "Seamless connections between scenic trains, electric fjord cruises, boutique coastal "
                "hotels, and Arctic flights—so you focus purely on the magic."
            ),
        },
        {
            "title": "Iconic + Hidden Gems",
            "subtitle": "Curated Nordic Authenticity",
            "description": (
                "Balances world-famous wonders with intimate viewpoints and authentic Nordic culinary moments."
            ),
        },
    ]
    context = {
        "page_title": "About Us — Nordic Fjord Odyssey",
        "active_nav": "about",
        "pillars": pillars,
    }
    return render(request, "tours/about.html", context)


def reviews_view(request):
    """
    Renders the 'Reviews' page displaying verified traveler reviews from PostgreSQL,
    average rating statistics, star filtering (?rating=5), and handles POST requests
    to create a new review.
    """
    if request.method == "POST":
        form = ReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            if request.user.is_authenticated:
                review.user = request.user
            review.save()
            messages.success(request, "Thank you! Your Norway travel review has been published.")
            return redirect("tours:reviews")
        messages.error(request, "Please check the highlighted fields in your review submission.")
    else:
        initial_data = {}
        if request.user.is_authenticated:
            full_name = f"{request.user.first_name} {request.user.last_name}".strip() or request.user.username
            initial_data["author_name"] = full_name
        form = ReviewForm(initial=initial_data)

    rating_filter = request.GET.get("rating")
    reviews_qs = Review.objects.all().order_by("-created_at")
    if rating_filter and rating_filter.isdigit() and int(rating_filter) in range(1, 6):
        reviews_qs = reviews_qs.filter(rating=int(rating_filter))

    all_reviews = Review.objects.all()
    avg_rating = all_reviews.aggregate(avg=Avg("rating"))["avg"] or 5.0

    context = {
        "page_title": "Traveler Reviews — 7 Days in Norway",
        "active_nav": "reviews",
        "reviews": reviews_qs,
        "total_reviews_count": all_reviews.count(),
        "average_rating": round(float(avg_rating), 1),
        "selected_rating": rating_filter,
        "form": form,
    }
    return render(request, "tours/reviews.html", context)


def _create_booking_record(
    user: User,
    date_slot: TourDateSlot,
    guests_count: int,
    currency: str,
    full_name: str = "",
    email: str = "",
    phone: str = "",
    special_requests: str = "",
) -> Booking:
    """
    Atomically creates a Booking in PostgreSQL, converts the EUR price into the selected
    currency (EUR, NOK, USD), and increments booked_guests on the TourDateSlot.
    """
    currency = (currency or "EUR").upper()
    if currency not in ("EUR", "NOK", "USD"):
        currency = "EUR"

    resolved_name = full_name.strip() or f"{user.first_name} {user.last_name}".strip() or user.username
    resolved_email = email.strip() or user.email or f"{user.username}@example.com"

    total_eur = date_slot.price_eur * Decimal(guests_count)
    rates = fetch_exchange_rates().get("rates", {})
    total_converted = convert_price_from_eur(total_eur, currency, rates)

    with transaction.atomic():
        locked_slot = TourDateSlot.objects.select_for_update().get(pk=date_slot.pk)
        booking = Booking.objects.create(
            user=user,
            date_slot=locked_slot,
            full_name=resolved_name,
            email=resolved_email,
            phone=phone.strip(),
            guests_count=guests_count,
            currency=currency,
            total_price_eur=total_eur,
            total_price_converted=total_converted,
            special_requests=special_requests.strip(),
            status="CONFIRMED",
        )
        locked_slot.booked_guests = min(locked_slot.max_guests, locked_slot.booked_guests + guests_count)
        locked_slot.save(update_fields=["booked_guests"])

    return booking


def _complete_pending_booking_from_session(request, user: User) -> Booking | None:
    """
    Checks if the user selected tour dates & currency prior to logging in / registering
    (stored in request.session['pending_booking']). If present and seats are available,
    creates the Booking in PostgreSQL and clears the pending session key.
    """
    pending = request.session.get("pending_booking")
    if not pending:
        return None

    slot = TourDateSlot.objects.filter(pk=pending.get("date_slot_id")).first()
    guests_count = int(pending.get("guests_count", 1))
    if not slot or guests_count > slot.available_seats:
        return None

    booking = _create_booking_record(
        user=user,
        date_slot=slot,
        guests_count=guests_count,
        currency=pending.get("currency", request.session.get("preferred_currency", "EUR")),
        full_name=pending.get("full_name", ""),
        email=pending.get("email", ""),
        phone=pending.get("phone", ""),
        special_requests=pending.get("special_requests", ""),
    )
    request.session.pop("pending_booking", None)
    request.session["last_booking_reference"] = booking.booking_reference
    return booking


def reservation_view(request):
    """
    Handles the 'Reservation' page (/reservation/).
    - GET: Displays all departure date slots, currency selector (EUR/NOK/USD), and pre-fills
      values from request.session['pending_booking'] or authenticated user profile.
    - POST: Validates BookingForm.
        * If user is logged in -> immediately creates the Booking in PostgreSQL and redirects
          to the Booking Confirmation page (with PDF download).
        * If user is NOT logged in -> saves all chosen parameters into request.session['pending_booking']
          and redirects to /auth/?next=complete_booking so the user can register or sign in without losing data.
    """
    date_slots = TourDateSlot.objects.all().order_by("start_date")
    rates_payload = fetch_exchange_rates()
    preferred_currency = request.session.get("preferred_currency", "EUR")
    pending = request.session.get("pending_booking", {})

    if request.method == "POST":
        form = BookingForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            slot = cd["date_slot"]
            guests_count = cd["guests_count"]
            currency = cd["currency"]
            request.session["preferred_currency"] = currency

            if request.user.is_authenticated:
                booking = _create_booking_record(
                    user=request.user,
                    date_slot=slot,
                    guests_count=guests_count,
                    currency=currency,
                    full_name=cd.get("full_name", ""),
                    email=cd.get("email", ""),
                    phone=cd.get("phone", ""),
                    special_requests=cd.get("special_requests", ""),
                )
                request.session.pop("pending_booking", None)
                request.session["last_booking_reference"] = booking.booking_reference
                messages.success(
                    request,
                    f"Reservation {booking.booking_reference} confirmed! You can now download your official PDF voucher.",
                )
                return redirect("tours:booking_confirmation", booking_reference=booking.booking_reference)
            else:
                # Save user's tour selection in session before redirecting to Registration / Login
                request.session["pending_booking"] = {
                    "date_slot_id": slot.pk,
                    "date_range_display": slot.date_range_display,
                    "guests_count": guests_count,
                    "currency": currency,
                    "full_name": cd.get("full_name", ""),
                    "email": cd.get("email", ""),
                    "phone": cd.get("phone", ""),
                    "special_requests": cd.get("special_requests", ""),
                }
                messages.info(
                    request,
                    f"Your selection ({slot.date_range_display} for {guests_count} guest(s)) has been saved! "
                    "Please register or sign in below to finalize your booking.",
                )
                return redirect("tours:auth")
        else:
            messages.error(request, "Please correct the highlighted errors in your reservation form.")
    else:
        requested_slot = request.GET.get("slot")
        default_slot = (
            requested_slot
            if (requested_slot and requested_slot.isdigit())
            else (pending.get("date_slot_id") or (date_slots.first().pk if date_slots.exists() else None))
        )
        initial = {
            "date_slot": default_slot,
            "guests_count": pending.get("guests_count", 2),
            "currency": pending.get("currency", preferred_currency),
            "full_name": pending.get("full_name", ""),
            "email": pending.get("email", ""),
            "phone": pending.get("phone", ""),
            "special_requests": pending.get("special_requests", ""),
        }
        if request.user.is_authenticated:
            if not initial["full_name"]:
                initial["full_name"] = f"{request.user.first_name} {request.user.last_name}".strip() or request.user.username
            if not initial["email"]:
                initial["email"] = request.user.email
        form = BookingForm(initial=initial)

    context = {
        "page_title": "Reserve Your Journey — 7 Days in Norway",
        "active_nav": "reservation",
        "date_slots": date_slots,
        "form": form,
        "exchange_rates": rates_payload["rates"],
        "currency_symbols": CURRENCY_SYMBOLS,
        "preferred_currency": preferred_currency,
        "pending_booking": pending,
    }
    return render(request, "tours/reservation.html", context)


def auth_view(request):
    """
    Handles Traveler Registration and Sign-In (/auth/).
    If request.session['pending_booking'] exists, displays a summary of the saved tour
    and automatically completes the Booking in PostgreSQL immediately after login or registration!
    """
    pending = request.session.get("pending_booking")
    reg_form = TravelerRegistrationForm(
        initial={
            "full_name": pending.get("full_name", "") if pending else "",
            "email": pending.get("email", "") if pending else "",
            "phone": pending.get("phone", "") if pending else "",
        }
    )
    login_error = None

    if request.method == "POST":
        action = request.POST.get("action", "register")

        if action == "login":
            username = request.POST.get("username", "").strip()
            password = request.POST.get("password", "")
            user = authenticate(request, username=username, password=password)
            if user is not None:
                login(request, user)
                completed_booking = _complete_pending_booking_from_session(request, user)
                if completed_booking:
                    messages.success(
                        request,
                        f"Welcome back, {user.first_name or user.username}! Your saved reservation "
                        f"({completed_booking.booking_reference}) is now confirmed.",
                    )
                    return redirect("tours:booking_confirmation", booking_reference=completed_booking.booking_reference)
                messages.success(request, f"Welcome back, {user.first_name or user.username}!")
                return redirect("tours:reservation")
            else:
                login_error = "Invalid username or password. Please try again."

        elif action == "register":
            reg_form = TravelerRegistrationForm(request.POST)
            if reg_form.is_valid():
                cd = reg_form.cleaned_data
                name_parts = cd["full_name"].split(" ", 1)
                first_name = name_parts[0]
                last_name = name_parts[1] if len(name_parts) > 1 else ""

                user = User.objects.create_user(
                    username=cd["username"],
                    email=cd["email"],
                    password=cd["password"],
                    first_name=first_name,
                    last_name=last_name,
                )
                login(request, user)

                # Update pending_booking contact fields with newly registered info if needed
                if "pending_booking" in request.session:
                    request.session["pending_booking"]["full_name"] = cd["full_name"]
                    request.session["pending_booking"]["email"] = cd["email"]
                    if cd.get("phone"):
                        request.session["pending_booking"]["phone"] = cd["phone"]

                completed_booking = _complete_pending_booking_from_session(request, user)
                if completed_booking:
                    messages.success(
                        request,
                        f"Account created & reservation {completed_booking.booking_reference} confirmed! "
                        "Download your PDF travel itinerary below.",
                    )
                    return redirect("tours:booking_confirmation", booking_reference=completed_booking.booking_reference)

                messages.success(request, f"Welcome to Nordic Fjord Odyssey, {first_name}!")
                return redirect("tours:reservation")

    context = {
        "page_title": "Sign In or Register — 7 Days in Norway",
        "active_nav": "reservation",
        "reg_form": reg_form,
        "login_error": login_error,
        "pending_booking": pending,
    }
    return render(request, "tours/auth.html", context)


def logout_view(request):
    """Logs the user out and clears their authenticated session."""
    logout(request)
    messages.info(request, "You have signed out of your account.")
    return redirect("tours:home")


@login_required(login_url="/auth/")
def booking_confirmation_view(request, booking_reference: str):
    """
    Displays the confirmed booking summary and PDF download button for the authenticated traveler.
    """
    booking = get_object_or_404(Booking, booking_reference=booking_reference, user=request.user)
    tour_days = TourDay.objects.all().order_by("day_number")
    user_bookings = Booking.objects.filter(user=request.user).order_by("-created_at")

    context = {
        "page_title": f"Booking Confirmed ({booking.booking_reference}) — 7 Days in Norway",
        "active_nav": "reservation",
        "booking": booking,
        "currency_symbol": CURRENCY_SYMBOLS.get(booking.currency, "€"),
        "tour_days": tour_days,
        "user_bookings": user_bookings,
    }
    return render(request, "tours/booking_confirmation.html", context)


@login_required(login_url="/auth/")
def download_booking_pdf_view(request, booking_reference: str):
    """
    Generates and streams the official PDF Travel Voucher & 7-Day Itinerary for the
    authenticated traveler's booking. Enforces object-level authorization (user=request.user).
    """
    booking = get_object_or_404(
        Booking.objects.select_related("date_slot"),
        booking_reference=booking_reference,
        user=request.user,
    )
    tour_days = list(TourDay.objects.all().order_by("day_number"))
    pdf_bytes = generate_booking_voucher_pdf(booking, tour_days)

    filename = f"Norway_Tour_Voucher_{booking.booking_reference}.pdf"
    response = HttpResponse(pdf_bytes, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


@login_required(login_url="/auth/")
def my_bookings_view(request):
    """
    Displays all tour reservations made by the currently logged-in traveler,
    allowing them to inspect trip details or download the PDF voucher at any time.
    """
    bookings = Booking.objects.filter(user=request.user).select_related("date_slot").order_by("-created_at")
    context = {
        "page_title": "My Bookings — 7 Days in Norway",
        "active_nav": "my_bookings",
        "bookings": bookings,
        "currency_symbols": CURRENCY_SYMBOLS,
    }
    return render(request, "tours/my_bookings.html", context)


@require_GET
def robots_txt_view(request):
    """
    Serves /robots.txt for search engine crawlers (SEO Optimization requirement),
    pointing crawlers to /sitemap.xml and protecting private booking routes.
    """
    sitemap_url = request.build_absolute_uri("/sitemap.xml")
    lines = [
        "User-agent: *",
        "Allow: /",
        "Disallow: /admin/",
        "Disallow: /my-bookings/",
        "Disallow: /booking/",
        f"Sitemap: {sitemap_url}",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain")


@require_GET
def api_map_tile_proxy_view(request, z: int, x: int, y: int):
    """
    Proxies OpenStreetMap map tiles with a compliant custom User-Agent header
    and server-side caching so the browser never encounters 403 Access Blocked
    or API key errors due to strict localhost referrer policies.
    """
    cache_key = f"osm_tile_{z}_{x}_{y}"
    cached_tile = cache.get(cache_key)
    if cached_tile:
        resp = HttpResponse(cached_tile, content_type="image/png")
        resp["Cache-Control"] = "public, max-age=86400"
        return resp

    tile_url = f"https://tile.openstreetmap.org/{z}/{x}/{y}.png"
    headers = {
        "User-Agent": "TrouvailleNorwayTSIUniversityProject/1.0 (Academic Coursework UFCE4W-30-2)",
        "Accept": "image/png,image/*;q=0.8",
    }
    try:
        upstream = requests.get(tile_url, headers=headers, timeout=5.0)
        upstream.raise_for_status()
        tile_bytes = upstream.content
        cache.set(cache_key, tile_bytes, timeout=86400)
        resp = HttpResponse(tile_bytes, content_type="image/png")
        resp["Cache-Control"] = "public, max-age=86400"
        return resp
    except requests.RequestException:
        # Fallback soft Nordic blue SVG tile if offline
        svg_fallback = (
            '<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256">'
            '<rect width="256" height="256" fill="#dbeafe"/>'
            '<path d="M0,128 Q128,110 256,128" fill="none" stroke="#bfdbfe" stroke-width="1"/>'
            "</svg>"
        )
        return HttpResponse(svg_fallback, content_type="image/svg+xml")


@require_GET
def api_weather_view(request):
    """
    JSON endpoint returning live (or cached/fallback) weather for all 7 Norwegian stops.
    Used by jQuery on the frontend to dynamically display/refresh weather badges.
    """
    weather_data = fetch_norway_weather()
    return JsonResponse(weather_data)


@require_GET
def api_exchange_rates_view(request):
    """
    JSON endpoint returning live exchange rates (EUR, NOK, USD) and dynamically calculating
    the total tour price for a given number of guests and selected currency.
    Also stores the user's preferred currency in request.session.
    """
    currency = request.GET.get("currency", request.session.get("preferred_currency", "EUR")).upper()
    if currency not in ("EUR", "NOK", "USD"):
        currency = "EUR"

    # Persist selected currency in user session
    request.session["preferred_currency"] = currency

    try:
        guests = max(1, min(12, int(request.GET.get("guests", 1))))
    except (ValueError, TypeError):
        guests = 1

    slot_id = request.GET.get("slot_id")
    base_price_eur = Decimal("2450.00")
    if slot_id:
        slot = TourDateSlot.objects.filter(pk=slot_id).first()
        if slot:
            base_price_eur = slot.price_eur

    rates_payload = fetch_exchange_rates()
    rates = rates_payload["rates"]

    total_eur = base_price_eur * Decimal(guests)
    per_guest_converted = convert_price_from_eur(base_price_eur, currency, rates)
    total_converted = convert_price_from_eur(total_eur, currency, rates)

    return JsonResponse({
        "source": rates_payload["source"],
        "currency": currency,
        "symbol": CURRENCY_SYMBOLS.get(currency, "€"),
        "guests": guests,
        "rates": rates,
        "per_guest_eur": str(base_price_eur),
        "total_eur": str(total_eur),
        "per_guest_converted": str(per_guest_converted),
        "total_converted": str(total_converted),
    })
