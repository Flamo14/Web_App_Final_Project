from datetime import date
from decimal import Decimal
from django.core.management.base import BaseCommand
from tours.models import TourDay, TourDateSlot, Booking, Review


class Command(BaseCommand):
    help = "Seeds PostgreSQL with the 7-day Norway itinerary from tour.md, departure date slots, and initial reviews."

    def handle(self, *args, **options):
        days_data = [
            {
                "day_number": 1,
                "title": "Oslo — Nordic Avant-Garde & Waterfront Serenity",
                "location": "Oslo, Norway",
                "latitude": 59.9139,
                "longitude": 10.7522,
                "atmosphere_text": (
                    "Welcome to Norway’s vibrant capital, where sleek contemporary architecture meets tranquil "
                    "forest-lined shores. In late spring and summer, Oslo comes alive with sunlit waterfront "
                    "promenades, blooming parks, and long twilight evenings that linger past midnight."
                ),
                "morning_label": "Morning & Afternoon",
                "morning_text": (
                    "Begin your journey with a leisurely walk up the gleaming white marble roof of the Oslo Opera "
                    "House, seemingly rising straight out of the Oslofjord. Continue to Vigeland Park, the world’s "
                    "largest sculpture park created by a single artist, bathed in lush greenery and summer blossoms."
                ),
                "afternoon_label": "",
                "afternoon_text": "",
                "evening_label": "Evening",
                "evening_text": (
                    "Enjoy a welcome Nordic dinner along the harbor, savoring fresh Arctic char, local berries, "
                    "and crisp fjord air as the sun dips low over the water."
                ),
                "image_filename": "images/day1_oslo.jpeg",
            },
            {
                "day_number": 2,
                "title": "Flåm & Nærøyfjord — The World’s Most Scenic Rail & Fjord Symphony",
                "location": "Flåm & Nærøyfjord",
                "latitude": 60.8628,
                "longitude": 7.1142,
                "atmosphere_text": (
                    "Leave the city behind and descend into the heart of Fjord Norway. Imagine towering emerald "
                    "cliffs plunging vertically into mirror-still turquoise waters, with thundering waterfalls "
                    "fed by melting mountain snow."
                ),
                "morning_label": "Morning",
                "morning_text": (
                    "Board the legendary Flåm Railway (Flåmsbana)—one of the steepest and most breathtaking train "
                    "journeys in the world. Wind past sheer canyon walls and pause at the roaring Kjosfossen "
                    "waterfall, where mist dances in the sunlight."
                ),
                "afternoon_label": "Afternoon",
                "afternoon_text": (
                    "Glide silently aboard an eco-friendly electric vessel through the UNESCO-listed Nærøyfjord, "
                    "the narrowest fjord in Europe, surrounded by untouched mountain farms and dramatic peaks."
                ),
                "evening_label": "Evening",
                "evening_text": (
                    "Ascend to the Stegastein viewpoint, suspended 650 meters above the water, for an unforgettable "
                    "panoramic toast overlooking the fjord valley."
                ),
                "image_filename": "images/day2_flam.jpg",
            },
            {
                "day_number": 3,
                "title": "Bergen — Hanseatic Heritage & Coastal Charm",
                "location": "Bergen, Norway",
                "latitude": 60.3913,
                "longitude": 5.3221,
                "atmosphere_text": (
                    "Nestled between seven lush mountains and the North Sea, Bergen is a storybook harbor town "
                    "bursting with maritime history, colorful wooden facades, and an irresistible coastal energy."
                ),
                "morning_label": "Morning",
                "morning_text": (
                    "Wander through the narrow cobblestone alleys of Bryggen, a UNESCO World Heritage wharf lined "
                    "with centuries-old tilted wooden merchant houses painted in warm ochre, crimson, and mustard."
                ),
                "afternoon_label": "Afternoon",
                "afternoon_text": (
                    "Sample freshly caught king crab, smoked salmon, and artisan cheeses at the bustling Fishmarket "
                    "in Bergen, then take the Fløibanen funicular to the summit of Mount Fløyen for sweeping views "
                    "of the archipelago."
                ),
                "evening_label": "Evening",
                "evening_text": (
                    "Stroll through the historic wooden neighborhoods of Nordnes, where roses climb whitewashed "
                    "fences under the soft Nordic twilight."
                ),
                "image_filename": "images/day3_bergen.jpeg",
            },
            {
                "day_number": 4,
                "title": "Geirangerfjord — Crown Jewel of the Fjords",
                "location": "Geirangerfjord, Norway",
                "latitude": 62.1008,
                "longitude": 7.2059,
                "atmosphere_text": (
                    "Widely regarded as the most iconic landscape in Scandinavia, Geirangerfjord is a masterpiece "
                    "of raw natural beauty—deep sapphire waters framed by snow-dusted peaks and ribbons of silver "
                    "waterfalls cascading hundreds of meters down sheer rock faces."
                ),
                "morning_label": "Morning & Afternoon",
                "morning_text": (
                    "Embark on a scenic cruise through Geirangerfjord, passing directly beneath the famous Seven "
                    "Sisters Waterfall, whose seven separate streams plunge gracefully into the fjord."
                ),
                "afternoon_label": "Late Afternoon",
                "afternoon_text": (
                    "Drive up the winding mountain road to Flydalsjuvet, one of Norway’s most photographed "
                    "viewpoints, offering a heart-stopping perspective over the deep fjord valley below."
                ),
                "evening_label": "Evening",
                "evening_text": (
                    "Unwind at a fjord-view spa hotel, soaking in warm outdoor infinity pools while watching the "
                    "golden light shift across the cliffs."
                ),
                "image_filename": "images/day4_geirangerfjord.jpeg",
            },
            {
                "day_number": 5,
                "title": "Trollstigen & Ålesund — Serpentine Roads & Art Nouveau Elegance",
                "location": "Trollstigen & Ålesund",
                "latitude": 62.4722,
                "longitude": 6.1495,
                "atmosphere_text": (
                    "Today combines high-altitude mountain drama with coastal architectural romance. Only open "
                    "during the warmer months, this route takes you across Norway’s dramatic alpine spine straight "
                    "to a fairytale town set on the Atlantic edge."
                ),
                "morning_label": "Morning",
                "morning_text": (
                    "Traverse the famous Trollstigen (The Troll’s Path), a thrilling mountain road featuring eleven "
                    "hairpin bends carved into steep mountainsides, flanked by roaring waterfalls and dramatic "
                    "steel-and-glass viewing platforms."
                ),
                "afternoon_label": "Afternoon",
                "afternoon_text": (
                    "Arrive in Ålesund, a picturesque port town spread across several islands and renowned for its "
                    "turrets, spires, and pastel Art Nouveau architecture."
                ),
                "evening_label": "Evening",
                "evening_text": (
                    "Climb the 418 steps to Aksla Viewpoint just before sunset for a postcard-perfect panorama of "
                    "the islands, mountains, and shimmering ocean."
                ),
                "image_filename": "images/day5_trollstigen_alesund.jpeg",
            },
            {
                "day_number": 6,
                "title": "The Lofoten Islands — Arctic Paradise Under the Midnight Sun",
                "location": "Lofoten Islands & Henningsvær",
                "latitude": 68.1537,
                "longitude": 14.2016,
                "atmosphere_text": (
                    "Fly north above the Arctic Circle into a surreal realm where jagged granite peaks rise "
                    "directly out of crystal-clear turquoise bays, white-sand beaches meet emerald waters, and "
                    "vibrant red fishermen’s cabins (rorbuer) dot the shoreline."
                ),
                "morning_label": "Morning & Afternoon",
                "morning_text": (
                    "Explore the artistic fishing village of Henningsvær, set on tiny islets connected by scenic "
                    "bridges. Browse local glassblowing studios, cozy harbor cafés, and admire its world-famous "
                    "waterfront football pitch."
                ),
                "afternoon_label": "",
                "afternoon_text": "",
                "evening_label": "Evening",
                "evening_text": (
                    "Experience the magic of the Midnight Sun—a phenomenon where the sun never sets, bathing the "
                    "Arctic mountains in an endless, ethereal golden glow throughout the night."
                ),
                "image_filename": "images/day6_lofoten.jpeg",
            },
            {
                "day_number": 7,
                "title": "Reine — The Edge of the World & Farewell",
                "location": "Reine, Lofoten",
                "latitude": 67.9325,
                "longitude": 13.0897,
                "atmosphere_text": (
                    "Save the most breathtaking vista for last. Reine is the quintessential Arctic dream—a tranquil "
                    "village tucked beneath towering, cathedral-like peaks reflected in glassy fjord waters."
                ),
                "morning_label": "Morning",
                "morning_text": (
                    "For adventure seekers, ascend the stone steps of Reinebringen for one of the most iconic "
                    "360-degree views in the world, overlooking scattered islands, turquoise lagoons, and winding "
                    "bridges. (Prefer a gentler pace? Enjoy a peaceful morning kayak paddle through Reinefjord.)"
                ),
                "afternoon_label": "Afternoon",
                "afternoon_text": (
                    "Savor a farewell lunch of fresh Arctic cod and warm cloudberry dessert in a waterfront rorbu "
                    "restaurant before your scenic transfer for your onward journey home."
                ),
                "evening_label": "",
                "evening_text": "",
                "image_filename": "images/day7_reine.jpeg",
            },
        ]

        for day_item in days_data:
            TourDay.objects.update_or_create(
                day_number=day_item["day_number"],
                defaults=day_item,
            )

        slots_data = [
            {
                "start_date": date(2027, 5, 20),
                "end_date": date(2027, 5, 27),
                "season_label": "Spring Waterfalls & Blossom",
                "price_eur": Decimal("2450.00"),
                "max_guests": 16,
                "booked_guests": 4,
            },
            {
                "start_date": date(2027, 6, 10),
                "end_date": date(2027, 6, 17),
                "season_label": "Early Midnight Sun",
                "price_eur": Decimal("2450.00"),
                "max_guests": 16,
                "booked_guests": 6,
            },
            {
                "start_date": date(2027, 6, 24),
                "end_date": date(2027, 7, 1),
                "season_label": "Midsummer Solstice Peak",
                "price_eur": Decimal("2450.00"),
                "max_guests": 16,
                "booked_guests": 9,
            },
            {
                "start_date": date(2027, 7, 15),
                "end_date": date(2027, 7, 22),
                "season_label": "High Summer Fjords & Arctic Glow",
                "price_eur": Decimal("2450.00"),
                "max_guests": 16,
                "booked_guests": 5,
            },
            {
                "start_date": date(2027, 8, 5),
                "end_date": date(2027, 8, 12),
                "season_label": "Emerald Fjords & Golden Twilight",
                "price_eur": Decimal("2450.00"),
                "max_guests": 16,
                "booked_guests": 3,
            },
            {
                "start_date": date(2027, 8, 19),
                "end_date": date(2027, 8, 26),
                "season_label": "Late Summer Serenity",
                "price_eur": Decimal("2450.00"),
                "max_guests": 16,
                "booked_guests": 2,
            },
        ]

        created_2027_slots = []
        for slot_item in slots_data:
            slot_obj, _ = TourDateSlot.objects.update_or_create(
                start_date=slot_item["start_date"],
                end_date=slot_item["end_date"],
                defaults=slot_item,
            )
            created_2027_slots.append(slot_obj)

        # Migrate any existing bookings from legacy 2026 slots to matching 2027 slots and clean up 2026 slots
        legacy_slots = TourDateSlot.objects.filter(start_date__year=2026)
        if legacy_slots.exists() and created_2027_slots:
            for old_slot in legacy_slots:
                replacement = next(
                    (
                        s
                        for s in created_2027_slots
                        if s.start_date.month == old_slot.start_date.month
                        and s.start_date.day == old_slot.start_date.day
                    ),
                    created_2027_slots[0],
                )
                Booking.objects.filter(date_slot=old_slot).update(date_slot=replacement)
            legacy_slots.delete()

        reviews_data = [
            {
                "author_name": "Eleanor Vance",
                "country": "United Kingdom",
                "rating": 5,
                "title": "The Midnight Sun in Lofoten Changed My Life",
                "comment": (
                    "From walking on the marble roof of the Oslo Opera House to kayaking in Reinefjord at midnight "
                    "under golden sunlight, every single transition was effortless. The electric cruise through "
                    "Nærøyfjord felt like entering another world."
                ),
                "travel_month": "June 2025",
            },
            {
                "author_name": "Marcus & Clara Lindqvist",
                "country": "Germany",
                "rating": 5,
                "title": "Flawless Logistics & Unforgettable Views",
                "comment": (
                    "Driving up Trollstigen and soaking in the outdoor spa overlooking Geirangerfjord were pure "
                    "magic. The boutique hotels and local Arctic char dinners exceeded every expectation."
                ),
                "travel_month": "July 2025",
            },
            {
                "author_name": "Sophia Chen",
                "country": "Canada",
                "rating": 5,
                "title": "A Masterpiece of Nordic Travel Design",
                "comment": (
                    "I loved how the itinerary balanced iconic sights like Flåmsbana and Bryggen with intimate "
                    "coastal villages like Henningsvær. Climbing Reinebringen on Day 7 was the ultimate finale!"
                ),
                "travel_month": "May 2025",
            },
            {
                "author_name": "Liam O'Connor",
                "country": "Ireland",
                "rating": 4,
                "title": "Breathtaking Fjords & Authentic Rorbu Cabins",
                "comment": (
                    "Everything was organized down to the smallest detail. Pack layers for the fjord cruises as the "
                    "waterfall mist near the Seven Sisters is refreshing and dramatic!"
                ),
                "travel_month": "August 2025",
            },
        ]

        if Review.objects.count() == 0:
            for rev in reviews_data:
                Review.objects.create(**rev)

        self.stdout.write(
            self.style.SUCCESS(
                f"Successfully seeded {TourDay.objects.count()} TourDays, "
                f"{TourDateSlot.objects.count()} TourDateSlots, and {Review.objects.count()} Reviews."
            )
        )
