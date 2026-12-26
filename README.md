# pali-calendar

A Sri Lankan Buddhist lunisolar calendar with Pali naming. It computes the
four uposatha days of each lunar month (the two eighth days, the full
moon, and the new moon) from astronomical first principles, names the
months in Pali, and counts the years in the Sri Lankan Buddhist Era. It
works at any observance site: Colombo for the Sri Lankan baseline, or an
American centre that keeps its own local days.

How the dates are derived, in full, is in
[CALENDAR_CALCULATIONS.md](CALENDAR_CALCULATIONS.md).

## Who this is for

For members of the Sri Lankan diaspora, the poya calendar is inherited.
The dates printed in Colombo are the dates the community keeps, and a
calendar that agrees with that list is doing its job.

For those of us with no familial tie to Sri Lanka (some communities in
the US call themselves sutta-vedanns), the inheritance is not available.
What is available is the tradition's own method and the sky over the
place where we actually sit. Two things have to be right: the Pali month
names, so an observance is identifiable as Vesākha and not "the May full
moon", and a Vesak fixed by rule rather than by almanac convenience.

These are not in conflict. The Sri Lankan list is itself the output of a
rule: name the lunar month by the sun's sidereal position, and put the
observance on the day the moon is full at dusk. Apply that rule at your
own longitude and you get your own dates.

## What it computes

- Four uposatha days per lunation: 8th waxing, full moon, 8th waning, new
  moon.
- Pali month names, with the intercalary month marked as *Ādika X*.
- The Buddhist Era year, rolling at the Vesākha poya rather than on
  January 1.
- The vassa boundaries: the Āsāḷha poya and the Assayuja pavāraṇā.
- Output as a text table, JSON, or an importable .ics calendar, and a
  one line report of the current day in both calendars.

## Status

    official Sri Lankan Gazette poyas, 2025–2026     25/25 exact (date and name)
    timeanddate.com Birmingham 2026, rule=phase      50/50 exact (all four phases)
    .ics round trip, 2026 and 2027, three sites      12/12 files, event for event

Astronomy is by PyEphem 4.x, the same library as the standalone moon-phase
CLI at github.com/mycr0ft/moon.

## Install

    git clone https://github.com/mycr0ft/pali-calendar
    cd pali-calendar
    python -m venv .venv && .venv/bin/pip install .

The only runtime dependency is PyEphem. With the package installed the
`pali-calendar` command is on the path; from a checkout,
`.venv/bin/python -m pali_calendar.cli 2026` works too. The commands below
assume that venv is active (`source .venv/bin/activate`); without it, write
`.venv/bin/python` where they say `python`.

## Usage

    pali-calendar --list-sites
    pali-calendar 2026                              # Colombo baseline
    pali-calendar 2026 --site birmingham --rule phase
    pali-calendar 2026 --site denver --format ics
    pali-calendar 2026 --site charlotte --format json

## What day is it

With no arguments the command answers the everyday question, printing the
same day in both calendars for the observance site:

    $ pali-calendar
    Colombo, Sri Lanka, 2026-12-22 (site colombo, Asia/Colombo, rule dusk)

    Gregorian      Tuesday, 22 December 2026
    Pali           Māgasira (Unduvap), waxing 14 (tithi 14 of 30)
    Moon           waxing, full moon tomorrow
    Lunation       9 Dec 2026 to 8 Jan 2027, poya 23 Dec 2026
    Buddhist era   2570
    Next uposatha  Wed 23 Dec 2026 (tomorrow): ○ pāṭimokkha uposatha, full moon (poya)

`--today` forces the day report and `--date YYYY-MM-DD` asks for another
day; both honour `--site`, `--rule`, `--lat/--lon/--tz` and `--format`.
Today is resolved in the site's own zone, so the same command gives the
right answer in Colombo and in Alabama.

    pali-calendar --today --site huntsville
    pali-calendar --date 2027-05-19 --site colombo --format json

The JSON form carries the fields a program needs: lunar day, pakkha, tithi,
the enclosing lunation, the poya date, the Buddhist Era year, and the Sinhala
script spelling of the month (`pali_month_script`).

Library API:

    from pali_calendar import astro, events_for_year, buddhist_era, table
    lunations, uposathas = events_for_year(
        2026, astro.SITES["birmingham"], rule="phase")

## Localization

The tithi and the four phase instants are geocentric, so they are the same
everywhere. A place only decides which civil date carries the observance.

| rule | how the civil date is chosen |
|---|---|
| `dusk` (default) | the last local civil date whose sunset at the site falls inside the target tithi. This is the Sri Lankan rule, applied with the local sunset. At Colombo it is the Gazette-validated rule. |
| `phase` | the local civil date containing the astronomical phase instant: full moon for the poya, first or last quarter for the eighth days, new moon for amavasya. This is what timeanddate, the US Naval Observatory and printed almanacs give. |

Colombo's sunset falls near 12:45 UTC and a US sunset near 00:30 UTC the
following day, roughly twelve hours later, so by the time the sun sets in
Alabama the tithi has usually advanced by one. That is why `dusk` lands a
day before the Sri Lankan listing about half the time, while `phase`
usually agrees with it.

2026 at your three centres, poyas compared with the Colombo list:

    site         rule    poyas differing from Colombo
    birmingham   dusk    6 of 13
    birmingham   phase   2 of 13
    charlotte    dusk    6 of 13
    charlotte    phase   4 of 13
    denver       dusk    6 of 13
    denver       phase   2 of 13

Counting all four uposatha days instead of only the poyas, `phase` at
Birmingham differs from the Colombo list on 10 of 50 dates, `dusk` on 24
of 50.

**Choosing.** If you observe with timeanddate or a printed almanac, use
`phase`: you get the days you already keep, with Pali names, a
rule-derived Vesak, the vassa marked, and the BE roll at the right poya.
If your practice is to keep the observance at your own dusk, use `dusk`:
you get the evening on which the moon rises full as your sun goes down.
The two disagree on 8 of the 13 poyas in 2026 at Birmingham, so a
community should pick one and keep it.

A third option, for groups that stay deliberately in step with the mother
country, is to use the Colombo dates outright: `--site colombo`.

### Adding sites

Registration is one line in `astro.SITES`, or no code at all:

    ~/.config/pali-calendar/sites.json    # or $PALI_SITES
    {"tallahassee": {"label": "Tallahassee, Florida",
                     "lat": 30.4383, "lon": -84.2807,
                     "tz": "America/New_York"}}

or ad hoc for a single run:

    pali-calendar 2026 --lat 33.5186 --lon -86.8104 \
                       --tz America/Chicago --label "Birmingham vihara"

Registered sites: `colombo`, `birmingham` (America/Chicago), `charlotte`
(America/New_York), `denver` (America/Denver).

### 2026 poya comparison

`tests_date.py` re-derives every field of the day report straight from the
engine for every date of 2026 and 2027 at two sites under both rules, and
fails if any field drifts:

    29596 checks, 0 failures

`tools/compare_sites.py 2026` prints the full grid. Two rows illustrate
the split:

    month      colombo     bham dusk   bham phase
    Phussa     2026-01-03  2026-01-02  2026-01-03
    Vesākha    2026-05-01  2026-04-30  2026-05-01

## Getting Vesak right

Vesak is the poya of the lunation named Vesākha: the one whose opening new
moon has the sun in Mesha, sidereal Aries. Three things follow.

It is not "the first full moon in May". Across 1900–2100 the Vesakha poya
falls between 29 April (1904) and 31 May (2083), and 12 of those 201 years
put it in April.

2026 has two full moons in May, on the 1st and the 31st. Vesak is the
first; the second is Ādika Jeṭṭha, which the Sri Lankan list prints as
Adhi Poson.

In the years with an intercalary Vesākha (1907, 1926, 1953, 1972, 1991,
2010, then 2037, 2056, 2083) there are two lunations that would both be
called Vesākha. The first is Ādika Vesākha, the second is Vesak. In 2083
Ādika Vesākha falls on 1 May and Vesak on 31 May, which is exactly where
"the first full moon in May" gets the chief observance of the year wrong.

The Buddhist Era rolls at Vesak, not on 1 January, which is why the Sri
Lankan desk calendar prints "BE 2569 – 2570" for 2026.

## Generating calendars

    python tools/build_calendars.py out     # .ics + text, 2026 and 2027
    python tools/validate_ics.py            # re-parse and compare
    python tools/compare_sites.py 2026      # site and rule comparison grid
    python tools/latex_calendar.py 2027 --site huntsville \
        --out out --name pali-2027-huntsville      # print-ready PDF

`build_calendars.py` writes `out/pali-<year>-<site>-<rule>.ics` for
Birmingham, Charlotte and Denver, plus a text year for Birmingham.
`latex_calendar.py` writes a US Letter PDF with one grid per Pali month and
the Gregorian dates superimposed, moon glyphs on the four uposatha days, and
a poya table on the cover. It needs `lualatex` with fontspec and TikZ, plus
the DejaVu and Noto Sans Sinhala fonts, and falls back to writing the `.tex`
with `--no-compile`. Add `--from-date YYYY-MM-DD` to start partway through a
year, and `--for "Name"` to print "prepared for Name" on the cover, which is
how a copy gets made for someone else. `--no-sinhala` drops the Sinhala
script and its font, keeping the romanised month name (Māgha, Navam), for a
reader who does not want the second script on the sheet. Sites beyond the
built-in ones live in `~/.config/pali-calendar/sites.json`:

    {"maggasekha": {"label": "Maggasekha Vihara, Englewood, Colorado",
                    "lat": 39.6316, "lon": -104.9796,
                    "tz": "America/Denver"}}
`validate_ics.py` parses every file back with the `icalendar` library and
checks the event dates against the engine: 12/12 files, 50 events for 2026
and 49 for 2027, all matching.

## A day at a time

The printed sheet is for the wall. For a screen there is
`tools/day_page.py`, one page per day: the Gregorian date, the Pali month
and lunar day, the moon phase, the observance, and the sutta that the
reading plan sets for that day.

    python tools/day_page.py                    # today, to stdout
    python tools/day_page.py --date 2027-05-19 --out card.html
    python tools/day_page.py --serve 8787       # then open http://127.0.0.1:8787/
    python tools/day_page.py --all 2027 --out out/day

`--serve` renders each request from the engine, so it needs the checkout and
its venv, and it prints the URL it is listening on before it blocks in the
foreground; Ctrl-C stops it. It takes the same `--site`, `--rule`, `--plan`
and `--no-sinhala` as the one-shot form, defaulting to Colombo on the dusk
rule. Served, `/` is today and `/YYYY-MM-DD` is any day, with `/next` and
`/prev` stepping a day either way from today, while the links on the card
itself always step from the date on show. A path that is not a day gets a
short 404 in the same card, with links back to today. Under the reading the
card names the last reading the plan actually filled. On the next day it is
"Yesterday: MN 3"; after a gap it is "Last reading, Tue 18 May: MN 12", and
either one links to the sutta, so a day you missed is a click away rather
than a page you have to hunt for. `--all` writes one file
per date plus an `index.html` for today, with ordinary `.html` links between
the dates, so a year can be dropped on any static host or read straight off
disk with `python -m http.server -d out/day`. `--host 0.0.0.0` opens the
server to the LAN, for a tablet on the same network. `--no-sinhala` drops the
Sinhala script here too.

Readings come from a plain text plan, one line a day, at
`~/.config/pali-calendar/plan.txt` (`--plan` points elsewhere). Copy
`examples/plan.example.txt` as a start:

    @start 2027-01-02
    MN 1   Mūlapariyāyasutta, The Root of All Things
    2027-01-21  -  poya, keep the day for practice
    MN 5   Anaṅgaṇasutta, Unblemished
    AN 5.57  Abhiṇhapaccavekkhitabbaṭhānasutta, Subjects for Regular Reviewing

`@start` anchors the first undated line and one line is dealt per day after
it. A leading date pins a line to that day, so a poya can be kept. A lone
`-` is a rest day: no reading, and no sutta consumed, so the sequence steps
over it instead of drifting. A poya that wants a little reading pins verses
instead, `2026-12-23  Dhp 1-6  Yamakavagga, Pairs`, and a Dhammapada verse
range links to the vagga page that holds those verses. The first word is the reference, and `mn10`,
`an5.57`, `sn56.11`, `dn22` and their kin become SuttaCentral links, and so do
the ranges the Saṃyutta pages as one discourse (`SN 12.72-81`). Titles are
free text, and the example uses Bhikkhu Sujato's. Past the last line of the
plan the card says when the plan ended rather than showing a stale reading.

## Conventions

- **Amanta lunations**, new moon to new moon. A month is named by the
  sidereal rasi the sun holds at the *opening* new moon, on the Lahiri
  ayanamsha. The moon need not sit in the eponymous nakshatra at the
  full-moon instant.
- **Adhikamasa.** A lunation in which the sun makes no sidereal rasi
  ingress takes the following month's name, prefixed Ādika, and precedes
  it.
- **Poya at dusk.** The observance falls on the last local civil date
  whose sunset lies within the target tithi (elongation step of 12°;
  tithi 14 is the full moon). A tithi current at no sunset is observed on
  the date containing it.
- **Buddhist Era.** BE = CE + 543, rolling to +544 at the Vesākha poya.
  Vesākha, not January 1, is the BE new year.
- **Vassa.** From the day after the Āsāḷha poya through the Assayuja
  poya (pavāraṇā); both are tagged in the table output. Under `phase` the
  vassa boundary moves with the local poya dates, as it should.

## Validation

`tests_gazette.py` compares computed poyas against the official corpus
(Gazette Extraordinary 2025-05-27, eOG 05-0185; the 2026 desk calendar
"BE 2569 – 2570" from gazette.lk and moha.gov.lk):

    25/25 official poya dates+names match.

`KNOWN_DEVIATIONS` in `calendar.py` is empty: the dusk rule reproduces
every official date, including Duruthu 2026-01-03.

## Pali month names and their Sinhala equivalents

    Pali      Phussa   Māgha   Phagguṇa  Citta    Vesākha  Jeṭṭha
    Sinhala   Duruthu  Navam   Medin     Bak      Vesak    Poson

    Pali      Āsāḷha   Sāvaṇa  Poṭṭhapāda  Assayuja  Kattika  Māgasira
    Sinhala   Esala    Nikini  Binara      Vap       Il       Unduvap

The four early-year Sinhala names are a separate naming series, which is
why a Pali-named calendar and a Sri Lankan poya list look mismatched
before Vesak even when the dates agree. (Ādika X = intercalary copy of X,
placed before it.)

## License

MIT. See [LICENSE](LICENSE). Use it, fork it, ship it in your own calendar
app; if you improve the astronomy or add a site, send it back.

The astronomical ground truth is not covered by this licence: the official
poya dates used as the test corpus are Sri Lankan government publications,
and PyEphem is Brandon Rhodes's MIT-licensed library.
