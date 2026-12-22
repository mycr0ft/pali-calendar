"""CLI for the Pali calendar: table, JSON, and iCalendar output.

Every subcommand takes a --site, so a community in Denver, Charlotte or
Birmingham gets civil dates computed from its own sunset rather than
imported from Sri Lanka.
"""
import argparse
import json
import sys
from datetime import date, datetime, timedelta

from . import astro
from .calendar import (events_for_year, buddhist_era, table, day_report,
                       format_day)


def to_json(ce_year, site=astro.DEFAULT_SITE, rule="dusk"):
    luns, ups = events_for_year(ce_year, site, rule)
    return json.dumps({
        "year": ce_year,
        "site": site.key,
        "site_label": site.label,
        "timezone": str(site.tz),
        "rule": rule,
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
            "be": buddhist_era(u.date, site, rule),
        } for u in ups],
    }, ensure_ascii=False, indent=2)


def _ics_escape(s):
    return s.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;")


def _ics_fold(line):
    # RFC 5545: lines >75 octets are folded with CRLF + single space.
    out = []
    while len(line.encode("utf-8")) > 75:
        cut = 75
        while len(line[:cut].encode("utf-8")) > 75:
            cut -= 1
        out.append(line[:cut])
        line = " " + line[cut:]
    out.append(line)
    return "\r\n".join(out)


def to_ics(ce_year, site=astro.DEFAULT_SITE, calname=None, rule="dusk"):
    luns, ups = events_for_year(ce_year, site, rule)
    if calname is None:
        calname = "Pali Uposatha, %s" % site.label
    poya_names = {l.poya_date: l.name for l in luns}
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0",
             "PRODID:-//pali-calendar//EN",
             "CALSCALE:GREGORIAN",
             "X-WR-CALNAME:%s" % _ics_escape(calname),
             "X-WR-TIMEZONE:%s" % site.tz]
    for u in ups:
        summary = u.kind
        if u.date in poya_names:
            summary = "%s poya (%s)" % (poya_names[u.date],
                                        u.kind.split(",")[0])
        summary = "%s %s" % (u.glyph, summary)  # moon phase, for US readers
        desc = "month %s; tithi %d; phase %s; BE %d; site %s; rule %s" % (
            u.month, u.tithi, u.phase, buddhist_era(u.date, site, rule),
            site.label, rule)
        lines += [
            "BEGIN:VEVENT",
            "UID:%d-%s-%s@pali-calendar" % (ce_year, site.key,
                                            u.date.isoformat()),
            "DTSTAMP:19700101T000000Z",  # deterministic output
            "DTSTART;VALUE=DATE:%s" % u.date.strftime("%Y%m%d"),
            "DTEND;VALUE=DATE:%s" % (u.date + timedelta(days=1)).strftime("%Y%m%d"),
            "SUMMARY:%s" % _ics_escape(summary),
            "DESCRIPTION:%s" % _ics_escape(desc),
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(_ics_fold(l) for l in lines) + "\r\n"


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="pali-calendar",
        description="Sri Lankan Buddhist (Pali) lunisolar calendar, "
                    "localized to an observance site")
    ap.add_argument("year", type=int, nargs="?", help="CE year, e.g. 2026")
    ap.add_argument("--site", default="colombo",
                    help="observance site: %s (default colombo)"
                         % ", ".join(sorted(astro.SITES)))
    ap.add_argument("--today", action="store_true",
                    help="print today's date in both the Gregorian and the "
                         "Pali calendar (honours --site, --rule, --format)")
    ap.add_argument("--date", metavar="YYYY-MM-DD",
                    help="like --today, for a given civil date at the site")
    ap.add_argument("--list-sites", action="store_true",
                    help="print the known sites and exit")
    ap.add_argument("--lat", help="with --lon and --tz: an ad-hoc site")
    ap.add_argument("--lon", help="degrees east, negative for the Americas")
    ap.add_argument("--tz", help="IANA zone, e.g. America/Denver")
    ap.add_argument("--label", help="display name for an ad-hoc site")
    ap.add_argument("--format", choices=["table", "text", "json", "ics"],
                    default="table",
                    help="table: the year's uposatha list; text: the one-line "
                         "day report (default for --today/--date); json; ics")
    ap.add_argument("--rule", choices=["dusk", "phase"], default="dusk",
                    help="dusk: Gazette-validated sun-at-sunset rule applied "
                         "at the site; phase: local civil date of the phase "
                         "instant (US almanac style)")
    args = ap.parse_args(argv)
    if args.list_sites:
        for key in sorted(astro.SITES):
            s = astro.SITES[key]
            print("%-11s %-28s lat %8s lon %9s  %s"
                  % (key, s.label, s.lat, s.lon, s.tz))
        return
    if args.today and args.date:
        ap.error("--today and --date are mutually exclusive")
    if args.lat or args.lon or args.tz:
        if not (args.lat and args.lon and args.tz):
            ap.error("--lat, --lon and --tz must be given together")
        site = astro.Site("custom", args.label or "custom site",
                          args.lat, args.lon,
                          __import__("zoneinfo").ZoneInfo(args.tz))
    else:
        site = astro.get_site(args.site)

    if args.year is None and not args.list_sites:
        # Bare `pali-calendar` answers the common question: what day is it,
        # in both calendars, where I observe.
        if args.format == "ics":
            ap.error("--format ics needs a year")
        args.today = args.today or not args.date

    if args.today or args.date:
        # Today is resolved in the observance site's own zone, so a
        # user in Huntsville and one in Colombo can share the command.
        if args.date:
            try:
                day = date.fromisoformat(args.date)
            except ValueError:
                ap.error("--date must be YYYY-MM-DD, not %r" % args.date)
        else:
            day = datetime.now(site.tz).date()
        rep = day_report(day, site, args.rule)
        if args.format == "json":
            sys.stdout.write(json.dumps(rep, ensure_ascii=False,
                                        indent=2) + "\n")
        else:
            sys.stdout.write(format_day(rep) + "\n")
        return

    if args.format == "text":
        ap.error("--format text is only meaningful with --today or --date")
    out = {
        "table": "\n".join(table(args.year, site, args.rule)) + "\n",
        "json": to_json(args.year, site, args.rule) + "\n",
        "ics": to_ics(args.year, site, rule=args.rule),
    }[args.format]
    sys.stdout.write(out)


if __name__ == "__main__":
    main()
