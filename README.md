# pali-calendar

Sri Lankan Buddhist lunisolar calendar with Pali naming: computes the four
uposatha days of each lunation (new moon, both 8th-day quarter moons, and
the full-moon poya) entirely from astronomical first principles, then
labels them with the traditional Pali month names and the Sri Lankan
Buddhist Era year count.

Validated against the official Sri Lankan Gazette poya lists: 25/25 full
moon poyas of 2025 and 2026 match exactly in date AND month name,
including the 2026 Ādika Jeṭṭha intercalary month (the Gazette's
"Adhi Poson", May 30 2026) and the BE 2569→2570 roll at the Vesākha poya
of 2026-05-01.

Astronomy is by PyEphem 4.x — the same library as the standalone
moon-phase CLI at github.com/mycr0ft/moon.

## Usage

    pali-calendar 2026                # text table
    pali-calendar 2026 --format json
    pali-calendar 2026 --format ics   # importable into calendar apps

Library API:

    from pali_calendar import events_for_year, buddhist_era, table
    lunations, uposathas = events_for_year(2026)

## Conventions

- **Amanta lunations** (new moon to new moon). A lunation is named by the
  sidereal rasi (Lahiri ayanamsha) the sun occupies at the *opening* new
  moon — the rule the official lists actually follow; the moon need not sit
  in the eponymous nakshatra at the full-moon instant.

- **Adhikamasa.** A lunation in which the sun makes no sidereal rasi
  ingress takes the following month's name, prefixed "Ādika".

- **Poya civil date = observation at dusk.** Each uposatha falls on the
  last Sri Lanka civil date whose Colombo sunset lies within the target
  tithi (elongation step of 12°; tithi 14 = full). A compressed tithi
  (present at no sunset; cf. 2027-05-06) is observed on the date
  containing it.

- **Buddhist Era.** BE = CE + 543, rolling to +544 at the Vesākha poya —
  the Sri Lankan convention (the 2026 desk calendar prints
  "BE 2569 – 2570"). Vesākha, not January 1, is the BE new year.

- **Vassa.** From the day after the Āsāḷha poya through the Assayuja
  poya (pavāraṇā); both are tagged in the table output.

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
