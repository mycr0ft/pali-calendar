# pali-calendar

Sri Lankan Buddhist lunisolar calendar with Pali naming: computes the four
uposatha days of each lunation (new moon, both 8th-day quarter moons, and
the full-moon poya) entirely from astronomical first principles, then
labels them with the traditional Pali month names and the Sri Lankan
Buddhist Era year count. Works for any observance site — Colombo for the
Sri Lankan baseline, or a US centre that keeps its own local days.

Validated against the official Sri Lankan Gazette poya lists: 25/25 full
moon poyas of 2025 and 2026 match exactly in date AND month name,
including the 2026 Ādika Jeṭṭha intercalary month (the Gazette's
"Adhi Poson", May 30 2026) and the BE 2569→2570 roll at the Vesākha poya
of 2026-05-01.

Astronomy is by PyEphem 4.x — the same library as the standalone
moon-phase CLI at github.com/mycr0ft/moon.

## Usage

    pali-calendar --list-sites
    pali-calendar 2026                            # Colombo baseline
    pali-calendar 2026 --site birmingham --rule phase
    pali-calendar 2026 --site denver --format ics
    pali-calendar 2026 --site charlotte --format json

Library API:

    from pali_calendar import astro, events_for_year, buddhist_era, table
    lunations, uposathas = events_for_year(
        2026, astro.SITES["birmingham"], rule="phase")

## Localization

The tithi and the four phase instants are geocentric, so they are the same
everywhere; a place only determines which CIVIL DATE carries the
observance. Two policies are provided:

| rule | how the civil date is chosen |
|---|---|
| `dusk` (default) | the last local civil date whose sunset at the site falls inside the target tithi — the Sri Lankan rule, applied with the local sunset. At Colombo this is the Gazette-validated rule. |
| `phase` | the local civil date containing the astronomical phase instant: full moon for the poya, first/last quarter for the 8th days, new moon for amavasya. This is how US almanacs and most Western sitting groups read the moon. |

Because a US sunset falls roughly 12 hours after Colombo's, `dusk` usually
places a poya one civil day *before* the Sri Lankan listing, while
`phase` usually agrees with it. They disagree with each other on 8–10 of
the 12 poyas in a year, so a community has to pick one and keep it.

Registered sites (`astro.SITES`): `colombo`, `birmingham` (America/Chicago),
`charlotte` (America/New_York), `denver` (America/Denver).

More sites, without touching the code:

    ~/.config/pali-calendar/sites.json     # or $PALI_SITES
    {"tallahassee": {"label": "Tallahassee, Florida",
                     "lat": 30.4383, "lon": -84.2807,
                     "tz": "America/New_York"}}

or ad hoc on the command line:

    pali-calendar 2026 --lat 33.5186 --lon -86.8104 \
                       --tz America/Chicago --label "Birmingham vihara"

A third option, for groups that want to stay in step with the mother
country, is simply to use the Colombo dates everywhere (`--site colombo`).

### 2026 poya comparison

`tools/compare_sites.py 2026` prints the full grid. Summary: of 78
site-rule cells, 26 differ from Colombo; `dusk` vs `phase` disagree on
8 poyas at Birmingham and Denver, 10 at Charlotte. Two 2026 rows illustrate
the split:

    month      colombo     bham dusk   bham phase
    Phussa     2026-01-03  2026-01-02  2026-01-03
    Vesākha    2026-05-01  2026-04-30  2026-05-01

## Generating calendars

    python tools/build_calendars.py out     # .ics + text for 2026–2027
    python tools/validate_ics.py            # parse them back and compare

`build_calendars.py` writes `out/pali-<year>-<site>-<rule>.ics` for
Birmingham, Charlotte and Denver, plus a text year for Birmingham.
`validate_ics.py` re-parses every file with the `icalendar` library and
checks the event dates against the engine — currently 12/12 files, 50
events (2026) and 49 (2027) each, all matching.

## Conventions

- **Amanta lunations** (new moon to new moon). A lunation is named by the
  sidereal rasi (Lahiri ayanamsha) the sun occupies at the *opening* new
  moon — the rule the official lists actually follow; the moon need not sit
  in the eponymous nakshatra at the full-moon instant.

- **Adhikamasa.** A lunation in which the sun makes no sidereal rasi
  ingress takes the following month's name, prefixed "Ādika".

- **Poya civil date = observation at dusk.** Each uposatha falls on the
  last local civil date whose sunset lies within the target tithi
  (elongation step of 12°; tithi 14 = full). A compressed tithi
  (present at no sunset; cf. 2027-05-06) is observed on the date
  containing it.

- **Buddhist Era.** BE = CE + 543, rolling to +544 at the Vesākha poya —
  the Sri Lankan convention (the 2026 desk calendar prints
  "BE 2569 – 2570"). Vesākha, not January 1, is the BE new year.

- **Vassa.** From the day after the Āsāḷha poya through the Assayuja
  poya (pavāraṇā); both are tagged in the table output. Under `phase` the
  vassa boundary moves with the local poya dates, as it should.

## Validation

`tests_gazette.py` compares computed poyas against the official corpus
(Gazette Extraordinary 2025-05-27 eOG 05-0185; 2026 desk calendar
"BE 2569 – 2570" from gazette.lk / moha.gov.lk):

    25/25 official poya dates+names match.

KNOWN_DEVIATIONS in calendar.py is currently empty: with PyEphem the dusk
rule reproduces every official date, including Duruthu 2026-01-03.

## Pali month names

    Citta Vesākha Jeṭṭha Āsāḷha Sāvaṇa Poṭṭhapāda
    Assayuja Kattika Māgasira Phussa Māgha Phagguṇa

(Ādika X = intercalary copy of X, placed before it.)

## License

MPL-2.0
