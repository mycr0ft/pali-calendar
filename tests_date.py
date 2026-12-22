#!/usr/bin/env python3
"""Gate for the day report: today's date in both calendars.

Recomputes everything the `pali-calendar` / `--today` line shows straight from
the engine and the uposatha list, so a report that drifts from the calendar is
a failure here rather than a surprise in a terminal.

    .venv/bin/python tests_date.py
"""

import json
import os
import sys
import tempfile
from datetime import date, timedelta

# The gate must not depend on whoever runs it: a personal
# ~/.config/pali-calendar/sites.json adds sites, and CI has none of them, so
# point the loader at an empty file before the package is imported.
_cfg = os.path.join(tempfile.mkdtemp(), "sites.json")
with open(_cfg, "w", encoding="utf-8") as _fh:
    _fh.write("{}")
os.environ["PALI_SITES"] = _cfg

from pali_calendar import astro, names  # noqa: E402
from pali_calendar.calendar import (  # noqa: E402
    day_report, events_for_year, format_day)

# Built-in sites only, at opposite longitudes: Colombo observes on the same
# civil day as the phase, Denver lags it.
SITES = ["colombo", "denver"]
RULES = ["dusk", "phase"]
SPAN = (date(2026, 1, 1), date(2027, 12, 31))


def uposathas(site, rule, years):
    out = []
    for y in years:
        out += events_for_year(y, site, rule)[1]
    return out


def main():
    checks = 0
    fails = []

    def check(cond, msg):
        nonlocal checks
        checks += 1
        if not cond:
            fails.append(msg)

    d = SPAN[0]
    while d <= SPAN[1]:
        for key in SITES:
            site = astro.SITES[key]
            for rule in RULES:
                rep = day_report(d, site, rule)
                ups = uposathas(site, rule, (d.year - 1, d.year, d.year + 1))
                tag = "%s %s %s" % (key, rule, d)

                tithi = astro.tithi_at_sunset(d, site)[0]
                check(rep["tithi"] == tithi, "%s: tithi %s != %s"
                      % (tag, rep["tithi"], tithi))

                pakkha, lday = names.lunar_day(tithi)
                check((rep["pakkha"], rep["lunar_day"]) == (pakkha, lday),
                      "%s: lunar day %s != %s"
                      % (tag, (rep["pakkha"], rep["lunar_day"]),
                         (pakkha, lday)))

                here = [u for u in ups if u.date == d]
                check(bool(rep["uposatha_today"]) == bool(here),
                      "%s: uposatha flag %s but engine has %d"
                      % (tag, bool(rep["uposatha_today"]), len(here)))
                if here:
                    check(rep["uposatha_today"]["glyph"] == here[0].glyph,
                          "%s: glyph mismatch" % tag)

                later = sorted([u for u in ups if u.date > d],
                              key=lambda u: u.date)
                if later:
                    check(rep["next_uposatha"]["date"] ==
                          later[0].date.isoformat(),
                          "%s: next uposatha %s != %s"
                          % (tag, rep["next_uposatha"]["date"], later[0].date))
                    check(rep["next_uposatha"]["kind"] == later[0].kind,
                          "%s: next kind mismatch" % tag)

                check(rep["lunation_start"] <= rep["gregorian"] <=
                      rep["lunation_end"],
                      "%s: date outside lunation %s..%s"
                      % (tag, rep["lunation_start"], rep["lunation_end"]))
                # BE counts from Vesākha, so Jan to Vesākha is year + 544 - 1.
                check(rep["buddhist_era"] == d.year + 544 -
                      (1 if d < _vesak(d.year, site, rule) else 0),
                      "%s: BE %s" % (tag, rep["buddhist_era"]))

                text = format_day(rep)
                check("\u2014" not in text, "%s: em-dash in output" % tag)
                check(rep["pali_month"] in text, "%s: month missing" % tag)
                check("%d %s" % (d.day, d.strftime("%b")) in text or
                      d.strftime("%A") in text, "%s: date missing" % tag)
        d += timedelta(days=1)

    print("%d checks, %d failures" % (checks, len(fails)))
    for f in fails[:20]:
        print("FAIL", f)
    return 1 if fails else 0


def _vesak(year, site, rule):
    for lun in events_for_year(year, site, rule)[0]:
        if lun.name == "Vesākha" and lun.poya_date:
            return lun.poya_date
    return date(year, 5, 1)


if __name__ == "__main__":
    sys.exit(main())
