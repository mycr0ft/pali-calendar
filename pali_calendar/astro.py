"""Astronomy backend for the Pali calendar.

Built on PyEphem 4.x, the same library as github.com/mycr0ft/moon (the
standalone moon-phase CLI this calendar extends).

All civil-date decisions are made in Sri Lanka Time (UTC+5:30), with
sunrise/sunset computed geometrically (no refraction) for Colombo.

Tithi: the number of full 12-degree elongation steps the moon is east
of the sun (0 = new, 14 = full, 29 = last day of the dark half),
computed from apparent geocentric ecliptic longitudes.  PyEphem's
builtin previous_/next_ functions locate the four phase instants.
"""
import math
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import ephem

SL_TZ = ZoneInfo("Asia/Colombo")
UTC = timezone.utc

DEG = 180.0 / math.pi

COLOMBO_LAT = "6.9271"
COLOMBO_LON = "79.8612"

# Lahiri (chitrapaksha) ayanamsha: 23.853107 deg at J2000,
# precession rate about 50.29 arcsec per year.  Adequate to
# arc-minute accuracy over 2000-2050.
LAHIRI_J2000 = 23.853107
LAHIRI_RATE = 50.290966 / 3600.0  # degrees per mean year
EPOCH_J2000 = datetime(2000, 1, 1, 12, tzinfo=UTC)


def _to_utc(dt):
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _ephem_date(dt):
    return ephem.Date(_to_utc(dt).strftime("%Y/%m/%d %H:%M:%S"))


def _from_ephem(ed):
    return ed.datetime().replace(tzinfo=UTC)


def _colombo_observer():
    obs = ephem.Observer()
    obs.lat = COLOMBO_LAT
    obs.lon = COLOMBO_LON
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


def sunrise_sunset(day):
    """(sunrise, sunset) as aware UTC datetimes for a Sri Lanka civil date
    (datetime.date or datetime).  Geometric, no refraction."""
    from datetime import date as _date
    if isinstance(day, _date) and not isinstance(day, datetime):
        local0 = datetime(day.year, day.month, day.day, tzinfo=SL_TZ)
    else:
        local0 = day.astimezone(SL_TZ).replace(hour=0, minute=0,
                                               second=0, microsecond=0)
    obs = _colombo_observer()
    obs.date = ephem.Date((local0 - timedelta(hours=5, minutes=30))
                          .strftime("%Y/%m/%d %H:%M:%S"))  # UTC midnight
    sun = ephem.Sun()
    rise = _from_ephem(obs.next_rising(sun))
    sett = _from_ephem(obs.next_setting(sun))
    return rise, sett


def tithi_at_sunset(day):
    """(tithi index, sunset UTC) for Colombo sunset on a civil date."""
    _, sett = sunrise_sunset(day)
    return tithi(sett), sett


def format_slt(dt):
    """'2026-01-14 03:27 SLST' style string for a datetime."""
    return _to_utc(dt).astimezone(SL_TZ).strftime("%Y-%m-%d %H:%M SLST")
