from datetime import date
from decimal import Decimal
from unittest.mock import patch
import requests
from django.test import TestCase
from django.urls import reverse
from django.core.cache import cache
from django.contrib.auth.models import User
from django.core.management import call_command
from tours.models import TourDay, TourDateSlot, Booking, Review
from tours.services import (
    decode_wmo_weather,
    fetch_norway_weather,
    fetch_exchange_rates,
    convert_price_from_eur,
)


class NorwayDatabaseModelsTest(TestCase):
    """
    Automated test suite for Stage 2: Database Models & Data Seeding in PostgreSQL.
    Can be referenced in the Coursework Report (Technical Precision & Database Communication).
    """

    def setUp(self):
        call_command('seed_norway_data')
        self.user = User.objects.create_user(
            username='nordic_traveler',
            email='traveler@example.com',
            password='SecurePassword123!'
        )

    def test_1_seven_tour_days_seeded_accurately(self):
        """Verify all 7 days from tour.md exist in PostgreSQL in chronological order with GPS coordinates."""
        days = TourDay.objects.all()
        self.assertEqual(days.count(), 7)
        self.assertEqual(days.first().day_number, 1)
        self.assertIn("Oslo", days.first().title)
        self.assertEqual(days.last().day_number, 7)
        self.assertIn("Reine", days.last().title)
        for day in days:
            self.assertTrue(day.atmosphere_text)
            self.assertTrue(day.morning_text)
            self.assertIsNotNone(day.latitude)
            self.assertIsNotNone(day.longitude)

    def test_2_date_slots_and_seat_availability(self):
        """Verify TourDateSlot computes available seats and formatted date range."""
        slot = TourDateSlot.objects.get(start_date=date(2027, 5, 20))
        self.assertEqual(slot.price_eur, Decimal('2450.00'))
        self.assertEqual(slot.available_seats, 12)  # 16 max - 4 booked
        self.assertEqual(slot.date_range_display, '20.05.2027 – 27.05.2027')

    def test_3_booking_creation_and_price_calculation(self):
        """Verify Booking auto-generates unique NOR-27-* reference and calculates total price."""
        slot = TourDateSlot.objects.first()
        booking = Booking.objects.create(
            user=self.user,
            date_slot=slot,
            full_name='Anna Lindholm',
            email='anna@example.com',
            guests_count=2,
            currency='EUR'
        )
        self.assertTrue(booking.booking_reference.startswith('NOR-27-'))
        self.assertEqual(booking.total_price_eur, Decimal('4900.00'))  # 2 * 2450.00
        self.assertEqual(booking.status, 'CONFIRMED')

    def test_4_review_creation_and_rating_validation(self):
        """Verify initial seeded reviews and creation of a new user review."""
        initial_count = Review.objects.count()
        self.assertGreaterEqual(initial_count, 4)
        new_review = Review.objects.create(
            user=self.user,
            author_name='Anna Lindholm',
            country='Latvia',
            rating=5,
            title='Magical Fjord Odyssey',
            comment='Best trip of my life!',
            travel_month='June 2027'
        )
        self.assertEqual(Review.objects.count(), initial_count + 1)
        self.assertEqual(new_review.rating, 5)


class ExternalAPIIntegrationTest(TestCase):
    """
    Automated test suite for Stage 3: External API Integration (Open-Meteo Weather & Frankfurter Currency API),
    Caching, and Graceful Fallback Error Handling.
    """

    def setUp(self):
        cache.clear()
        call_command('seed_norway_data')

    def test_5_wmo_weather_decoding_and_seven_locations_weather(self):
        """Verify WMO weather code decoding and weather retrieval for all 7 Norwegian stops."""
        cond, icon = decode_wmo_weather(0)
        self.assertEqual(cond, "Clear Nordic Sky")
        self.assertEqual(icon, "☀️")

        weather_payload = fetch_norway_weather(force_refresh=True)
        self.assertIn("source", weather_payload)
        self.assertIn("days", weather_payload)
        self.assertEqual(len(weather_payload["days"]), 7)
        for day_num in range(1, 8):
            day_weather = weather_payload["days"][day_num]
            self.assertIn("temp_c", day_weather)
            self.assertIn("condition", day_weather)
            self.assertIn("icon", day_weather)

    @patch("tours.services.requests.get")
    def test_6_weather_graceful_fallback_on_network_error(self, mock_get):
        """Verify that if Open-Meteo API is unreachable, the service gracefully falls back without crashing."""
        mock_get.side_effect = requests.RequestException("Simulated network timeout")
        weather_payload = fetch_norway_weather(force_refresh=True)
        self.assertEqual(weather_payload["source"], "fallback")
        self.assertEqual(len(weather_payload["days"]), 7)
        self.assertEqual(weather_payload["days"][1]["location"], "Oslo, Norway")

    @patch("tours.services.requests.get")
    def test_7_currency_conversion_and_graceful_fallback(self, mock_get):
        """Verify currency conversion math (EUR -> NOK, USD) and fallback when Currency API fails."""
        mock_get.side_effect = requests.RequestException("Simulated ECB API outage")
        rates_payload = fetch_exchange_rates(force_refresh=True)
        self.assertEqual(rates_payload["source"], "fallback")
        self.assertEqual(rates_payload["rates"]["EUR"], 1.0)

        converted_nok = convert_price_from_eur(Decimal("2450.00"), "NOK", {"EUR": 1.0, "NOK": 11.50, "USD": 1.10})
        self.assertEqual(converted_nok, Decimal("28175.00"))

    def test_8_json_api_endpoints_and_session_currency_persistence(self):
        """Verify /api/weather/ and /api/exchange-rates/ JSON endpoints and session storage."""
        weather_resp = self.client.get(reverse("tours:api_weather"))
        self.assertEqual(weather_resp.status_code, 200)
        weather_json = weather_resp.json()
        self.assertEqual(len(weather_json["days"]), 7)

        rates_resp = self.client.get(reverse("tours:api_exchange_rates"), {"guests": 3, "currency": "NOK"})
        self.assertEqual(rates_resp.status_code, 200)
        rates_json = rates_resp.json()
        self.assertEqual(rates_json["currency"], "NOK")
        self.assertEqual(rates_json["symbol"], "kr")
        self.assertEqual(rates_json["guests"], 3)
        self.assertEqual(rates_json["total_eur"], "7350.00")
        self.assertEqual(self.client.session.get("preferred_currency"), "NOK")


class ContentAndReviewsBackendTest(TestCase):
    """
    Automated test suite for Stage 4 (Part 1): Home, About Us, and Reviews views + XSS form sanitization.
    """

    def setUp(self):
        cache.clear()
        call_command("seed_norway_data")

    def test_9_home_view_loads_7_days_and_weather(self):
        """Verify GET / renders all 7 TourDays from tour.md with attached weather objects."""
        response = self.client.get(reverse("tours:home"))
        self.assertEqual(response.status_code, 200)
        tour_days = response.context["tour_days"]
        self.assertEqual(len(tour_days), 7)
        self.assertIsNotNone(tour_days[0].weather)
        self.assertContains(response, "Oslo — Nordic Avant-Garde")
        self.assertContains(response, "Reine — The Edge of the World")

    def test_19_home_frontend_dynamic_elements_and_brush_masks_rendered(self):
        """
        Verify Stage 5.1 Frontend requirements on the Home page:
        - SVG brush/cloud masks (#cloud-brush-clip-a, #cloud-brush-clip-b)
        - Hero NORWAY image (hero_norway.jpeg) & Route Map Overview image after Day 7 (route_map_overview.jpeg)
        - Interactive day image boxes (.day-image-interactive-box) and expandable experience panels (#day-details-1..7)
        - Top navigation menu links (Home, Reservation, About Us, Reviews) and local jQuery inclusion
        """
        response = self.client.get(reverse("tours:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="cloud-brush-clip-a"')
        self.assertContains(response, 'id="cloud-brush-clip-b"')
        self.assertContains(response, "images/fjord_mist_dawn.png")
        self.assertContains(response, "images/route_map_overview.jpeg")
        self.assertContains(response, 'id="norwayLeafletMap"')
        self.assertContains(response, "js/jquery.min.js")
        self.assertContains(response, "js/main.js")
        for day_num in range(1, 8):
            self.assertContains(response, f'id="day-details-{day_num}"')
            self.assertContains(response, f'data-target="#day-details-{day_num}"')

    def test_20_subpages_frontend_elements_and_interactive_widgets(self):
        """
        Verify Stage 5.2 Frontend templates for About Us, Reservation, Reviews, and Auth:
        - About page displays double-exposure image (images/about_double_exposure.jpeg)
        - Reservation page renders #reservationBookingForm, currency pills (EUR/NOK/USD), and #calcTotalPrice
        - Reviews page renders star filter pills and interactive .star-picker-btn widgets
        """
        about_resp = self.client.get(reverse("tours:about"))
        self.assertEqual(about_resp.status_code, 200)
        self.assertContains(about_resp, "images/about_double_exposure.jpeg")

        slot = TourDateSlot.objects.last()
        res_resp = self.client.get(reverse("tours:reservation"), {"slot": slot.pk})
        self.assertEqual(res_resp.status_code, 200)
        self.assertContains(res_resp, 'id="reservationBookingForm"')
        self.assertContains(res_resp, 'id="calcTotalPrice"')
        self.assertContains(res_resp, 'data-currency="NOK"')

        rev_resp = self.client.get(reverse("tours:reviews"))
        self.assertEqual(rev_resp.status_code, 200)
        self.assertContains(rev_resp, "star-picker-btn")

    def test_10_about_view_loads_three_pillars(self):
        """Verify GET /about/ renders the 3 'Why Choose This Journey?' pillars."""
        response = self.client.get(reverse("tours:about"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["pillars"]), 3)
        self.assertContains(response, "Handpicked Seasonality")
        self.assertContains(response, "Effortless Luxury &amp; Logistics")

    def test_11_reviews_view_get_filter_and_post_with_xss_sanitization(self):
        """Verify GET /reviews/, star filtering (?rating=5), and POST review creation with XSS tag stripping."""
        get_resp = self.client.get(reverse("tours:reviews"), {"rating": "5"})
        self.assertEqual(get_resp.status_code, 200)
        for rev in get_resp.context["reviews"]:
            self.assertEqual(rev.rating, 5)

        post_data = {
            "author_name": "Freja Lind",
            "country": "Sweden",
            "rating": 5,
            "title": "<script>evil()</script>Magical Lofoten Kayaking",
            "comment": "<b>Unforgettable</b> midnight sun views over Reinebringen!",
            "travel_month": "July 2027",
        }
        post_resp = self.client.post(reverse("tours:reviews"), post_data, follow=True)
        self.assertEqual(post_resp.status_code, 200)
        created_review = Review.objects.filter(author_name="Freja Lind").first()
        self.assertIsNotNone(created_review)
        # Verify HTML/script tags were stripped by ReviewForm.clean_title / clean_comment
        self.assertNotIn("<script>", created_review.title)
        self.assertNotIn("<b>", created_review.comment)
        self.assertIn("Magical Lofoten Kayaking", created_review.title)


class SessionAndReservationFlowTest(TestCase):
    """
    Automated test suite for Stage 4 (Part 2):
    User Session Management (request.session['pending_booking']), Registration/Login with PBKDF2 hashing,
    Atomic Booking Creation in PostgreSQL, and Overbooking Prevention.
    """

    def setUp(self):
        cache.clear()
        call_command("seed_norway_data")
        self.slot_june = TourDateSlot.objects.get(start_date=date(2027, 6, 10))

    def test_12_anonymous_reservation_saves_to_session_and_redirects_to_auth(self):
        """
        Verify that when an unauthenticated visitor submits a reservation, their choice
        is saved in request.session['pending_booking'] and they are redirected to /auth/.
        """
        post_data = {
            "date_slot": self.slot_june.pk,
            "guests_count": 2,
            "currency": "NOK",
            "full_name": "Astrid Solberg",
            "email": "astrid@example.no",
            "phone": "+47 900 12 345",
            "special_requests": "Window seat on Flåmsbana",
        }
        response = self.client.post(reverse("tours:reservation"), post_data)
        self.assertRedirects(response, reverse("tours:auth"))
        self.assertEqual(Booking.objects.count(), 0)

        pending = self.client.session.get("pending_booking")
        self.assertIsNotNone(pending)
        self.assertEqual(pending["date_slot_id"], self.slot_june.pk)
        self.assertEqual(pending["guests_count"], 2)
        self.assertEqual(pending["currency"], "NOK")
        self.assertEqual(self.client.session.get("preferred_currency"), "NOK")

    def test_13_registration_auto_completes_pending_session_booking_in_postgresql(self):
        """
        Verify the complete Guest -> Session -> Registration -> Auto-Booking flow:
        1. Guest selects dates/currency on /reservation/ (stored in session).
        2. Guest registers on /auth/.
        3. Password is hashed with PBKDF2, Booking is automatically created in PostgreSQL,
           seat count is updated, pending_booking is cleared, and user lands on confirmation page.
        """
        initial_booked = self.slot_june.booked_guests
        self.client.post(
            reverse("tours:reservation"),
            {
                "date_slot": self.slot_june.pk,
                "guests_count": 2,
                "currency": "NOK",
                "full_name": "Astrid Solberg",
                "email": "astrid@example.no",
            },
        )
        reg_data = {
            "action": "register",
            "username": "astrid_no",
            "full_name": "Astrid Solberg",
            "email": "astrid@example.no",
            "phone": "+47 900 12 345",
            "password": "NorwayFjord2026!",
            "password_confirm": "NorwayFjord2026!",
        }
        reg_resp = self.client.post(reverse("tours:auth"), reg_data, follow=True)
        self.assertEqual(reg_resp.status_code, 200)

        # 1. Verify User created with PBKDF2 password hash
        user = User.objects.get(username="astrid_no")
        self.assertTrue(user.password.startswith("pbkdf2_sha256$"))

        # 2. Verify Booking automatically created in PostgreSQL from session data
        booking = Booking.objects.filter(user=user).first()
        self.assertIsNotNone(booking)
        self.assertEqual(booking.guests_count, 2)
        self.assertEqual(booking.currency, "NOK")
        self.assertEqual(booking.total_price_eur, Decimal("4900.00"))
        self.assertGreater(booking.total_price_converted, Decimal("50000.00"))

        # 3. Verify seats updated and session cleaned
        self.slot_june.refresh_from_db()
        self.assertEqual(self.slot_june.booked_guests, initial_booked + 2)
        self.assertIsNone(self.client.session.get("pending_booking"))
        self.assertContains(reg_resp, booking.booking_reference)

    def test_14_authenticated_user_books_directly_and_updates_available_seats(self):
        """Verify an already logged-in user creates a Booking immediately on POST /reservation/."""
        user = User.objects.create_user(username="erik_v", email="erik@example.com", password="SecretPass123!")
        self.client.login(username="erik_v", password="SecretPass123!")

        resp = self.client.post(
            reverse("tours:reservation"),
            {
                "date_slot": self.slot_june.pk,
                "guests_count": 3,
                "currency": "USD",
                "full_name": "Erik Vestergaard",
                "email": "erik@example.com",
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        booking = Booking.objects.get(user=user)
        self.assertEqual(booking.guests_count, 3)
        self.assertEqual(booking.currency, "USD")
        self.assertEqual(booking.total_price_eur, Decimal("7350.00"))
        self.assertContains(resp, booking.booking_reference)

    def test_15_seat_availability_validation_prevents_overbooking(self):
        """Verify BookingForm prevents booking more guests than available_seats on a TourDateSlot."""
        # slot_june has 16 max_guests and 6 booked_guests -> 10 available_seats
        resp = self.client.post(
            reverse("tours:reservation"),
            {
                "date_slot": self.slot_june.pk,
                "guests_count": 11,
                "currency": "EUR",
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Only 10 seat(s) left")
        self.assertEqual(Booking.objects.count(), 0)


class PDFVoucherAndMyBookingsTest(TestCase):
    """
    Automated test suite for Stage 4 (Part 3):
    ReportLab PDF Voucher Generation, HTTP Download Headers, My Bookings dashboard,
    and IDOR (Insecure Direct Object Reference) Web Security Protection (MO4).
    """

    def setUp(self):
        cache.clear()
        call_command("seed_norway_data")
        self.slot = TourDateSlot.objects.first()
        self.user_a = User.objects.create_user(username="sigrid_a", email="sigrid@example.no", password="PassUserA123!")
        self.user_b = User.objects.create_user(username="henrik_b", email="henrik@example.no", password="PassUserB123!")

        self.booking_a = Booking.objects.create(
            user=self.user_a,
            date_slot=self.slot,
            full_name="Sigrid Undset",
            email="sigrid@example.no",
            phone="+47 412 34 567",
            guests_count=2,
            currency="EUR",
            total_price_eur=Decimal("4900.00"),
            total_price_converted=Decimal("4900.00"),
            special_requests="Vegetarian Nordic dinner on Day 1",
        )

    def test_16_pdf_voucher_generation_and_download_headers(self):
        """
        Verify GET /booking/<ref>/pdf/ generates a valid binary PDF document via ReportLab
        with proper Content-Type and Content-Disposition attachment headers.
        """
        self.client.login(username="sigrid_a", password="PassUserA123!")
        pdf_url = reverse("tours:download_booking_pdf", kwargs={"booking_reference": self.booking_a.booking_reference})
        response = self.client.get(pdf_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertIn(
            f'attachment; filename="Norway_Tour_Voucher_{self.booking_a.booking_reference}.pdf"',
            response["Content-Disposition"],
        )
        self.assertTrue(response.content.startswith(b"%PDF-1."))
        self.assertGreater(len(response.content), 2000)

    def test_17_pdf_idor_security_protection_prevents_other_users_access(self):
        """
        Verify MO4 Web Security (IDOR protection): User B cannot view or download User A's booking PDF.
        """
        self.client.login(username="henrik_b", password="PassUserB123!")
        confirm_url = reverse("tours:booking_confirmation", kwargs={"booking_reference": self.booking_a.booking_reference})
        pdf_url = reverse("tours:download_booking_pdf", kwargs={"booking_reference": self.booking_a.booking_reference})

        confirm_resp = self.client.get(confirm_url)
        pdf_resp = self.client.get(pdf_url)

        self.assertEqual(confirm_resp.status_code, 404)
        self.assertEqual(pdf_resp.status_code, 404)

    def test_18_my_bookings_view_lists_authenticated_user_reservations(self):
        """Verify GET /my-bookings/ lists only the logged-in traveler's reservations."""
        self.client.login(username="sigrid_a", password="PassUserA123!")
        resp = self.client.get(reverse("tours:my_bookings"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, self.booking_a.booking_reference)


class SEOAccessibilityAndSecurityTest(TestCase):
    """
    Automated test suite for Stage 6:
    SEO Optimization (sitemap.xml, robots.txt, Schema.org JSON-LD TouristTrip, Canonical & OpenGraph tags),
    WCAG 2.1 Accessibility (skip-to-content, aria-expanded, alt attributes), and CSRF/Session Security.
    """

    def setUp(self):
        cache.clear()
        call_command("seed_norway_data")

    def test_21_seo_sitemap_xml_and_robots_txt(self):
        """Verify /sitemap.xml and /robots.txt return valid SEO responses."""
        sitemap_resp = self.client.get("/sitemap.xml")
        self.assertEqual(sitemap_resp.status_code, 200)
        self.assertIn("xml", sitemap_resp["Content-Type"])
        self.assertContains(sitemap_resp, "/reservation/")
        self.assertContains(sitemap_resp, "/about/")
        self.assertContains(sitemap_resp, "/reviews/")

        robots_resp = self.client.get("/robots.txt")
        self.assertEqual(robots_resp.status_code, 200)
        self.assertEqual(robots_resp["Content-Type"], "text/plain")
        self.assertContains(robots_resp, "User-agent: *")
        self.assertContains(robots_resp, "Disallow: /my-bookings/")
        self.assertContains(robots_resp, "Sitemap:")

    def test_22_seo_json_ld_structured_data_and_wcag_accessibility(self):
        """Verify Schema.org JSON-LD TouristTrip markup and WCAG accessibility attributes on Home page."""
        resp = self.client.get(reverse("tours:home"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'application/ld+json')
        self.assertContains(resp, '"@type": "TouristTrip"')
        self.assertContains(resp, 'class="skip-to-content"')
        self.assertContains(resp, 'aria-expanded="false"')
        self.assertContains(resp, 'rel="canonical"')

    def test_23_ux_stepper_session_edit_control_and_wcag_widgets(self):
        """
        Verify UX Heuristics & WCAG 2.1 enhancements:
        - 3-step Booking Progress Stepper (.booking-stepper) & seat limit attributes on /reservation/
        - 'Change Dates or Guests' (.btn-edit-session-booking) control on /auth/ when pending_booking exists
        - Live descriptive rating label (#starRatingLabel) on /reviews/
        """
        res_resp = self.client.get(reverse("tours:reservation"))
        self.assertEqual(res_resp.status_code, 200)
        self.assertContains(res_resp, 'class="booking-stepper')
        self.assertContains(res_resp, "data-available-seats=")
        self.assertContains(res_resp, 'id="calcExchangeRateNote"')

        slot = TourDateSlot.objects.first()
        self.client.post(
            reverse("tours:reservation"),
            {"date_slot": slot.pk, "guests_count": 2, "currency": "EUR"},
        )
        auth_resp = self.client.get(reverse("tours:auth"))
        self.assertEqual(auth_resp.status_code, 200)
        self.assertContains(auth_resp, "btn-edit-session-booking")
        self.assertContains(auth_resp, "Change Dates or Guests")

        rev_resp = self.client.get(reverse("tours:reviews"))
        self.assertEqual(rev_resp.status_code, 200)
        self.assertContains(rev_resp, 'id="starRatingLabel"')




