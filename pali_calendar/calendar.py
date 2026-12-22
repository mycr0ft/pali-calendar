"""Lunisolar calendar engine with Pali naming, localized by site.

Conventions implemented and validated against the official Sri Lankan
Gazette poya lists for 2025–2026 (see tests_gazette.py and README):

- Amanta lunations (new moon to new moon), named by the sidereal rasi
  (Lahiri ayanamsha) the sun occupies at the opening new moon — the rule
  the official lists actually follow.
- Adhikamasa: a lunation in which the sun makes no sidereal rasi ingress
  is Adika; it takes the name of the following lunation and precedes it.
  (2026: "Adika Jettha" = the Gazette's "Adhi Poson", May 30.)
- Buddhist era: BE = CE + 543, rolling to +544 at the Vesakha poya
  (Sri Lankan convention; the 2026 desk calendar prints "BE 2569-2570").
- Vassa: from the day after the Asalha poya through the Assayuja poya.

Localization.  The tithi and the four phase instants are geocentric, so
they are identical everywhere; what varies is which CIVIL DATE gets the
observance.  Two policies are provided:

  rule="dusk" (default)  the last local civil date whose sunset at the
      site falls within the target tithi.  This is the Sri Lankan rule
      (at Colombo it reproduces all 25 Gazette poyas of 2025–2026,
      including Duruthu 2026-01-03) applied with the site's own sunset.
      Because US sunsets fall ~12 h after Colombo's, this usually places
      a poya one civil day earlier than the Sri Lankan listing.

  rule="phase"  the local civil date containing the astronomical phase
      instant (full moon for poya, first/last quarter for the 8th days,
      new moon for amavasya).  This is how most US almanacs and many
      Western sitting groups read the moon.

An observance site is an astro.Site (astro.SITES: colombo, birmingham,
charlotte, denver).  The default site is Colombo, the Sri Lankan
baseline.

Astronomy via PyEphem (pali_calendar.astro), the same library as
github.com/mycr0ft/moon.
"""
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from functools import lru_cache
from typing import Optional

from . import astro, names

# Official Gazette dates the dusk rule does not reproduce.  Empty as of
# the PyEphem backend: the rule reproduces all 25 official poyas of
# 2025–2026 exactly, including Duruthu 2026-01-03.
KNOWN_DEVIATIONS = {}

RULES = ("dusk", "phase")


@dataclass
class Lunation:
    name: str                  # Pali month name, "Ādika <name>" if intercalary
    adika: bool
    new_moon_utc: datetime
    full_moon_utc: datetime
    closing_new_moon_utc: datetime  # amavasya ending the lunation
    poya_date: Optional[date] = None  # civil date of the full-moon uposatha
    rasi_in: int = -1
    rasi_out: int = -1


@dataclass
class Uposatha:
    date: date                 # local civil date at the observance site
    month: str                 # Pali month name of the enclosing lunation
    kind: str                  # text from names.UPOSATHA_TITHIS
    tithi: int

    @property
    def glyph(self):
        """Unicode moon glyph, US almanac reading (filled = new moon)."""
        return names.glyph(self.tithi)

    @property
    def phase(self):
        return names.phase_name(self.tithi)

    @property
    def lunar_day(self):
        """(pakkha, day) 1-15 within the paksa."""
        return names.lunar_day(self.tithi)



def _sid(longitude, dt):
    return (longitude - astro.ayanamsha(dt)) % 360.0


# Sidereal rasi index (0 = Mesha/Aries) of the new moon that opens the
# lunation -> Pali month name.  This is the naming rule the official
# Sri Lankan lists actually follow (the moon need not sit in the eponymous
# nakshatra at the full-moon instant).
RASI_TO_MONTH = {
    0: "Vesākha",
    1: "Jeṭṭha",
    2: "Āsāḷha",
    3: "Sāvaṇa",
    4: "Poṭṭhapāda",
    5: "Assayuja",
    6: "Kattika",
    7: "Māgasira",
    8: "Phussa",
    9: "Māgha",
    10: "Phagguṇa",
    11: "Citta",
}


def _month_name(new_moon_dt):
    return RASI_TO_MONTH[_rasi(new_moon_dt)]


def _rasi(dt):
    sl, _, _ = astro.ecliptic_longitudes(dt)
    return int(_sid(sl, dt) // 30.0)


def _dusk_tithis(start_date, end_date, site=astro.DEFAULT_SITE):
    """{civil date: tithi at the site's sunset} over the inclusive range."""
    out = {}
    d = start_date
    while d <= end_date:
        th, _ = astro.tithi_at_sunset(d, site)
        out[d] = th
        d += timedelta(days=1)
    return out


def _uposatha_dates(dusk):
    """[(date, tithi)] uposatha observances from the dusk-tithi series.

    An observance is the LAST date whose sunset at the observance site
    falls within the target tithi.  A tithi skipped at dusk (compressed
    tithi spanning no sunset) is observed on the date containing it, i.e.
    the following date.
    """
    targets = names.UPOSATHA_TITHIS
    dates = sorted(dusk)
    out = []
    for i in range(len(dates) - 1):
        d, nd = dates[i], dates[i + 1]
        th, nxt = dusk[d], dusk[nd]
        skip = (nxt - th) % 30
        if th in targets and nxt != th:
            out.append((d, th))
        elif 1 < skip <= 3:
            for k in range(1, skip):
                skipped = (th + k) % 30
                if skipped in targets:
                    out.append((nd, skipped))
    return out


def _enclosing_lunation(d, lunations, site=astro.DEFAULT_SITE):
    for l in lunations:
        lo = l.new_moon_utc.astimezone(site.tz).date()
        hi = l.closing_new_moon_utc.astimezone(site.tz).date()
        if lo <= d <= hi:
            return l
    return None


def _lunations_for_year(ce_year, site=astro.DEFAULT_SITE):
    """Lunations (astronomy + Pali names + adhikamasa) around ce_year."""
    tstart = datetime(ce_year - 1, 10, 1, tzinfo=astro.UTC)
    tend = datetime(ce_year + 1, 2, 20, tzinfo=astro.UTC)
    ev = astro.moon_phase_events(tstart, tend)
    news = [t for t, p in ev if p == 0]
    fulls = [t for t, p in ev if p == 2]

    lunations = []
    for f in fulls:
        prevs = [n for n in news if n < f]
        nexts = [n for n in news if n > f]
        if not prevs or not nexts:
            continue  # enclosing new moons outside the search window
        prev_nm = max(prevs)
        next_nm = min(nexts)
        lunations.append(Lunation(
            name=_month_name(prev_nm), adika=False,
            new_moon_utc=prev_nm,
            full_moon_utc=f,
            closing_new_moon_utc=next_nm,
            rasi_in=_rasi(prev_nm), rasi_out=_rasi(next_nm)))

    for i, lun in enumerate(lunations[:-1]):
        if lun.rasi_in == lun.rasi_out:
            nxt = lunations[i + 1]
            lun.adika = True
            lun.name = "Ādika " + nxt.name.replace("Ādika ", "")
    return lunations


def _compute(ce_year, site, rule):
    lunations = _lunations_for_year(ce_year, site)

    if rule == "phase":
        for l in lunations:
            l.poya_date = site.local_date(l.full_moon_utc)
        ups = []
        for l in lunations:
            q_wax = astro.next_phase(l.new_moon_utc, 1)   # first quarter
            q_wan = astro.next_phase(l.full_moon_utc, 3)  # last quarter
            for dt, th in ((q_wax, 7), (l.full_moon_utc, 14),
                           (q_wan, 22), (l.closing_new_moon_utc, 29)):
                ups.append(Uposatha(date=site.local_date(dt), month=l.name,
                                    kind=names.UPOSATHA_TITHIS[th], tithi=th))
    else:  # dusk
        tstart = datetime(ce_year - 1, 10, 1, tzinfo=astro.UTC)
        tend = datetime(ce_year + 1, 2, 20, tzinfo=astro.UTC)
        dusk = _dusk_tithis(tstart.astimezone(site.tz).date() - timedelta(days=2),
                            tend.astimezone(site.tz).date() + timedelta(days=2),
                            site)
        obs = _uposatha_dates(dusk)
        full_obs = [d for d, th in obs if th == 14]
        for l in lunations:
            lo = l.new_moon_utc.astimezone(site.tz).date()
            hi = l.closing_new_moon_utc.astimezone(site.tz).date()
            poya = max((d for d in full_obs if lo <= d <= hi), default=None)
            if poya is None:  # defensive; _uposatha_dates handles ksaya
                poya = l.full_moon_utc.astimezone(site.tz).date()
            l.poya_date = poya
        ups = []
        for d, th in obs:
            lun = _enclosing_lunation(d, lunations, site)
            if lun is not None:
                ups.append(Uposatha(date=d, month=lun.name,
                                    kind=names.UPOSATHA_TITHIS[th], tithi=th))

    lunations = [l for l in lunations if l.poya_date.year == ce_year]
    ups = sorted([u for u in ups if u.date.year == ce_year],
                 key=lambda u: u.date)
    return lunations, ups


@lru_cache(maxsize=64)
def _cached(ce_year, site_key, rule):
    return _compute(ce_year, astro.SITES[site_key], rule)


def events_for_year(ce_year, site=astro.DEFAULT_SITE, rule="dusk"):
    """(lunations, uposathas) whose poya/uposatha dates fall in ce_year.

    Civil dates are those of `site` (default Colombo, the Sri Lankan
    baseline); the astronomical instants are geocentric and identical
    everywhere.  `rule` is "dusk" (Gazette-validated sun-at-sunset rule,
    localized) or "phase" (local civil date of the phase instant).
    """
    if rule not in RULES:
        raise ValueError("rule must be one of %s, not %r" % (RULES, rule))
    if astro.SITES.get(site.key) == site:
        return _cached(ce_year, site.key, rule)
    return _compute(ce_year, site, rule)


def buddhist_era(d, site=astro.DEFAULT_SITE, rule="dusk"):
    """Sri Lankan BE for a civil date: CE+543, +544 from the Vesakha poya."""
    y = d.year
    luns, _ = events_for_year(y, site, rule)
    vesak = next(l for l in luns if l.name == "Vesākha")
    return y + 544 if d >= vesak.poya_date else y + 543




def _uposatha_payload(u):
    return {"date": u.date.isoformat(), "weekday": u.date.strftime("%a"),
            "month": u.month,            "kind": u.kind, "tithi": u.tithi, "tithi_number": u.tithi + 1,
            "phase": u.phase, "glyph": u.glyph}


def day_report(d, site=astro.DEFAULT_SITE, rule="dusk"):
    """Both calendars for one civil date: Gregorian, Pali, uposatha context."""
    # A civil date near a year boundary belongs to lunations and uposathas
    # listed under the neighbouring year, so widen the window at the edges
    # only: that keeps the common case at one year of ephemeris work.
    years = [d.year]
    if d.month == 1:
        years.insert(0, d.year - 1)
    if d.month == 12:
        years.append(d.year + 1)
    luns, ups = [], []
    for y in years:
        l2, u2 = events_for_year(y, site, rule)
        luns += l2
        ups += u2
    lun = _enclosing_lunation(d, luns, site)
    if lun is None:
        raise SystemExit("no lunation encloses %s at %s" % (d, site.label))
    later_candidates = sorted(ups, key=lambda u: u.date)

    tithi, sunset = astro.tithi_at_sunset(d, site)
    pakkha, lday = names.lunar_day(tithi)
    today_up = next((u for u in ups if u.date == d), None)
    nxt = next((u for u in later_candidates if u.date > d), None)
    rom, script = names.SINHALA_MONTHS.get(lun.name.replace("Ādika ", ""),
                                           ("", ""))
    start = lun.new_moon_utc.astimezone(site.tz).date()
    end = lun.closing_new_moon_utc.astimezone(site.tz).date()
    return {
        "gregorian": d.isoformat(),
        "weekday": d.strftime("%A"),
        "long_date": "%s, %d %s %d" % (d.strftime("%A"), d.day,
                                       d.strftime("%B"), d.year),
        "site": site.key, "site_label": site.label,
        "timezone": str(site.tz),
        "pali_month": lun.name,
        "pali_month_sinhala": rom,
        "pali_month_script": script,
        "adika": lun.adika,
        "pakkha": pakkha,
        "lunar_day": lday,
        "tithi": tithi,
        "tithi_number": tithi + 1,
        "phase": names.phase_name(tithi),
        "lunar_day_name": "%s %d" % (pakkha, lday),
        "lunation_start": start.isoformat(),
        "lunation_end": end.isoformat(),
        "poya_date": lun.poya_date.isoformat() if lun.poya_date else None,
        "buddhist_era": buddhist_era(d, site, rule),
        "uposatha_today": _uposatha_payload(today_up) if today_up else None,
        "next_uposatha": _uposatha_payload(nxt) if nxt else None,
        "rule": rule,
        "sunset_utc": sunset.isoformat(),
    }


def _moon_line(rep, waxing):
    """Phase for the reader: today's phase, else the next one to come."""
    if rep["phase"]:
        return rep["phase"]
    nxt = rep["next_uposatha"]
    side = "waxing" if waxing else "waning"
    if not nxt:
        return side
    days = (date.fromisoformat(nxt["date"])
            - date.fromisoformat(rep["gregorian"])).days
    if days <= 1:
        return "%s, %s tomorrow" % (side, nxt["phase"])
    return "%s, %s in %d days" % (side, nxt["phase"], days)


def _human(iso):
    """2026-12-08 becomes 8 Dec 2026; ISO input, readable output."""
    d = date.fromisoformat(iso)
    return "%d %s %d" % (d.day, d.strftime("%b"), d.year)


def _when(d, today):
    days = (d - today).days
    return {0: "today", 1: "tomorrow", 2: "in 2 days"}.get(days,
                                                            "in %d days" % days)


def format_day(rep):
    """The text a person reads: both calendars, one line each."""
    waxing = rep["pakkha"] == "sukka"
    rows = [
        ("Gregorian", rep["long_date"]),
        ("Pali", "%s (%s), %s %d (tithi %d of 30)"
                 % (rep["pali_month"], rep["pali_month_sinhala"],
                    "waxing" if waxing else "waning",
                    rep["lunar_day"], rep["tithi_number"])),
        ("Moon", _moon_line(rep, waxing)),
        ("Lunation", "%s to %s, poya %s"
                     % (_human(rep["lunation_start"]),
                        _human(rep["lunation_end"]),
                        _human(rep["poya_date"]) if rep["poya_date"] else "")),
        ("Buddhist era", str(rep["buddhist_era"])),
    ]
    rows = [(k, v.strip().rstrip(",")) for k, v in rows]
    up_today = rep["uposatha_today"]
    if up_today:
        tag = ("%s poya" % up_today["month"] if up_today["tithi"] == 14
               else up_today["month"])
        rows.insert(1, ("Uposatha today", "%s %s, %s"
                        % (up_today["glyph"], up_today["kind"], tag)))
    nxt = rep["next_uposatha"]
    if nxt:
        nd = date.fromisoformat(nxt["date"])
        rel = _when(nd, date.fromisoformat(rep["gregorian"]))
        rows.append(("Next uposatha", "%s (%s): %s %s"
                     % (nd.strftime("%a %d %b %Y"), rel, nxt["glyph"],
                        nxt["kind"])))
    width = max(len(k) for k, _ in rows)
    head = "%s, %s (site %s, %s, rule %s)" % (
        rep["site_label"], rep["gregorian"], rep["site"], rep["timezone"],
        rep["rule"])
    return "\n".join([head, ""] + ["%-*s  %s" % (width, k, v)
                                    for k, v in rows])



def table(ce_year, site=astro.DEFAULT_SITE, rule="dusk"):
    luns, ups = events_for_year(ce_year, site, rule)
    by_date = {l.poya_date: l for l in luns}
    vesak = next((l for l in luns if l.name == "Vesākha"), None)
    asalha = next((l for l in luns if l.name == "Āsāḷha"), None)
    assayuja = next((l for l in luns if l.name == "Assayuja"), None)
    rows = []
    for u in ups:
        be = buddhist_era(u.date, site, rule)
        tag = ""
        lun = by_date.get(u.date)
        if lun is not None:
            if vesak and u.date == vesak.poya_date:
                tag = "  [Vesākha pūjā, BE %d begins]" % be
            elif asalha and u.date == asalha.poya_date:
                tag = "  [vassa begins %s]" % (
                    (asalha.poya_date + timedelta(days=1)).isoformat())
            elif assayuja and u.date == assayuja.poya_date:
                tag = "  [pavāraṇā, end of vassa]"
            tag = " <- %s poya" % lun.name + tag
        rows.append("%s %s  %-9s  %-38s  BE %d%s" % (
            u.glyph, u.date.isoformat(), u.date.strftime("%a"), u.kind, be, tag))
    return rows
