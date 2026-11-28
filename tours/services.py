import logging
from decimal import Decimal, ROUND_HALF_UP
import requests
from django.core.cache import cache
from .models import TourDay

logger = logging.getLogger(__name__)

# Default fallback rates (EUR base) if external API is unreachable
FALLBACK_EXCHANGE_RATES = {
    "EUR": 1.0,
    "NOK": 11.65,
    "USD": 1.08,
}

CURRENCY_SYMBOLS = {
    "EUR": "€",
    "NOK": "kr",
    "USD": "$",
}

# Realistic spring-summer fallback weather for each of the 7 Norwegian stops
FALLBACK_DAY_WEATHER = {
    1: {"temp_c": 18.5, "condition": "Clear Nordic Sky", "icon": "☀️", "wind_kmh": 11.0},
    2: {"temp_c": 15.0, "condition": "Partly Cloudy & Crisp", "icon": "⛅", "wind_kmh": 9.5},
    3: {"temp_c": 16.2, "condition": "Coastal Breeze", "icon": "🌤️", "wind_kmh": 14.0},
    4: {"temp_c": 14.8, "condition": "Sunlit Fjord Mist", "icon": "⛅", "wind_kmh": 8.0},
    5: {"temp_c": 13.5, "condition": "Alpine Sun & Clouds", "icon": "🌤️", "wind_kmh": 16.0},
    6: {"temp_c": 12.9, "condition": "Midnight Sun Glow", "icon": "☀️", "wind_kmh": 13.0},
    7: {"temp_c": 13.4, "condition": "Arctic Clarity", "icon": "☀️", "wind_kmh": 12.0},
}


def decode_wmo_weather(code: int) -> tuple[str, str]:
    """
    Translates WMO Weather interpretation codes (WW) from Open-Meteo API
    into a user-friendly description and weather icon.
    """
    if code == 0:
        return "Clear Nordic Sky", "☀️"
    if code in (1, 2):
        return "Mostly Clear", "🌤️"
    if code == 3:
        return "Partly Cloudy", "⛅"
    if code in (45, 48):
        return "Fjord Mist", "🌫️"
    if code in (51, 53, 55, 56, 57):
        return "Light Fjord Drizzle", "🌦️"
    if code in (61, 63, 65, 66, 67, 80, 81, 82):
        return "Refreshing Rain", "🌧️"
    if code in (71, 73, 75, 77, 85, 86):
        return "Alpine Snow Flurries", "❄️"
    if code in (95, 96, 99):
        return "Dramatic Storm", "⛈️"
    return "Crisp Nordic Air", "⛅"


def fetch_norway_weather(force_refresh: bool = False) -> dict:
    """
    Fetches real-time weather for all 7 TourDay coordinates in Norway using
    the Open-Meteo API (https://api.open-meteo.com/v1/forecast).
    Caches results for 30 minutes and provides graceful error handling with fallback data.
    """
    cache_key = "norway_tour_weather_v1"
    if not force_refresh:
        cached = cache.get(cache_key)
        if cached:
            return cached

    days = list(TourDay.objects.all().order_by("day_number"))
    if not days:
        return {"source": "fallback", "days": FALLBACK_DAY_WEATHER}

    latitudes = ",".join(str(d.latitude) for d in days)
    longitudes = ",".join(str(d.longitude) for d in days)

    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": latitudes,
        "longitude": longitudes,
        "current": "temperature_2m,weather_code,wind_speed_10m",
        "timezone": "Europe/Oslo",
    }

    weather_by_day = {}
    source = "live_api"

    try:
        response = requests.get(url, params=params, timeout=4.0)
        response.raise_for_status()
        payload = response.json()

        # When multiple coordinates are requested, Open-Meteo returns a JSON list
        items = payload if isinstance(payload, list) else [payload]

        for idx, day in enumerate(days):
            item = items[idx] if idx < len(items) else {}
            current = item.get("current", {})
            temp_c = current.get("temperature_2m")
            wmo_code = current.get("weather_code", 1)
            wind_kmh = current.get("wind_speed_10m", 10.0)

            if temp_c is not None:
                condition, icon = decode_wmo_weather(int(wmo_code))
                weather_by_day[day.day_number] = {
                    "day_number": day.day_number,
                    "location": day.location,
                    "temp_c": round(float(temp_c), 1),
                    "condition": condition,
                    "icon": icon,
                    "wind_kmh": round(float(wind_kmh), 1),
                }
            else:
                fb = FALLBACK_DAY_WEATHER.get(day.day_number, FALLBACK_DAY_WEATHER[1])
                weather_by_day[day.day_number] = {
                    "day_number": day.day_number,
                    "location": day.location,
                    **fb,
                }

    except (requests.RequestException, ValueError, KeyError) as exc:
        logger.warning("Open-Meteo API unreachable, using graceful fallback weather: %s", exc)
        source = "fallback"
        for day in days:
            fb = FALLBACK_DAY_WEATHER.get(day.day_number, FALLBACK_DAY_WEATHER[1])
            weather_by_day[day.day_number] = {
                "day_number": day.day_number,
                "location": day.location,
                **fb,
            }

    result = {"source": source, "days": weather_by_day}
    cache.set(cache_key, result, timeout=1800)  # Cache for 30 minutes
    return result


def fetch_exchange_rates(force_refresh: bool = False) -> dict:
    """
    Fetches live currency exchange rates from EUR to NOK and USD via the
    Frankfurter European Central Bank API (https://api.frankfurter.app/latest).
    Caches results for 1 hour and falls back gracefully if offline.
    """
    cache_key = "norway_exchange_rates_v1"
    if not force_refresh:
        cached = cache.get(cache_key)
        if cached:
            return cached

    url = "https://api.frankfurter.app/latest"
    params = {"from": "EUR", "to": "NOK,USD"}

    rates = dict(FALLBACK_EXCHANGE_RATES)
    source = "live_api"

    try:
        response = requests.get(url, params=params, timeout=4.0)
        response.raise_for_status()
        data = response.json()
        api_rates = data.get("rates", {})
        if "NOK" in api_rates and "USD" in api_rates:
            rates["NOK"] = round(float(api_rates["NOK"]), 4)
            rates["USD"] = round(float(api_rates["USD"]), 4)
    except (requests.RequestException, ValueError, KeyError) as exc:
        logger.warning("Frankfurter Currency API unreachable, using fallback rates: %s", exc)
        source = "fallback"

    result = {
        "source": source,
        "base": "EUR",
        "rates": rates,
        "symbols": CURRENCY_SYMBOLS,
    }
    cache.set(cache_key, result, timeout=3600)
    return result


def convert_price_from_eur(amount_eur: Decimal, currency: str, rates_dict: dict | None = None) -> Decimal:
    """
    Converts a Decimal EUR amount into the target currency (EUR, NOK, or USD)
    and rounds to 2 decimal places.
    """
    currency = (currency or "EUR").upper()
    if currency not in ("EUR", "NOK", "USD"):
        currency = "EUR"

    if rates_dict is None:
        rates_dict = fetch_exchange_rates().get("rates", FALLBACK_EXCHANGE_RATES)

    rate = Decimal(str(rates_dict.get(currency, 1.0)))
    converted = (Decimal(amount_eur) * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return converted
