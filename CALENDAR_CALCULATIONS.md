# How the uposatha days are determined

This document explains, step by step, how `pali-calendar` decides which
civil dates carry the four uposatha days of each lunar month, how the
months get their Pali names, and how Vesak is fixed. It is written for
practitioners rather than astronomers, but it does not hide the
arithmetic: every date in the output can be reproduced from the
quantities shown here.

## 1. Who this calendar is for

Two audiences keep the same lunar observance for different reasons.

For Sri Lankan families and temples abroad, the poya calendar is
inherited: the dates printed by the Sri Lankan government are the dates
the community keeps, and a calendar that agrees with Colombo is doing its
job. The date list is a social fact before it is an astronomical one.

For those of us with no familial tie to Sri Lanka, that inheritance is
not available. What is available is the tradition's own method plus the
sky above the place where we actually sit. Two things matter and nothing
else does: the Pali month names (so the observance is identifiable as
Vesakha, not "the May full moon"), and a Vesak that is right by the
rule rather than by the almanac's convenience.

Those two things are not in tension. The Sri Lankan list is itself
produced by a rule: name the lunar month by the sun's sidereal position,
and put the observance on the day the moon is full at dusk. Apply that
rule at your own longitude and you get your own dates. That is what this
package does, and the 25/25 agreement with the official Gazette dates is
the evidence that the rule has been recovered correctly.

The rest of this document is the rule, spelled out.

## 2. The lunar month

The calendar is **amanta**: a month runs from one new moon to the next,
about 29.53 days, so a month has 29 or 30 days. The fortnight from new
moon to full moon is the waxing fortnight (*juṇhapakkha*), the fortnight
from full moon to new moon is the waning fortnight (*kāḷapakkha*). The
two halves are counted separately, which is why the "eighth day" occurs
twice a month.

Twelve such months make 354 days, about eleven days short of a solar
year. Left alone, the months would drift backwards through the seasons
and Vesakha, which is defined by the sun's position, would wander. The
calendar therefore inserts an intercalary month every two or three years
(section 6). Years of 12 months have 12 full moons, years of 13 months
have 13.

## 3. Tithi: the twelve-degree step

A *tithi* is a lunar day, defined not by clock hours but by a step of
12 degrees in the moon's elongation from the sun.

    elongation = (moon's ecliptic longitude − sun's ecliptic longitude) mod 360°
    tithi      = floor(elongation / 12)

Tithi 0 begins at the new moon (elongation 0°) and tithi 14 ends at the
full moon (elongation 180°). Numbering the first tithi of the waxing
fortnight as "1", the traditional names follow directly: tithi index 7 is
the eighth day of the waxing fortnight (*aṭṭhamī*), index 14 is the
fifteenth, the full moon (*puṇṇamā*), index 22 is the eighth day of the
waning fortnight, and index 29 is the fifteenth of the waning fortnight,
the new moon (*amāvāsyā*).

Two details matter for correctness.

**Elongation, not angular separation.** It is tempting to ask whether the
moon and sun are 180° apart on the sky. They are not, even at full moon,
because the moon's orbit is inclined about 5° to the ecliptic. On
2026-01-03 the true angular separation at full moon is 175.72°, while the
elongation in ecliptic longitude is 179.986°. Using separation
would place the full moon half a tithi early. The engine therefore
computes apparent geocentric ecliptic longitudes for both bodies and
subtracts.

**Tithi length varies.** Because the moon's speed varies (and the sun's
slightly), a tithi lasts between roughly 19 and 26 hours. This is the
source of every awkward case in sections 5 and 9: a tithi shorter than
the interval between two sunsets can be missed at dusk entirely, and a
tithi longer than 24 hours is current at two consecutive dusks.

## 4. Which four days

The observance days are the 8th and 15th of each fortnight, so four per
lunar month: the eighth of the waxing fortnight, the full moon, the
eighth of the waning fortnight, and the new moon.

This is the set the suttas describe. In MN 4 the Bodhisatta, before his
awakening, considers the observance nights: *"cātuddasī pañcadasī
aṭṭhamī ca pakkhassa"*, the fourteenth, the fifteenth and the eighth of
the fortnight (MN 4, Bhayabheravasutta; <https://suttacentral.net/mn4>).
The Uposatha Sutta of the Aṅguttara sets out how the day is kept, the
eight-factored observance of the noble disciple (AN 3.70 and AN 8.41;
<https://suttacentral.net/an3.70>, <https://suttacentral.net/an8.41>).

Traditions differ in emphasis. Some communities keep only the full and
new moons; some add the fourteenth day when a fortnight is reckoned at
14 days. This package keeps the four-day set used in Sri Lanka, which is
also the set implied by the verse above. Which of the four a given
community actually meets for is a question for the community, not for the
ephemeris (see section 13).

## 5. The dusk rule

The astronomical fact is universal: at a given instant, the elongation is
the same everywhere on Earth. What is local is the civil date. The rule
is:

> An uposatha falls on the **last local civil date whose sunset falls
> within the target tithi**.

In code this is one pass over the year's sunsets:

    for each civil date d at the site:
        t[d] = tithi at the moment of sunset on d
    for each target tithi in (7, 14, 22, 29):
        take the last d whose t[d] equals the target

Why the *last* such date? Because on the evening of a poya the moon is
full as the sun sets: the two bodies are opposite, so one rises as the
other goes down. When a tithi is longer than 24 hours it is current at
two consecutive dusks, and it is the second of them, the one at which
the moon rises essentially full, that is the observance evening. In 2026
at Colombo there are eleven such repeated dusk tithis across the year,
which is why "the last date" is not a detail but the rule itself.

### Why this reproduces the Sri Lankan list

At Colombo the rule matches all 25 official poya dates of 2025 and 2026,
in date and in name (`python tests_gazette.py`). The corpus is the 2025
Gazette Extraordinary (eOG 05-0185) and the 2026 desk calendar printed
from gazette.lk / moha.gov.lk. Nothing in the code is fitted to those
dates: the rule is stated first and the dates fall out.

Two worked cases from 2026:

    target: Vesakha poya, full moon 2026-05-01 17:23 UTC

    Colombo     Apr 30 sunset 18:16 SLST tithi 13
                May 01 sunset 18:16 SLST tithi 14   <- poya, May 1
    Birmingham  Apr 30 sunset 19:26 CDT  tithi 14   <- poya, Apr 30
                May 01 sunset 19:27 CDT  tithi 15
    Denver      Apr 30 sunset 19:50 MDT  tithi 14   <- poya, Apr 30
                May 01 sunset 19:51 MDT  tithi 15

Same instant of full moon, three different answers, because the three
places have different sunsets. That is the whole of localization in one
example (section 10).

    target: Duruthu/Phussa poya, full moon 2026-01-03 10:02 UTC

    Colombo     Jan 02 sunset 18:04 SLST tithi 13
                Jan 03 sunset 18:04 SLST tithi 15   <- poya, Jan 3 (see below)
    Birmingham  Jan 02 sunset 16:48 CST  tithi 14   <- poya, Jan 2
                Jan 03 sunset 16:48 CST  tithi 15

Duruthu is worth pausing over, because it is a compressed-tithi case. The
full moon falls at 10:02 UTC on 3 January, and Colombo's sunset that day
is at 12:34 UTC, so by dusk the tithi has already moved to 15. The
previous dusk was in tithi 13. Tithi 14 was therefore current at no
Colombo sunset at all: it spanned the night. The observance is placed on
the date containing it, 3 January, which is the Gazette date. In 2026 at
Colombo three of the fifty observances come from this branch (Duruthu,
and the new moons of 17 April and 14 July); the other 47 are direct
sightings of the target tithi at dusk. A calendar that quietly dropped
compressed tithis would miss Duruthu.

### Compressed and repeated tithis

A tithi that is current at no sunset at all (a *kṣaya* tithi) cannot be
observed by the rule. The engine observes it on the civil date that
contains it. A real example, from the smoke tests: at Colombo in May
2027 the dusk tithis run 27, 28, 0, 1, 2 for the 4th to the 8th, so
tithi 29, the new moon, is present only between one dusk and the next
morning. It is observed on 2027-05-06, the date containing it.

A tithi current at two dusks is handled by the "last date" clause above,
and no special case is needed.

## 6. Month names: the sun's rasi, not the full moon's nakshatra

Each lunation is named by the **sidereal rasi the sun occupies at its
opening new moon**, on the Lahiri (chitrapaksha) ayanamsha:

    ayanamsha(t)  = 23.853107° + 50.290966″/yr × (t − J2000)
    sidereal sun  = tropical sun longitude − ayanamsha
    rasi          = floor(sidereal sun / 30)     0 = Mesha, 1 = Vṛṣabha, ...

     0 Mesha    -> Vesākha      6 Tulā     -> Kattika
     1 Vṛṣabha  -> Jeṭṭha       7 Vṛścika  -> Māgasira
     2 Mithuna  -> Āsāḷha       8 Dhanu    -> Phussa
     3 Karka    -> Sāvaṇa       9 Makara   -> Māgha
     4 Siṃha    -> Poṭṭhapāda  10 Kumbha  -> Phagguṇa
     5 Kanyā    -> Assayuja    11 Mīna    -> Citta

(`RASI_TO_MONTH` in `calendar.py` holds exactly these twelve rows.)

Worked example, Vesakha 2026:

    opening new moon      2026-04-17 11:51 UTC
    tropical sun          27.12°
    ayanamsha             24.220°
    sidereal sun           2.90°  -> Mesha (0..30)  -> Vesākha

The rule is *not* "name the month after the nakshatra the moon occupies
at the full moon". It looks as if it should be, and that rule fails. Take
the Phussa lunation of 2026: its full moon falls on 2026-01-03 at
sidereal lunar longitude 78.45°, which is Ārdrā, not Puṣya. A
nakshatra-of-the-full-moon rule would name that month something else
while the official Sri Lankan list (and the Gazette) calls it Duruthu,
the month that precedes Navam. The sun's rasi at the opening new moon of
that lunation was 243.84°, Dhanu, which gives Phussa, and Phussa is what
reproduces all 25 official dates. The test suite is what settles the
question: with the full-moon-nakshatra rule the suite fails, with the
sun's-rasi rule it passes.

## 7. Adhikamasa: the intercalary month

A lunation in which the sun makes no sidereal rasi ingress (it enters one
rasi and leaves in the same one, having crossed no boundary) is
**adhika**. It takes the name of the *following* lunation prefixed
"Ādika", and it precedes it.

    for consecutive lunations L[i], L[i+1]:
        if rasi at L[i]'s opening new moon == rasi at its closing new moon:
            L[i] is Ādika, named after L[i+1]

2026 has one: the lunation whose poya falls on 2026-05-30 (Colombo) is
Ādika Jeṭṭha, which is exactly the month the Sri Lankan list prints as
**Adhi Poson**. "Poson" is the Sinhala name for the Pali month Jeṭṭha, so
the two lists agree once the names are put in the same language. That
equivalence is the point of section 12.

The effect on the year is that there are 13 full moons and 13 poyas, and
two of them bear the same month name.

## 8. Vesak

Vesak is the poya of the lunation named Vesākha, that is, the lunation
whose opening new moon has the sun in Mesha (sidereal Aries). Three
consequences follow, and each of them is a place where a simpler rule
goes wrong.

**Vesak is not "the first full moon in May".** Over 1900–2100 the Vesakha
poya falls between 29 April (1904) and 31 May (2083); 12 of those 201
years put it in April. Any rule phrased in terms of May is wrong in those
years.

**2026 has two full moons in May**, on the 1st and the 31st. Vesak is the
first (May 1, the poya of Vesākha); the second is Ādika Jeṭṭha, printed
in Sri Lanka as Adhi Poson. A calendar that says "the full moon in May"
is ambiguous exactly when it matters most.

**Adhika Vesākha years** have two lunations that would both be called
Vesākha; the first is Ādika Vesākha and the second is Vesak. This has
happened in 1907, 1926, 1953, 1972, 1991, 2010 and will happen again in
2037, 2056 and 2083. In 2083 Ādika Vesākha falls on 1 May and Vesak on
31 May, which is precisely the case where "the first full moon in May"
picks the intercalary month and gets the year's chief observance wrong.

**The Buddhist Era rolls at Vesak.** BE = CE + 543, and from the Vesakha
poya it is CE + 544. That is why the Sri Lankan desk calendar prints
"BE 2569 – 2570" for 2026: the year begins at Vesak, not on 1 January.
Any calendar that increments BE on 1 January is off by up to five months
for part of every year.

## 9. Vassa and the Kathina season

The rains retreat runs from the day after the Āsāḷha poya to the
Assayuja poya, which is the pavāraṇā, the invitation ceremony that closes
it. The table output tags both dates, and the Kathina robe-offering
season is the month following the pavāraṇā. Under a localized rule these
boundaries move with the local poyas, which is correct: they are counted
from the observance, not from a fixed civil date.

## 10. Localizing to your own sky

Everything up to here is one rule. Applying it at a place requires only
the place: latitude, longitude, and the civil time zone.

**Why the answer moves.** Colombo's sunset falls near 12:45 UTC;
Birmingham's near 00:30 UTC the following day, roughly twelve hours
later. A tithi lasts about a day. So by the time the sun sets in Alabama,
the tithi that was current at Colombo's sunset has usually advanced by
one. The poya consequently lands one civil day earlier than the Sri
Lankan listing, in about half the months.

That is not an error to be corrected; it is what the rule says at that
longitude. On the evening of 30 April 2026 at Birmingham the fourteenth
tithi is running, with the full moon falling at 12:23 CDT the next day,
so that evening is the poya. Colombo's same evening is still tithi 13,
and its poya comes on 1 May. Both communities are doing the same thing,
at their own dusks.

Two policies are therefore provided, and a community should choose one
and keep it.

### rule="dusk" (default)

The Sri Lankan rule, with the local sunset. This is the rule of section
5, unchanged except for the observer. It gives you the evening on which
the full moon rises as your sun sets, in your own sky.

### rule="phase"

The observance falls on the local civil date containing the astronomical
phase instant: the full moon for the poya, the first and last quarters
for the two eighth days, the new moon for amavasya. This is how the
phase tables of timeanddate.com, the US Naval Observatory, and most
printed almanacs read the moon, and it is what most Western sitting
groups already use.

It is verified against timeanddate's own Birmingham, Alabama page for
2026: all 50 dates (13 full moons, 13 last quarters, 12 first quarters,
12 new moons) match exactly, in sequence, with no omissions or extras
(`python tools/doc_facts.py`). It also agrees with the Sri Lankan poya
list on 11 of the 13 poyas of 2026, so a community using it stays in step
with Colombo almost always.

### Choosing

If you already observe with timeanddate, or with the phases printed in a
local almanac, use `phase`. You will get the same days you are used to,
with the Pali month names attached, Vesak identified by rule rather than
by guesswork, the vassa boundaries marked, and the Buddhist Era rolling
at the right poya.

If your practice is to keep the observance at your own dusk, use `dusk`.
You will get the evening on which the moon is full as your sun goes down,
which is the Sri Lankan rule applied honestly at your longitude, at the
cost of sitting a day before the Colombo listing about half the time.

The two differ on 8 of the 13 poyas in 2026 at Birmingham and Denver, and
10 at Charlotte. They are not interchangeable, and mixing them within a
community produces exactly the confusion this document is meant to
prevent.

## 11. Limits and edge cases

**Refraction.** Sunsets are computed geometrically, with no atmospheric
refraction (`pressure = 0`), which is a few minutes later than the
apparent sunset you will see in an almanac. This matters only if a tithi
boundary falls within those few minutes of sunset. The Colombo
validation used the same convention and matched all 25 official dates, so
the convention is consistent with Sri Lankan practice; it is stated here
so nobody is surprised by a two-minute discrepancy in a sunset time.

**Elevation.** The observer is at sea level. Denver sits at 1,609 m, which
depresses its horizon by about 1.2° and puts true sunset roughly five
minutes later than the sea-level value. Again, only relevant at a tithi
boundary.

**Ayanamsha.** Lahiri is approximated as a linear precession from J2000,
accurate to arc-minutes over 1900–2100. Outside that range the month
names are not trustworthy.

**DST and civil dates.** Time zones come from the IANA database via
`zoneinfo`, so daylight saving is handled by the tz data, not by fixed
offsets. The civil date of a phase instant follows the local clock.

**Years tested.** Gazette validation covers 2025 and 2026; smoke tests
run 1900, 1995, 2033, 2050 and 2500 without error (2050 correctly
detects an adhika month). Correctness for 2027 onward rests on the rule,
not on a published list; the rule is the same one that produced 25/25.

## 12. Sinhala poya names and Pali month names

The Sri Lankan list is printed in Sinhala. The same twelve lunations, for
2025 and 2026, side by side with the Pali names computed here:

| Sri Lankan list | Pali month | 2026 date (Colombo) |
|---|---|---|
| Duruthu | Phussa | 2026-01-03 |
| Navam | Māgha | 2026-02-01 |
| Medin | Phagguṇa | 2026-03-02 |
| Bak | Citta | 2026-04-01 |
| Vesak | Vesākha | 2026-05-01 |
| Poson | Jeṭṭha | 2026-06-29 |
| Esala | Āsāḷha | 2026-07-29 |
| Nikini | Sāvaṇa | 2026-08-27 |
| Binara | Poṭṭhapāda | 2026-09-26 |
| Vap | Assayuja | 2026-10-25 |
| Il | Kattika | 2026-11-24 |
| Unduvap | Māgasira | 2026-12-23 |

The four early-year Sinhala names (Duruthu, Navam, Medin, Bak) are a
different naming series from the Pali ones (Phussa, Māgha, Phagguṇa,
Citta), which is why a Pali-named calendar and a Sri Lankan poya list
look mismatched in the first third of the year even when the dates are
identical. From Vesak through Unduvap the two series run in parallel.
The dates in the third column are the Gazette dates, and they are the
dates the engine produces at Colombo.

## 13. What a community still has to decide

The astronomy is settled. These are the choices that remain, and they are
choices for a teacher and a community, not for software:

1. **Which rule**: `dusk` or `phase` (section 10).
2. **Which of the four days** the community actually meets for: all four,
   or only the full and new moons (section 4).
3. **Weekend observance**: many lay groups sit on the nearest Saturday or
   Sunday because people cannot take a weekday off. That is a scheduling
   overlay on top of either rule. If the overlay is used, the calendar
   should say which astronomical day the sitting represents.
4. **The adhika month**: whether to print "Ādika Jeṭṭha" as its own poya,
   as Sri Lanka does, or to fold it into the following month.
5. **Kathina**: the date is fixed by the vassa's end plus the following
   month's convention, which varies between communities.

## 14. Verifying all of this yourself

    .venv/bin/python tests_gazette.py            # 25/25 official poyas
    .venv/bin/python tools/compare_sites.py 2026 # site/rule comparison grid
    .venv/bin/python tools/doc_facts.py          # every number above
    .venv/bin/python tools/build_calendars.py out
    .venv/bin/python tools/validate_ics.py       # re-parse every .ics

Expected: 25/25; the grid of section 10; `identical=True` for the
timeanddate comparison; and `ALL ICS VALID` with 50 events per 2026 file
and 49 per 2027 file.

## 15. Appendix: Birmingham 2026, rule=phase

The full year as `phase` gives it, which is the timeanddate-compatible
list with Pali names attached:

    Jan 03  Sat  poya      Phussa
    Jan 10  Sat  aṭṭhamī   (waning)
    Jan 18  Sun  new moon
    Jan 25  Sun  aṭṭhamī   (waxing)
    Feb 01  Sun  poya      Māgha
    Feb 09  Mon  aṭṭhamī   (waning)
    Feb 17  Tue  new moon
    Feb 24  Tue  aṭṭhamī   (waxing)
    Mar 03  Tue  poya      Phagguṇa
    Mar 11  Wed  aṭṭhamī   (waning)
    Mar 18  Wed  new moon
    Mar 25  Wed  aṭṭhamī   (waxing)
    Apr 01  Wed  poya      Citta
    Apr 09  Thu  aṭṭhamī   (waning)
    Apr 17  Fri  new moon
    Apr 23  Thu  aṭṭhamī   (waxing)
    May 01  Fri  poya      Vesākha   [BE 2570 begins]
    May 09  Sat  aṭṭhamī   (waning)
    May 16  Sat  new moon
    May 23  Sat  aṭṭhamī   (waxing)
    May 31  Sun  poya      Ādika Jeṭṭha
    Jun 08  Mon  aṭṭhamī   (waning)
    Jun 14  Sun  new moon
    Jun 21  Sun  aṭṭhamī   (waxing)
    Jun 29  Mon  poya      Jeṭṭha
    Jul 07  Tue  aṭṭhamī   (waning)
    Jul 14  Tue  new moon
    Jul 21  Tue  aṭṭhamī   (waxing)
    Jul 29  Wed  poya      Āsāḷha    [vassa begins Jul 30]
    Aug 05  Wed  aṭṭhamī   (waning)
    Aug 12  Wed  new moon
    Aug 19  Wed  aṭṭhamī   (waxing)
    Aug 27  Thu  poya      Sāvaṇa
    Sep 04  Fri  aṭṭhamī   (waning)
    Sep 10  Thu  new moon
    Sep 18  Fri  aṭṭhamī   (waxing)
    Sep 26  Sat  poya      Poṭṭhapāda
    Oct 03  Sat  aṭṭhamī   (waning)
    Oct 10  Sat  new moon
    Oct 18  Sun  aṭṭhamī   (waxing)
    Oct 25  Sun  poya      Assayuja  [pavāraṇā, vassa ends]
    Nov 01  Sun  aṭṭhamī   (waning)
    Nov 09  Mon  new moon
    Nov 17  Tue  aṭṭhamī   (waxing)
    Nov 24  Tue  poya      Kattika
    Dec 01  Tue  aṭṭhamī   (waning)
    Dec 08  Tue  new moon
    Dec 16  Wed  aṭṭhamī   (waxing)
    Dec 23  Wed  poya      Māgasira
    Dec 30  Wed  aṭṭhamī   (waning)

Under `rule="dusk"` at Birmingham, eight of these poyas fall one day
earlier, and five fall on the same date:

    one day earlier:               same date:
      Phussa      Jan 02             Māgha      Feb 01
      Phagguṇa    Mar 02             Citta      Apr 01
      Vesākha     Apr 30             Sāvaṇa     Aug 27
      Ādika Jeṭṭha May 30            Assayuja   Oct 25
      Jeṭṭha      Jun 28             Māgasira   Dec 23
      Āsāḷha      Jul 28
      Poṭṭhapāda  Sep 25
      Kattika     Nov 23

Run `tools/compare_sites.py 2026` for the full grid across all three
sites and both rules.

## 16. Appendix: glossary

**adhikamasa** intercalary month, inserted when a lunation contains no
solar ingression. **amanta** month reckoned from new moon to new moon.
**amāvāsyā** new moon, the fifteenth of the waning fortnight.
**aṭṭhamī** the eighth day of a fortnight. **ayanamsha** the offset
between tropical and sidereal longitude. **BE** Buddhist Era, CE + 543,
rolling at Vesak. **kāḷapakkha / juṇhapakkha** waning / waxing
fortnight. **kṣaya tithi** a lunar day current at no sunset.
**nakshatra** lunar mansion, 27 divisions of 13°20′. **pakkha** fortnight.
**poya** Sinhala for the full-moon observance day. **puṇṇamā** full moon.
**rasi** zodiacal sign, 30° division of the sidereal zodiac. **tithi**
lunar day, 12° of elongation. **uposatha** observance day.
**vassa** rains retreat.
