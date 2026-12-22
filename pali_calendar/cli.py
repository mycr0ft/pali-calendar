"""CLI for the Pali calendar: table, JSON, and iCalendar output."""
import argparse
import json
import sys
from datetime import timedelta

from .calendar import events_for_year, buddhist_era, table


def to_json(ce_year):
    luns, ups = events_for_year(ce_year)
    return json.dumps({
        "year": ce_year,
        "lunations": [{
            "name": l.name,
            "adika": l.adika,
            "new_moon_utc": l.new_moon_utc.isoformat(),
            "full_moon_utc": l.full_moon_utc.isoformat(),
            "poya_date": l.poya_date.isoformat(),
        } for l in luns],
        "uposathas": [{
            "date": u.date.isoformat(),
            "month": u.month,
            "kind": u.kind,
            "tithi": u.tithi,
            "be": buddhist_era(u.date),
        } for u in ups],
    }, ensure_ascii=False, indent=2)


def _ics_escape(s):
    return s.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;")


def to_ics(ce_year, calname="Pali Calendar"):
    luns, ups = events_for_year(ce_year)
    poya_names = {l.poya_date: l.name for l in luns}
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0",
             "PRODID:-//pali-calendar//EN",
             "X-WR-CALNAME:%s" % _ics_escape(calname)]
    for u in ups:
        summary = u.kind
        if u.date in poya_names:
            summary = "%s poya (%s)" % (poya_names[u.date],
                                        u.kind.split(",")[0])
        lines += [
            "BEGIN:VEVENT",
            "UID:%d-%s@pali-calendar" % (ce_year, u.date.isoformat()),
            "DTSTART;VALUE=DATE:%s" % u.date.strftime("%Y%m%d"),
            "DTEND;VALUE=DATE:%s" % (u.date + timedelta(days=1)).strftime("%Y%m%d"),
            "SUMMARY:%s" % _ics_escape(summary),
            "DESCRIPTION:month %s; tithi %d; BE %d" % (
                _ics_escape(u.month), u.tithi, buddhist_era(u.date)),
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="pali-calendar",
        description="Sri Lankan Buddhist (Pali) lunisolar calendar")
    ap.add_argument("year", type=int, help="CE year, e.g. 2026")
    ap.add_argument("--format", choices=["table", "json", "ics"],
                    default="table")
    args = ap.parse_args(argv)
    out = {
        "table": "\n".join(table(args.year)) + "\n",
        "json": to_json(args.year) + "\n",
        "ics": to_ics(args.year),
    }[args.format]
    sys.stdout.write(out)


if __name__ == "__main__":
    main()
