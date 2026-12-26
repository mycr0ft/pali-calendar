"""Astronomy backend for the Pali calendar.

Built on PyEphem 4.x, the same library as github.com/mycr0ft/moon (the
standalone moon-phase CLI this calendar extends).

The tithi and the four phase instants are geocentric and therefore
location-independent.  What varies by place is the CIVIL DATE: the poya
rule keys on the local sunset, so each observance site needs its own
observer (latitude, longitude, time zone).  `Site` bundles those three
and `SITES` holds the registered profiles — Colombo for the Sri Lankan
baseline, plus the US centres.

Tithi: the number of full 12-degree elongation steps the moon is east
of the sun (0 = new, 14 = full, 29 = last day of the dark half),
computed from apparent geocentric ecliptic longitudes.
"""
import math
from dataclasses import dataclass
from datetime import date as _date
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import ephem

UTC = timezone.utc
DEG = 180.0 / math.pi


@dataclass(frozen=True)
class Site:
    """An observance location: where the sun sets, and in which civil day."""
    key: str          # CLI handle, e.g. "birmingham"
    label: str        # human label
    lat: str          # degrees, north positive
    lon: str          # degrees, east positive
    tz: ZoneInfo

    def local_date(self, dt):
        return dt.astimezone(self.tz).date()

    def local_str(self, dt, fmt="%Y-%m-%d %H:%M %Z"):
        return dt.astimezone(self.tz).strftime(fmt)


SITES = {
    "colombo": Site("colombo", "Colombo, Sri Lanka",
                    "6.9271", "79.8612", ZoneInfo("Asia/Colombo")),
    "birmingham": Site("birmingham", "Birmingham, Alabama",
                       "33.5186", "-86.8104", ZoneInfo("America/Chicago")),
    "charlotte": Site("charlotte", "Charlotte, North Carolina",
                      "35.2271", "-80.8431", ZoneInfo("America/New_York")),
    "denver": Site("denver", "Denver, Colorado",
                   "39.7392", "-104.9903", ZoneInfo("America/Denver")),
}


def _load_user_sites():
    """Merge extra sites from $PALI_SITES or ~/.config/pali-calendar/sites.json.

    Format: {"key": {"label": "...", "lat": 33.5, "lon": -86.8,
                     "tz": "America/Chicago"}, ...}
    """
    import json
    import os
    import sys
    path = os.environ.get("PALI_SITES") or os.path.expanduser(
        "~/.config/pali-calendar/sites.json")
    if not os.path.exists(path):
        return
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        for key, rec in data.items():
            SITES[key] = Site(key, rec.get("label", key),
                              str(rec["lat"]), str(rec["lon"]),
                              ZoneInfo(rec["tz"]))
    except Exception as exc:  # a broken config must not break the calendar
        print("pali-calendar: ignoring %s (%s)" % (path, exc), file=sys.stderr)


_load_user_sites()

DEFAULT_SITE = SITES["colombo"]

# Backwards-compatible aliases for the Sri Lankan baseline.
SL_TZ = DEFAULT_SITE.tz
COLOMBO_LAT = DEFAULT_SITE.lat
COLOMBO_LON = DEFAULT_SITE.lon

# Lahiri (chitrapaksha) ayanamsha: 23.853107 deg at J2000,
# precession rate about 50.29 arcsec per year.  Adequate to
# arc-minute accuracy over 2000-2050.
LAHIRI_J2000 = 23.853107
LAHIRI_RATE = 50.290966 / 3600.0  # degrees per mean year
EPOCH_J2000 = datetime(2000, 1, 1, 12, tzinfo=UTC)


def get_site(key):
    """Site by key; a Site already in hand passes straight through.

    Callers that default to `astro.DEFAULT_SITE` hold the object, not its
    key, so both forms have to resolve.
    """
    if isinstance(key, Site):
        return key
    try:
        return SITES[key]
    except KeyError:
        raise KeyError("unknown site %r; known: %s"
                       % (key, ", ".join(sorted(SITES)))) from None


def _to_utc(dt):
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _ephem_date(dt):
    return ephem.Date(_to_utc(dt).strftime("%Y/%m/%d %H:%M:%S"))


def _from_ephem(ed):
    return ed.datetime().replace(tzinfo=UTC)


def _observer(site):
    obs = ephem.Observer()
    obs.lat = site.lat
    obs.lon = site.lon
    obs.elevation = 0
    obs.pressure = 0.0  # geometric rise/set, no refraction
    return obs


def ayanamsha(dt):
    """Lahiri ayanamsha in degrees at a datetime."""
    years = (_to_utc(dt) - EPOCH_J2000).total_seconds() / 31557600.0
    return LAHIRI_J2000 + LAHIRI_RATE * years


def ecliptic_longitudes(dt):
    """Apparent geocentric ecliptic longitude, tropical of date, in degrees:
    (sun, moon, elongation in [0, 360)).
    """
    d = _ephem_date(dt)
    sun_lon = float(ephem.Ecliptic(ephem.Sun(d)).lon) * DEG % 360.0
    moon_lon = float(ephem.Ecliptic(ephem.Moon(d)).lon) * DEG % 360.0
    return sun_lon, moon_lon, (moon_lon - sun_lon) % 360.0


def tithi(dt):
    """Lunar day index 0..29 at a datetime (0 = new, 14 = full)."""
    return int(ecliptic_longitudes(dt)[2] // 12.0)


_PHASE_NEXT = {
    0: ephem.next_new_moon,
    1: ephem.next_first_quarter_moon,
    2: ephem.next_full_moon,
    3: ephem.next_last_quarter_moon,
}


def next_phase(dt, phase):
    """UTC datetime of the next phase (0 new, 1 first q, 2 full, 3 last q)."""
    return _from_ephem(_PHASE_NEXT[phase](_ephem_date(dt)))


def prev_phase(dt, phase):
    """UTC datetime of the previous phase."""
    prev = {
        0: ephem.previous_new_moon,
        1: ephem.previous_first_quarter_moon,
        2: ephem.previous_full_moon,
        3: ephem.previous_last_quarter_moon,
    }[phase]
    return _from_ephem(prev(_ephem_date(dt)))


def moon_phase_events(start_dt, end_dt):
    """[(utc_datetime, phase)] for phases 0..3 with
    start_dt <= t < end_dt, sorted by time."""
    start, end = _to_utc(start_dt), _to_utc(end_dt)
    events = []
    for phase, nxt in _PHASE_NEXT.items():
        t = _from_ephem(nxt(_ephem_date(start - timedelta(days=30))))
        while t < end:
            if t >= start:
                events.append((t, phase))
            t = _from_ephem(nxt(_ephem_date(t + timedelta(hours=1))))
    events.sort()
    return events


def sunrise_sunset(day, site=DEFAULT_SITE):
    """(sunrise, sunset) as aware UTC datetimes for a civil date at a site.
    Geometric, no refraction; DST handled by the site's zoneinfo."""
    if isinstance(day, datetime):
        local0 = day.astimezone(site.tz).replace(
            hour=0, minute=0, second=0, microsecond=0)
    elif isinstance(day, _date):
        local0 = datetime(day.year, day.month, day.day, tzinfo=site.tz)
    else:
        raise TypeError("day must be date or datetime, not %r" % (day,))
    stamp = ephem.Date(local0.astimezone(UTC).strftime("%Y/%m/%d %H:%M:%S"))
    obs = _observer(site)
    obs.date = stamp
    rise = _from_ephem(obs.next_rising(ephem.Sun()))
    obs2 = _observer(site)
    obs2.date = stamp
    sett = _from_ephem(obs2.next_setting(ephem.Sun()))
    return rise, sett


def tithi_at_sunset(day, site=DEFAULT_SITE):
    """(tithi index, sunset UTC) at a site's sunset on a civil date."""
    _, sett = sunrise_sunset(day, site)
    return tithi(sett), sett


def format_slt(dt):
    """'2026-01-14 03:27 SLST' style string for a datetime."""
    return _to_utc(dt).astimezone(SL_TZ).strftime("%Y-%m-%d %H:%M SLST")
