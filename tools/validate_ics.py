"""Validate every generated .ics: parse, count events, check dates."""
import glob
from datetime import date

from icalendar import Calendar

from pali_calendar import astro, events_for_year

ok = True
for path in sorted(glob.glob("out/*.ics")):
    parts = path.rsplit("/", 1)[-1][:-4].split("-")   # pali-YYYY-site-rule
    year, site_key, rule = int(parts[1]), parts[2], parts[3]
    with open(path, "rb") as fh:
        cal = Calendar.from_ical(fh.read())
    events = [c for c in cal.walk() if c.name == "VEVENT"]
    _, ups = events_for_year(year, astro.SITES[site_key], rule)
    dates = sorted(str(e["DTSTART"].dt) for e in events)
    expect = sorted(u.date.isoformat() for u in ups)
    status = "OK" if dates == expect else "MISMATCH"
    if status != "OK":
        ok = False
    print("%-34s %2d events  %s" % (path, len(events), status))
print("ALL ICS VALID" if ok else "FAILURES PRESENT")
raise SystemExit(0 if ok else 1)
