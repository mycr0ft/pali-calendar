#!/usr/bin/env python3
"""One day per screen: the Pali calendar card, with that day's reading.

This is the browsing companion to the printed calendars.  It renders a single
civil date as a self contained HTML page, so it can be opened from disk or
served over http, and it pairs the date with the entry due that day in a
reading plan, which is how a sutta a day gets tracked against the lunar
calendar rather than against an app.

Plan file, one entry per reading, in order:

    # anything after # is a comment
    @start 2027-01-01
    MN 1 Mulapariyaya Sutta
    MN 2 Sabbasava Sutta
    -                                 a rest day, so the plan can be uneven
    2027-05-19 MN 12                  a date first pins that line to that day

The first token is the reference.  A reference shaped like mn10, an5, sn56 or
dn22 also becomes a link to that sutta on SuttaCentral.

  day_page.py                      today's card to stdout
  day_page.py --date 2027-05-19    one date
  day_page.py --out card.html      write a file
  day_page.py --serve 8787         render on demand: / is today, /YYYY-MM-DD
                                   any date, /next and /prev walk from today
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from pali_calendar import astro, calendar, names  # noqa: E402

PLAN_DEFAULT = os.path.expanduser("~/.config/pali-calendar/plan.txt")
SC = "https://suttacentral.net/"

CSS = """\
:root{--bg:#f6f4ef;--ink:#1d1b18;--dim:#6b645c;--line:#ddd6cb;--card:#fffdf9;
--accent:#8a6d3b;--moon:#2b2a27}
@media (prefers-color-scheme:dark){:root{--bg:#141413;--ink:#eae6de;--dim:#9a938a;
--line:#2f2d2a;--card:#1c1b19;--accent:#c9a227;--moon:#e8e2d6}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
font:16px/1.55 ui-serif,Georgia,"Iowan Old Style",serif;
-webkit-text-size-adjust:100%}
main{max-width:36rem;margin:0 auto;padding:2.6rem 1.4rem 3rem}
.eyebrow{margin:0 0 .5rem;font:600 .72rem/1.4 ui-sans-serif,system-ui,sans-serif;
letter-spacing:.14em;text-transform:uppercase;color:var(--dim)}
h1{margin:0;font-weight:400;font-size:1.15rem;letter-spacing:.02em}
h1 span{display:block;font-size:2.5rem;line-height:1.05;margin-top:.15rem;
letter-spacing:-.02em}
.moon{display:flex;align-items:center;gap:.9rem;margin:1.5rem 0 1.6rem}
.moon .g{font:400 3.1rem/1 "DejaVu Sans",ui-sans-serif,sans-serif;color:var(--moon)}
.moon .g.n{font:300 2.5rem/1 ui-serif,Georgia,serif;color:var(--dim);
min-width:2.2rem;text-align:center}
.moon .t{font-size:.95rem;color:var(--dim)}
.moon .t b{display:block;color:var(--ink);font-weight:600;font-size:1rem}
dl{display:grid;grid-template-columns:9.5rem 1fr;gap:.32rem .8rem;margin:0;
font-size:.94rem}
dt{color:var(--dim);font-family:ui-sans-serif,system-ui,sans-serif;font-size:.8rem;
letter-spacing:.04em;text-transform:uppercase;padding-top:.18rem}
dd{margin:0}
.si{color:var(--dim);font-family:"Noto Sans Sinhala","Iskoola Pota",serif;
padding-left:.15em}
.read{margin:1.9rem 0 0;padding:1.1rem 1.2rem;background:var(--card);
border:1px solid var(--line);border-radius:.7rem}
.read .k{margin:0 0 .45rem;font:600 .72rem/1.4 ui-sans-serif,system-ui,sans-serif;
letter-spacing:.14em;text-transform:uppercase;color:var(--accent)}
.read .r{font-size:1.28rem;line-height:1.3}
.read .r a{color:inherit;text-decoration:none;border-bottom:1px solid var(--accent)}
.read .l{margin:.35rem 0 0;color:var(--dim);font-size:.95rem}
.read .note{margin:.7rem 0 0;font-size:.85rem;color:var(--dim)}
.read .note a{color:inherit;text-decoration:none;border-bottom:1px solid var(--line)}
.read .note a:hover{border-bottom-color:var(--accent)}
.week{margin:1.6rem 0 0;border-top:1px solid var(--line);padding-top:.4rem}
.week p{margin:.9rem 0 .3rem;font:600 .72rem/1.4 ui-sans-serif,system-ui,sans-serif;
letter-spacing:.14em;text-transform:uppercase;color:var(--dim)}
table{width:100%;border-collapse:collapse;font-size:.9rem}
td{padding:.3rem .2rem;border-bottom:1px solid var(--line);vertical-align:baseline}
td.d{white-space:nowrap;color:var(--dim);width:5.2rem}
td.g{width:1.3rem;text-align:center;font-family:"DejaVu Sans",sans-serif}
td.s{color:var(--dim)}
td.s a{color:inherit;text-decoration:none;border-bottom:1px solid var(--line)}
td.s a:hover{border-bottom-color:var(--accent)}
tr.me td{color:var(--ink)}
tr.me td.d{color:var(--ink);font-weight:600}
code{font:.92em/1.2 ui-monospace,SFMono-Regular,Menlo,monospace;
background:var(--card);border:1px solid var(--line);border-radius:.25rem;
padding:.05em .3em;white-space:nowrap}
nav{display:flex;gap:1.2rem;margin:2rem 0 0;font-family:ui-sans-serif,system-ui,sans-serif;
font-size:.85rem}
nav a{color:var(--accent);text-decoration:none}
nav a:hover{border-bottom:1px solid var(--accent)}
footer{margin:2.2rem 0 0;padding-top:1rem;border-top:1px solid var(--line);
color:var(--dim);font-size:.78rem;line-height:1.5}
"""

# SN groups a run of short suttas onto one page with an en dash in the uid
# (sn12.72-81), so the range has to survive the trip through a reference.
UID = re.compile(r"([a-z]{2,4})(\d+(?:\.\d+)?(?:-\d+)?)$")

# The Dhammapada is read by verse on poya days, but SuttaCentral pages it by
# chapter, so a verse range has to resolve to the page holding those verses.
# Each pair is one vagga: first verse, last verse.
DHP_VAGGAS = ((1, 20), (21, 32), (33, 43), (44, 59), (60, 75), (76, 89),
              (90, 99), (100, 115), (116, 128), (129, 145), (146, 156),
              (157, 166), (167, 178), (179, 196), (197, 208), (209, 220),
              (221, 234), (235, 255), (256, 272), (273, 289), (290, 305),
              (306, 319), (320, 333), (334, 359), (360, 382), (383, 423))


def dhp_page(uid: str):
    """The vagga page for a Dhammapada verse, or None if it is not one."""
    m = re.fullmatch(r"dhp(\d+)(?:-(\d+))?$", uid)
    if not m:
        return None
    verse = int(m.group(1))
    for first, last in DHP_VAGGAS:
        if first <= verse <= last:
            return SC + "dhp%d-%d" % (first, last)
    return None


def load_plan(path: str) -> dict:
    """{date: entry} from a plan file; entry is dict(ref, uid, link, label, rest).

    Lines carrying a date are placed first, then the undated lines are dealt
    out one per day from @start, skipping every day a dated line already took.
    """
    try:
        with open(path, encoding="utf-8") as fh:
            lines = fh.read().splitlines()
    except OSError:
        return plan_zero()
    pinned, loose, cursor = {}, [], None
    for raw in lines:
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if line.lower().startswith("@start"):
            cursor = dt.date.fromisoformat(line.split()[1])
            continue
        m = re.match(r"^(\d{4}-\d{2}-\d{2})\s+(.*)$", line)
        if m:
            pinned[dt.date.fromisoformat(m.group(1))] = _entry(m.group(2))
            continue
        if cursor is not None:
            loose.append(_entry(line))
    plan = dict(pinned)
    if cursor is None:
        return plan
    for e in loose:
        while cursor in pinned:
            cursor += dt.timedelta(days=1)
        plan[cursor] = e
        cursor += dt.timedelta(days=1)
    return plan


def plan_zero() -> dict:
    return {}


def _entry(text: str) -> dict:
    """One plan line: a reference, then an optional descriptive tail."""
    parts = text.strip().split(None, 1)
    head = parts[0] if parts else ""
    tail = parts[1].strip() if len(parts) > 1 else ""
    if head in ("-", "--"):
        return {"rest": True, "ref": "", "label": tail, "link": None}
    # "MN 12  Mahasihanada Sutta": the number belongs to the reference, and
    # the words after it are a title, not a second reference.
    if head.isalpha() and tail[:1].isdigit():
        num, _, rest = tail.partition(" ")
        head, tail = head + " " + num, rest.strip()
    uid = head.replace(" ", "").replace("\u2013", "-").lower()
    m = UID.search(uid)
    link = dhp_page(m.group(0)) if m and m.group(1) == "dhp" else None
    if link is None and m:
        link = SC + m.group(0)
    return {"rest": False, "ref": head, "label": tail, "link": link}


def _moon_line(r: dict) -> tuple:
    """(big mark, line one, line two) for the header block.

    The four quarters keep the glyphs the printed calendar uses; every other
    day shows its tithi number instead, because inventing a crescent for each
    day would contradict the sheet."""
    tithi, phase = r["tithi"], r["phase"]
    glyph = names.glyph(tithi, "") or "%d" % r["tithi_number"]
    waxing = r["pakkha"] == "sukka"
    day = r["lunar_day"]
    word = "Waxing" if waxing else "Waning"
    one = "%s day %d" % (word, day)
    if phase:
        one += ", %s" % phase
    # Line one already names the phase, so line two carries the observance
    # rather than repeating it: which poya is coming, or which is next.
    poya = dt.date.fromisoformat(r["poya_date"])
    d = dt.date.fromisoformat(r["gregorian"])
    delta = (poya - d).days
    name = r["pali_month_sinhala"]
    poya_word = ("%s poya" % name) if name else "the poya"
    if delta == 0:
        two = "Poya today, %s" % name if name else "Poya today"
    elif delta > 0:
        two = "Full moon in %d day%s, %s" % (
            delta, "" if delta == 1 else "s", poya_word)
    else:
        # Past the poya: say how far, so the line is about the moon and the
        # row below stays the only place that names the next observance.
        two = "Waning, %d day%s past the %s" % (
            -delta, "" if delta == -1 else "s", poya_word)
    return glyph, one, two


def _tilde(path: str) -> str:
    home = os.path.expanduser("~")
    return "~" + path[len(home):] if path.startswith(home) else path


def _short(iso: str) -> str:
    d = dt.date.fromisoformat(iso)
    return "%d %s" % (d.day, d.strftime("%b"))


def _dash(d1: str, d2: str) -> str:
    return "%s to %s" % (_short(d1), _short(d2))


def _uposatha_block(r: dict) -> str:
    today, nxt = r["uposatha_today"], r["next_uposatha"]
    # A poya is already named in the moon block, so the row looks ahead to
    # the next observance instead of saying the same thing twice.
    if today and "poya" not in today["kind"]:
        return "%s today: %s" % (today["glyph"], today["kind"])
    if not nxt:
        return "Not within a year of this date"
    d = dt.date.fromisoformat(r["gregorian"])
    delta = (dt.date.fromisoformat(nxt["date"]) - d).days
    when = "tomorrow" if delta == 1 else "in %d days" % delta
    return "Next %s %s, %s, %s" % (nxt["weekday"], _short(nxt["date"]),
                                   nxt["kind"], when)


def _missed_block(plan: dict, d: dt.date) -> str:
    """A line back to the last reading you actually had, for a skipped day.

    Walks back past rest days and past days the plan never filled, so a
    fortnight away still lands on something to read. It stops at the first
    date of the plan rather than guessing at anything earlier."""
    if not plan:
        return ""
    day, floor = d - dt.timedelta(days=1), min(plan)
    while day >= floor:
        e = plan.get(day)
        if e is not None and not e["rest"] and e["ref"]:
            body = html.escape(e["ref"])
            if e["link"]:
                body = '<a href="%s">%s</a>' % (html.escape(e["link"]), body)
            if e["label"]:
                body += " " + html.escape(e["label"])
            if day == d - dt.timedelta(days=1):
                return '<p class="note">Yesterday: %s.</p>' % body
            return ('<p class="note">Last reading, %s %s: %s.</p>'
                    % (day.strftime("%a"), _short(day.isoformat()), body))
        day -= dt.timedelta(days=1)
    return ""


def _reading_block(plan: dict, d: dt.date, plan_path: str,
                   poya: bool = False) -> str:
    e = plan.get(d)
    missed = _missed_block(plan, d)
    if e is None:
        last = max(plan) if plan else None
        if last and d > last:
            note = ("The plan ends on %s. Add more lines to %s to carry on."
                    % (last.strftime("%-d %B %Y"),
                       html.escape(_tilde(plan_path))))
        else:
            note = ("Add a line for %s to %s to fill this in."
                    % (d.isoformat(), html.escape(_tilde(plan_path))))
        return ('<p class="k">Today\'s reading</p>'
                '<p class="r" style="color:var(--dim)">Nothing scheduled</p>'
                '<p class="note">%s</p>%s' % (note, missed))
    if e["rest"]:
        note = e["label"] or "The plan leaves this day empty on purpose."
        return ('<p class="k">Today\'s reading</p>'
                '<p class="r" style="color:var(--dim)">Rest day</p>'
                '<p class="note">%s</p>%s' % (html.escape(note), missed))
    body = e["ref"]
    if e["link"]:
        body = '<a href="%s">%s</a>' % (e["link"], html.escape(e["ref"]))
    else:
        body = html.escape(e["ref"])
    label = ('<p class="l">%s</p>' % html.escape(e["label"])
             if e["label"] else "")
    # A poya wants a light portion, taken before the day's sitting or walk.
    note = ('<p class="note">A poya: a short reading, then a sit or a walk.</p>'
            if poya else "")
    return ('<p class="k">Today\'s reading</p>'
            '<p class="r">%s</p>%s%s%s' % (body, label, note, missed))


def _week_rows(plan: dict, d: dt.date, site, rule: str) -> str:
    rows = []
    for i in range(7):
        day = d + dt.timedelta(days=i)
        rep = calendar.day_report(day, site, rule)
        up = rep["uposatha_today"]
        mark = up["glyph"] if up else ""
        e = plan.get(day)
        cell = ""
        if e is not None:
            if e["rest"]:
                cell = "rest"
            else:
                cell = e["ref"] + (" " + e["label"] if e["label"] else "")
                cell = html.escape(cell)
                if e["link"]:
                    cell = '<a href="%s">%s</a>' % (html.escape(e["link"]),
                                                   cell)
        rows.append(
            '<tr%s><td class="d">%s %d %s</td><td class="g">%s</td>'
            '<td class="s">%s</td></tr>'
            % (' class="me"' if i == 0 else "",
               day.strftime("%a"), day.day, day.strftime("%b"), mark, cell))
    return ('<div class="week"><p>This week</p><table>'
            + "".join(rows) + "</table></div>")


def render(d: dt.date, site=None, rule: str = "dusk", plan: dict | None = None,
           plan_path: str = PLAN_DEFAULT, served: bool = False,
           sinhala: bool = True) -> str:
    """The HTML card for one civil date."""
    site = site or astro.DEFAULT_SITE
    plan = {} if plan is None else plan
    r = calendar.day_report(d, site, rule)
    glyph, one, two = _moon_line(r)
    prev = d - dt.timedelta(days=1)
    nxt = d + dt.timedelta(days=1)
    if served:
        href = lambda x: "/" + x.isoformat()  # noqa: E731
    else:
        href = lambda x: x.isoformat() + ".html"  # noqa: E731
    si = ""
    if sinhala and r["pali_month_script"]:
        si = ' <span class="si">%s %s</span>' % (
            html.escape(r["pali_month_sinhala"]),
            html.escape(r["pali_month_script"]))
    month = html.escape(("Ādika " if r["adika"] else "") + r["pali_month"])
    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex">
<title>%(longdate)s, Pali calendar</title>
<style>%(css)s</style></head>
<body><main>
<p class="eyebrow">%(site)s &middot; Pali moon calendar</p>
<h1>%(weekday)s<span>%(day)d %(monthname)s %(year)d</span></h1>

<div class="moon"><span class="g%(gclass)s">%(glyph)s</span>
<span class="t"><b>%(one)s</b>%(two)s</span></div>

<dl>
<dt>Pali month</dt><dd>%(palimonth)s%(si)s</dd>
<dt>Buddhist era</dt><dd>BE %(be)d</dd>
<dt>Lunation</dt><dd>%(span)s, poya %(poya)s</dd>
<dt>Uposatha</dt><dd>%(upo)s</dd>
</dl>

<div class="read">%(reading)s</div>
%(week)s

<nav><a href="%(prev)s">&larr; %(prevlabel)s</a><a href="%(today)s">Today</a>
<a href="%(next)s">%(nextlabel)s &rarr;</a></nav>

<footer>One day per screen, not for printing. Dates follow the %(rule)s rule
at %(sitelabel)s (%(lat)s, %(lon)s), and are identical to the printed
calendar and ICS export for the same place. Generated %(stamp)s.</footer>
</main></body></html>
""" % {
        "css": CSS,
        "longdate": r["long_date"],
        "weekday": html.escape(d.strftime("%A")),
        "day": d.day,
        "monthname": d.strftime("%B"),
        "year": d.year,
        "site": html.escape(r["site_label"]),
        "glyph": glyph,
        "gclass": "" if glyph in names.GLYPHS.values() else " n",
        "one": html.escape(one),
        "two": html.escape(two),
        "palimonth": month,
        "si": si,
        "tithi": r["tithi_number"],
        "be": r["buddhist_era"],
        "span": _dash(r["lunation_start"], r["lunation_end"]),
        "poya": _short(r["poya_date"]),
        "upo": html.escape(_uposatha_block(r)),
        "reading": _reading_block(plan, d, plan_path,
                                  poya=r["poya_date"] == r["gregorian"]),
        "week": _week_rows(plan, d, site, rule),
        "prev": href(prev), "next": href(nxt),
        "today": "/" if served else "index.html",
        "prevlabel": html.escape(_short(prev.isoformat())),
        "nextlabel": html.escape(_short(nxt.isoformat())),
        "rule": "sunset" if rule == "dusk" else "phase instant",
        "sitelabel": html.escape(r["site_label"]),
        "lat": "%.4f" % float(site.lat), "lon": "%.4f" % float(site.lon),
        "stamp": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
    }


def write_month(site, rule: str, plan: dict, plan_path: str, year: int,
                out: str, sinhala: bool = True) -> int:
    """One html file per civil date of a year, plus index.html for today."""
    os.makedirs(out, exist_ok=True)
    d, n = dt.date(year, 1, 1), 0
    while d.year == year:
        page = render(d, site, rule, plan, plan_path, sinhala=sinhala)
        with open(os.path.join(out, d.isoformat() + ".html"), "w",
                  encoding="utf-8") as fh:
            fh.write(page)
        d += dt.timedelta(days=1)
        n += 1
    today = dt.date.today()
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(render(today, site, rule, plan, plan_path, sinhala=sinhala))
    return n


def error_page(code: int, message: str, site_label: str = "",
               hint: str = "", heading: str = "No such page",
               kicker: str = "Not found") -> str:
    """A bad address answered in the card's own clothes, not the stdlib stub."""
    eyebrow = html.escape(site_label) + " &middot; Pali moon calendar" \
        if site_label else "Pali moon calendar"
    extra = ""
    if hint:
        extra = '<p class="l">%s</p>' % hint
    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex">
<title>%(code)d, Pali calendar</title>
<style>%(css)s</style></head>
<body><main>
<p class="eyebrow">%(eyebrow)s</p>
<h1>%(heading)s<span>%(code)d</span></h1>

<div class="read"><p class="k">%(kicker)s</p>
<p class="r">%(message)s</p>%(extra)s</div>

<nav><a href="/">&larr; Today</a><a href="/prev">Yesterday</a>
<a href="/next">Tomorrow</a></nav>

<footer>One day per screen, not for printing, drawn from the same engine as the
printed calendar.</footer>
</main></body></html>
""" % {"css": CSS, "code": code, "eyebrow": eyebrow,
       "heading": heading, "kicker": kicker,
       "message": html.escape(message), "extra": extra}


def serve(port: int, site, rule: str, plan: dict, plan_path: str,
          sinhala: bool = True, host: str = "127.0.0.1") -> None:
    from http import HTTPStatus
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    class Handler(BaseHTTPRequestHandler):
        def _card(self):
            """The card for this path, or None when the path is not a day."""
            path = self.path.split("?")[0].strip("/")
            today = dt.date.today()
            try:
                if path in ("", "index.html", "today"):
                    d = today
                elif path in ("next", "prev"):
                    d = today + dt.timedelta(days=1 if path == "next" else -1)
                else:
                    d = dt.date.fromisoformat(path.rstrip(".html"))
            except ValueError:
                return None
            return render(d, site, rule, plan, plan_path, served=True,
                          sinhala=sinhala).encode()

        def _send(self, code, body, write=True):
            self.send_response(code)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if write:
                self.wfile.write(body)

        def do_GET(self):
            body = self._card()
            if body is None:
                self.send_error(404, "There is no day at that address.")
            else:
                self._send(200, body)

        def do_HEAD(self):
            body = self._card()
            if body is None:
                self.send_error(404, "There is no day at that address.")
            else:
                self._send(200, body, write=False)

        def send_error(self, code, message=None, explain=None):
            """Answer in the card, so a mistyped address still looks a page."""
            message = message or HTTPStatus(code).phrase
            heading, kicker, hint = "Something went wrong", "Error", ""
            if code == 404:
                heading, kicker = "No such page", "Not found"
                hint = ('A day is <code>/YYYY-MM-DD</code>, a step is '
                        '<code>/prev</code> or <code>/next</code>, and '
                        '<code>/</code> is today.')
            body = error_page(code, message, site.label, hint,
                              heading, kicker).encode()
            self.send_response(code)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Connection", "close")
            self.end_headers()
            if getattr(self, "command", None) != "HEAD":
                self.wfile.write(body)

        def log_message(self, format, *args):
            sys.stderr.write("%s %s\n"
                             % (self.address_string(), format % args))

    httpd = ThreadingHTTPServer((host, port), Handler)
    print("serving on http://%s:%d/  (%s, %s rule)"
          % (host, port, site.label, rule), file=sys.stderr)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--date", help="YYYY-MM-DD (default today)")
    ap.add_argument("--site", default=None,
                    help="site key, in the same set as pali-calendar --list-sites"
                    " (default %s)" % astro.DEFAULT_SITE.key)
    ap.add_argument("--rule", default="dusk", choices=("dusk", "phase"))
    ap.add_argument("--plan", default=PLAN_DEFAULT)
    ap.add_argument("--out", help="write here instead of stdout "
                    "(with --all, default out/day)")
    ap.add_argument("--all", type=int, metavar="YEAR",
                    help="write one page per day of YEAR into --out")
    ap.add_argument("--serve", type=int, nargs="?", const=8787, metavar="PORT")
    ap.add_argument("--host", default="127.0.0.1", metavar="ADDR",
                    help="address for --serve; 0.0.0.0 reaches the LAN")
    ap.add_argument("--no-sinhala", action="store_true",
                    help="drop the Sinhala script, as on the printed sheets")
    args = ap.parse_args(argv)

    site = astro.get_site(args.site) if args.site else astro.DEFAULT_SITE
    plan = load_plan(args.plan)
    if not plan:
        print("no plan at %s; the page will show no readings" % args.plan,
              file=sys.stderr)

    if args.serve:
        serve(args.serve, site, args.rule, plan, args.plan,
              not args.no_sinhala, args.host)
        return 0
    if args.all:
        out = args.out or "out/day"
        n = write_month(site, args.rule, plan, args.plan, args.all, out,
                        not args.no_sinhala)
        print("wrote %d day pages to %s (serve with: python -m http.server "
              "-d %s)" % (n, out, out))
        return 0
    d = dt.date.fromisoformat(args.date) if args.date else dt.date.today()
    page = render(d, site, args.rule, plan, args.plan,
                  sinhala=not args.no_sinhala)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(page)
        print("wrote %s (%d bytes)" % (args.out, len(page.encode())))
    else:
        sys.stdout.write(page)
    return 0


if __name__ == "__main__":
    sys.exit(main())
