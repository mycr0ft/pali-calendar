"""Write iCalendar + text calendars for the US observance sites.

    python tools/build_calendars.py [outdir]

Produces, for each site in US_SITES and each policy in RULES, one .ics
per year, plus a human-readable text year for Birmingham (the home
centre).  Files are deterministic: identical input, identical bytes.
"""
import os
import sys

from pali_calendar import astro
from pali_calendar.cli import to_ics
from pali_calendar.calendar import table

YEARS = (2026, 2027)
US_SITES = ("birmingham", "charlotte", "denver")
RULES = ("phase", "dusk")
HOME = "birmingham"

outdir = sys.argv[1] if len(sys.argv) > 1 else "out"
os.makedirs(outdir, exist_ok=True)

for key in US_SITES:
    site = astro.SITES[key]
    for rule in RULES:
        for year in YEARS:
            path = os.path.join(outdir, "pali-%d-%s-%s.ics"
                                % (year, key, rule))
            with open(path, "w", encoding="utf-8", newline="") as fh:
                fh.write(to_ics(year, site, rule=rule))
            print("wrote", path)

for rule in RULES:
    for year in YEARS:
        path = os.path.join(outdir, "pali-%d-%s-%s.txt" % (year, HOME, rule))
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("Pali calendar %d — %s (%s)\n\n"
                     % (year, astro.SITES[HOME].label, rule))
            fh.write("\n".join(table(year, astro.SITES[HOME], rule)) + "\n")
        print("wrote", path)
