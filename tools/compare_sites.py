"""Compare localization policies across the observance sites.

For each poya of a year: the Gazette-validated Colombo date, then each US
site under both rules ("dusk" = the Sri Lankan rule applied with the
site's own sunset; "phase" = local civil date of the full-moon instant).
A trailing * marks a date that differs from the Colombo baseline.
"""
import sys

from pali_calendar import astro, events_for_year

YEAR = int(sys.argv[1]) if len(sys.argv) > 1 else 2026
US = ["birmingham", "charlotte", "denver"]

base = {l.name: l.poya_date for l in events_for_year(YEAR)[0]}
per = {}
for k in US:
    site = astro.SITES[k]
    for rule in ("dusk", "phase"):
        per[(k, rule)] = {l.name: l.poya_date
                          for l in events_for_year(YEAR, site, rule)[0]}

hdr = "%-14s %-11s" % ("month", "colombo")
for k in US:
    hdr += " %-15s %-15s" % (k + " dusk", k + " phase")
print("Poya civil dates, CE %d" % YEAR)
print(hdr)
print("-" * len(hdr))
mism = 0
for name, d0 in base.items():
    line = "%-14s %-11s" % (name, d0.isoformat())
    for k in US:
        for rule in ("dusk", "phase"):
            d = per[(k, rule)].get(name)
            s = d.isoformat() if d else "—"
            if d != d0:
                s += "*"
                mism += 1
            line += " %-15s" % s
    print(line)

print()
print("poya dates differing from Colombo: %d of %d site-rule cells"
      % (mism, len(base) * len(US) * 2))
for k in US:
    d_dusk = per[(k, "dusk")]
    d_phase = per[(k, "phase")]
    n = sum(1 for name in base if d_dusk[name] != d_phase[name])
    print("  %-11s dusk vs phase differ on %d poyas" % (k, n))

# 8th-day (aṭṭhamī) comparison too
_, base_ups = events_for_year(YEAR)
for k in US:
    for rule in ("dusk", "phase"):
        _, ups = events_for_year(YEAR, astro.SITES[k], rule)
        a = {(u.month, u.tithi): u.date for u in base_ups}
        b = {(u.month, u.tithi): u.date for u in ups}
        shared = set(a) & set(b)
        n = sum(1 for key in shared if a[key] != b[key])
        print("  %-11s %-5s all uposathas differing from Colombo: %2d of %2d"
              % (k, rule, n, len(shared)))
