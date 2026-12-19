"""
YAQEEN live weather integration.

Fetches real current temperature and wind speed for each region from
Open-Meteo (https://open-meteo.com) — a free weather API that needs no
API key or signup, which matters for a hackathon demo (no secrets to
manage or leak).

IMPORTANT — read this before demoing:
- This makes a real network call. It works from the machine actually
  running `python app.py`, wherever that has internet access. This
  module has not been run end-to-end against the live service during
  development — it was only reviewed for correctness. Test it yourself
  before relying on it live in front of judges.
  This exact limitation is where a real bug was previously hiding: an
  external review caught that Open-Meteo's windspeed is returned in
  km/h by default, while every downstream consumer (ieee738.py's
  convective-cooling equations, matching the m/s units synthetic wind
  data has always used) expects m/s. "Reviewed but not run live" is
  precisely the kind of gap unit-mismatch bugs slip through — fixed
  now by converting km/h -> m/s at the single point live data enters
  the system (see fetch_live_weather below), and locked in with a unit
  test that checks the conversion arithmetic directly.
- If the network call fails for any reason (no wifi, API down, timeout),
  every function here fails SAFE: it falls back to the same synthetic
  weather generation used elsewhere, and tells the caller it did so.
  A live demo should never hard-crash because a conference wifi is bad.
- load_ratio and voltage_dev are NOT available from any public API —
  those remain synthetic regardless of weather source. Only temp/wind
  become real here — and wind is always in m/s by the time it leaves
  this module, regardless of source (live, cached, or synthetic
  fallback), so downstream code never needs to know or care which one
  it got.
"""
import time
import numpy as np

try:
    import requests
    _HAS_REQUESTS = True
except ImportError:
    _HAS_REQUESTS = False

# Representative city coordinates for each region (lat, lon).
REGION_COORDS = {
    "Madinah": (24.47, 39.61),
    "Riyadh": (24.71, 46.68),
    "Eastern": (26.42, 50.09),        # Dammam
    "Tabuk": (28.38, 36.57),
    "Najran": (17.49, 44.13),
    "Al-Baha": (20.01, 41.47),
    "Asir": (18.22, 42.51),            # Abha
    "Northern_Borders": (30.98, 41.03),  # Arar
    "Hail": (27.52, 41.69),
    "Al-Jouf": (29.97, 40.21),          # Sakaka
    "Jazan": (16.89, 42.57),
    "Makkah": (21.39, 39.86),
    "Qassim": (26.33, 43.97),           # Buraydah
}

_CACHE = {}          # region -> (timestamp, {"temp":.., "wind":..})
_CACHE_TTL_SECONDS = 300  # don't hit the API more than once per 5 min per region


def fetch_live_weather(region: str, timeout=4):
    """Returns {"temp": float °C, "wind": float m/s, "source": "live"} on
    success, or {"temp": .., "wind": .., "source": "fallback_synthetic"} if
    anything goes wrong (no internet, API error, region not found, etc.)
    Never raises — always returns a usable reading."""
    now = time.time()
    cached = _CACHE.get(region)
    if cached and (now - cached[0] < _CACHE_TTL_SECONDS):
        return {**cached[1], "source": "live_cached"}

    if not _HAS_REQUESTS or region not in REGION_COORDS:
        return _fallback(region)

    lat, lon = REGION_COORDS[region]
    try:
        resp = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={"latitude": lat, "longitude": lon, "current_weather": "true"},
            timeout=timeout,
        )
        resp.raise_for_status()
        data = resp.json()["current_weather"]
        # BUG FIX (per external review): Open-Meteo's default windspeed
        # unit is km/h, but every downstream consumer (ieee738.py's
        # convective-cooling equations, in particular) expects m/s —
        # the same units synthetic wind data has always used (see
        # model.py's rng.gamma(2, 3), intended as m/s). Converting here,
        # at the single point live data enters the system, keeps every
        # downstream module's units-in-m/s assumption actually true
        # regardless of data source, rather than patching every call site.
        wind_kmh = float(data["windspeed"])
        wind_ms = wind_kmh / 3.6
        reading = {"temp": round(float(data["temperature"]), 1),
                   "wind": round(wind_ms, 1)}
        _CACHE[region] = (now, reading)
        return {**reading, "source": "live"}
    except Exception as e:  # network down, timeout, bad response, etc.
        return _fallback(region, error=str(e))


def _fallback(region, error=None):
    rng = np.random.default_rng()
    reading = {
        "temp": round(float(rng.normal(32, 8)), 1),
        "wind": round(float(rng.gamma(2, 3)), 1),
    }
    result = {**reading, "source": "fallback_synthetic"}
    if error:
        result["error"] = error
    return result
