"""Render the calendar as LaTeX: one grid per Pali month, Gregorian superimposed.

    .venv/bin/python tools/latex_calendar.py 2027 --site huntsville \
        --out ~/Documents/pali-calendar

Writes <stem>.tex and, unless --no-compile is given, compiles it to
<stem>.pdf with lualatex (fontspec, DejaVu, TikZ; no other packages).

Layout: a cover page with the glyph key and the conventions, then two
month grids to a row.  Each grid is one amanta lunar month, running from
the day after its opening new moon to the closing new moon, so the
Gregorian calendar sits inside the Pali month rather than the other way
round.  Every cell carries the Gregorian day number, the lunar day
counted at the site's sunset (the instant the dusk rule uses), and a
Unicode moon glyph on the four uposatha days.

Glyphs follow the US almanac reading, which is also the physical one: the
disc is shaded as the moon looks, so a filled disc is the dark new moon
and an open disc the full moon (names.GLYPHS).
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from datetime import date, timedelta
from string import Template

from pali_calendar import astro, buddhist_era, events_for_year, names

W, H = 1.22, 1.62         # cell size in cm
K_SINGLE = 1.30           # cell scale when the sheet holds one month
PER_ROW = 2               # month grids side by side
WEEKDAYS = ("Su", "Mo", "Tu", "We", "Th", "Fr", "Sa")
GREGORIAN = ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
             "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
# Years whose poya list is officially published and checked by
# tests_gazette.py.  Anything else is computed from the rule.
GAZETTED = (2025, 2026)

PREAMBLE = Template(r"""
\documentclass[11pt]{article}
\usepackage[letterpaper,margin=14mm]{geometry}
\usepackage{fontspec}
\usepackage{tikz}
\usepackage{xcolor}
\usepackage{multicol}
\setmainfont{DejaVu Serif}
\setsansfont{DejaVu Sans}
\newfontfamily\moonfont{DejaVu Sans}
$sinhala
\pagestyle{empty}
\setlength{\parindent}{0pt}
\hyphenpenalty=10000
\exhyphenpenalty=10000
\emergencystretch=3em
\newcommand{\monthrow}[2]{%
  \noindent\begin{minipage}[t]{0.495\textwidth}#1\end{minipage}\hfill
  \begin{minipage}[t]{0.495\textwidth}#2\end{minipage}\par\vspace{6mm}}
\newcommand{\moon}[1]{\moonfont #1}
\newcommand{\uposathafoot}[1]{%
  \par\vspace{0.8mm}\raggedright\hspace*{0pt}%
  {\sffamily\scriptsize\textcolor{black!55}{uposatha}\quad #1\par}}
\begin{document}
""")

# Cover page: title block, glyph key, poya table.
COVER = Template(r"""
\begin{center}
$dedication{\sffamily\bfseries\Huge Pali Moon Calendar}\\[2mm]
{\sffamily\large $site, $year}\\[1mm]
{\sffamily\large Buddhist era $be}\\[6mm]
{\sffamily\small one grid per Pali lunar month, Gregorian dates superimposed}
\end{center}

\vspace{6mm}
{\sffamily\bfseries Moon glyphs}\\[1.5mm]
{\small
\begin{tabular}{@{}ll@{\hspace{10mm}}ll@{}}
\moon{\LARGE ●} new moon & amāvasyā &
\moon{\LARGE ○} full moon & poya\\[1mm]
\moon{\LARGE ◐} first quarter & 8th waxing &
\moon{\LARGE ◑} last quarter & 8th waning\\
\end{tabular}}\\[2.5mm]
{\footnotesize\raggedright A filled disc is the new moon and an open disc the
full moon. The disc is shaded the way the moon really is lit as seen from the
northern hemisphere, which is how United States almanacs print it, so the
symbol reads the same way as the calendar it accompanies.\par}

\vspace{7mm}
{\sffamily\bfseries Poya days in $year}\\[1.5mm]
{\small
$poyas}

\clearpage
""")

# Closing page: how to read the grids, and the conventions behind them.
NOTES = Template(r"""
\clearpage
{\sffamily\bfseries How to read a page}\\[1.5mm]
{\small
\begin{itemize}\setlength{\itemsep}{1.2mm}
\item Each grid is one Pali lunar month, from the day after its opening
  new moon to the closing new moon, so the months tile the year without
  gaps. The header gives the Pali name, the Sinhala name Sri Lankan
  calendars print, the Buddhist year, and the Gregorian span.
\item The Gregorian day number sits in the top left corner of each cell,
  the lunar day at the bottom right. Lunar days run 1 to 15 across the
  waxing fortnight and 1 to 15 across the waning one.
\item Lunar days are counted at the site's sunset, the instant the
  observance rule uses, so a poya day always carries lunar day 15 and
  always matches the ICS export.
\item Uposatha days are the four quarters of each lunar month; the shaded
  cell and the glyph mark them. The full-moon uposatha is the poya
  holiday, and it is the day that names the Pali month.
\end{itemize}}

\vspace{4mm}
{\sffamily\bfseries Conventions}\\[1.5mm]
{\small
\begin{itemize}\setlength{\itemsep}{1.2mm}
\item Observance site: $site, latitude $lat, longitude $lon, timezone $tz.
\item Rule: $rule. $ruletext
\item Buddhist era: BE = CE + 543, rolling to +544 at the Vesākha poya,
  so months before Vesākha in a Gregorian year carry the lower number.
  The document is split at Vesākha for that reason.
\item $source
\end{itemize}}
""")

MONTH_HEAD = Template(r"""
{\sffamily\bfseries\Large $pali}\\[1mm]
{\sffamily\footnotesize $sinhala_rom$sinhala\enspace $span\enspace {\sffamily\footnotesize
BE $be}}\\[2mm]
""")

RULE_TEXT = {
    "dusk": ("the last civil date whose sunset at the site falls inside the "
             "target tithi, which is the Sri Lankan rule applied with local "
             "sunset."),
    "phase": ("the civil date containing the astronomical phase instant, "
              "which is how most US almanacs read the moon."),
}


def _local(dt, site):
    """Civil (local) date of a UTC instant at the observance site."""
    return dt.astimezone(site.tz).date()


def months(year, site, rule):
    """[(lunation, [dates])] for the amanta months whose poya is in `year`."""
    luns, ups = events_for_year(year, site, rule)
    out = []
    for lun in luns:
        start = _local(lun.new_moon_utc, site) + timedelta(days=1)
        end = _local(lun.closing_new_moon_utc, site)
        if end < start:
            continue
        days = [start + timedelta(days=i)
                for i in range((end - start).days + 1)]
        out.append((lun, days, ups))
    return out


def _weeks(days):
    """Rows of 7 slots (Sunday first), None for padding."""
    cells = [None] * ((days[0].weekday() + 1) % 7)
    cells += list(days)
    while len(cells) % 7:
        cells.append(None)
    return [cells[i:i + 7] for i in range(0, len(cells), 7)]


def _tithi_of(d):
    return _TITHI_CACHE.get(d)


def _grid(days, uposatha_by_date, poya_date):
    rows = _weeks(days)
    x = []
    add = x.append
    add(r"\begin{tikzpicture}[x=1cm,y=1cm]")
    for c, lab in enumerate(WEEKDAYS):
        add(r"\node[anchor=south,inner sep=1pt] at (%.3f,0.02)"
            r" {\sffamily\scriptsize %s};" % (c * W + W / 2, lab))
    for r, row in enumerate(rows):
        top = -r * H
        bot = -(r + 1) * H
        for c, d in enumerate(row):
            left = c * W
            right = left + W
            if d is None:
                add(r"\draw[black!12] (%.3f,%.3f) rectangle (%.3f,%.3f);"
                    % (left, bot, right, top))
                continue
            u = uposatha_by_date.get(d)
            fill = "black!10" if d == poya_date else (
                "black!03" if u else "white")
            add(r"\fill[%s] (%.3f,%.3f) rectangle (%.3f,%.3f);"
                % (fill, left, bot, right, top))
            pen = "black!70" if d == poya_date else "black!22"
            add(r"\draw[%s] (%.3f,%.3f) rectangle (%.3f,%.3f);"
                % (pen, left, bot, right, top))
            bold = r"\bfseries" if d == poya_date else ""
            add(r"\node[anchor=north west,inner sep=2pt] at (%.3f,%.3f)"
                r" {\sffamily\small %s %d};"
                % (left + 0.07, top - 0.07, bold, d.day))
            lunar = _tithi_of(d)
            day_no = names.lunar_day(lunar)[1] if lunar is not None else ""
            if u:
                add(r"\node at (%.3f,%.3f) {\moon{\LARGE %s}};"
                    % (left + W / 2, (top + bot) / 2 - 0.10, u.glyph))
            colour = "" if u else r"\color{black!35}"
            add(r"\node[anchor=south east,inner sep=2pt] at (%.3f,%.3f)"
                r" {\sffamily\scriptsize %s %s};"
                % (right - 0.07, bot + 0.04, colour, day_no))
    add(r"\end{tikzpicture}")
    return "\n".join(x)


_TITHI_CACHE = {}


def month_block(lun, days, ups, site, sinhala=True):
    ups_month = [u for u in ups if u.month == lun.name
                 and days[0] <= u.date <= days[-1]]
    by_date = {u.date: u for u in ups_month}
    pair = names.SINHALA_MONTHS.get(lun.name.replace("Ādika ", ""), ("", ""))
    # --no-sinhala drops the script and its font, but keeps the Latin-script
    # name, which is the form English readers already meet (Vesak, Poson).
    sinhala = pair if sinhala else (pair[0], "")
    span = "%d %s %d to %d %s %d" % (
        days[0].day, GREGORIAN[days[0].month - 1], days[0].year,
        days[-1].day, GREGORIAN[days[-1].month - 1], days[-1].year)
    head = MONTH_HEAD.substitute(
        pali=lun.name, span=span, be=buddhist_era(lun.poya_date, site),
        sinhala=(r"{\sinhalafont\normalsize %s}" % sinhala[1]) if sinhala[1] else "",
        sinhala_rom=(sinhala[0] + r"\enspace·\enspace") if sinhala[0] else "")
    body = _grid(days, by_date, lun.poya_date)
    marks = []
    for u in sorted(ups_month, key=lambda u: u.date):
        tag = " %s poya" % lun.name if u.date == lun.poya_date else ""
        marks.append(r"%d\,\moon{\small %s}%s" % (u.date.day, u.glyph, tag))
    foot = (r"\uposathafoot{" + " \\quad ".join(marks) + "}") if marks else ""
    return head + body + "\n" + foot


def _poya_table(poyas):
    """Two-column list of the year's poya days for the cover page."""
    if not poyas:
        return ""
    half = (len(poyas) + 1) // 2
    left, right = poyas[:half], poyas[half:]

    def cells(seq, i):
        if i >= len(seq):
            return "", ""
        name, rom, date = seq[i]
        label = r"\textbf{%s}" % name
        if rom:
            label += r"\enspace{\footnotesize %s}" % rom
        return label, date.strftime("%a %-d %b %Y")

    rows = []
    for i in range(half):
        a = cells(left, i)
        b = cells(right, i)
        rows.append(r"%s & %s & %s & %s\\" % (a[0], a[1], b[0], b[1]))
    return (r"\begin{tabular}{@{}l@{\hspace{4mm}}l@{\hspace{9mm}}l@{\hspace{4mm}}l@{}}"
            + "\n" + "\n".join(rows) + "\n" + r"\end{tabular}")


def build(year, site, rule, from_date=None, sinhala=True):
    """(month blocks, Buddhist year of the first month, Vesākha poya date)."""
    luns = months(year, site, rule)
    if not luns:
        raise SystemExit("no lunations with a poya in %d at %s"
                         % (year, site.label))
    # Cache the sunset tithi for every civil date the grids touch.
    for _, days, _ in luns:
        for d in days:
            if d not in _TITHI_CACHE:
                _TITHI_CACHE[d] = astro.tithi_at_sunset(d, site)[0]

    keep = [m for m in luns
            if from_date is None or m[0].poya_date >= from_date]
    if not keep:
        raise SystemExit("nothing left after --from-date %s" % from_date)
    vesak = next((m[0].poya_date for m in luns if m[0].name == "Vesākha"),
                 None)

    blocks, current_be, be_first = [], None, buddhist_era(keep[0][0].poya_date,
                                                         site)
    be_last, poyas = be_first, []
    for lun, days, ups in keep:
        be = buddhist_era(lun.poya_date, site)
        be_last = be
        if be != current_be:
            label = ("Before Vesākha, BE %d" % be
                     if vesak and lun.poya_date < vesak
                     else "From Vesākha, BE %d" % be)
            blocks.append(("part", label))
            current_be = be
        blocks.append(("month", month_block(lun, days, ups, site, sinhala)))
        rom = names.SINHALA_MONTHS.get(lun.name.replace("Ādika ", ""),
                                       ("", ""))[0]
        poyas.append((lun.name, rom, lun.poya_date))
    return blocks, be_first, be_last, vesak, poyas


def _tex_escape(text):
    """Keep a caller-supplied label from being read as LaTeX."""
    for bad, good in (("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"),
                      ("$", r"\$"), ("#", r"\#"), ("_", r"\_"),
                      ("{", r"\{"), ("}", r"\}"), ("~", r"\textasciitilde{}"),
                      ("^", r"\textasciicircum{}")):
        text = text.replace(bad, good)
    return text


def _cover_dedication(text):
    if not text:
        return ""
    return r"{\sffamily\large prepared for %s}\\[1.5mm]" % _tex_escape(text)


def assemble(site, rule, blocks, be, year, source, poyas=(), dedication="",
             sinhala=True):
    doc = [PREAMBLE.substitute(sinhala=_sinhala_preamble() if sinhala else "")]
    single = sum(1 for k, _ in blocks if k == "month") == 1
    cover = COVER.substitute(
        site=site.label, year=year, be=be, lat=site.lat, lon=site.lon,
        tz=site.tz, rule=rule, ruletext=RULE_TEXT[rule], source=source,
        poyas=_poya_table(list(poyas)),
        dedication=_cover_dedication(dedication))
    if single:
        # One month fits under the key on the same sheet; no page break.
        cover = cover.replace("\\clearpage", "\\vspace{4mm}")
    doc.append(cover)
    row, rows = [], []

    def flush():
        while row:
            cells = [row.pop(0) for _ in range(min(PER_ROW, len(row)))]
            while len(cells) < PER_ROW:
                cells.append("")
            rows.append(r"\monthrow{%s}{%s}" % (cells[0], cells[1]))

    for kind, text in blocks:
        if kind == "part":
            if single:
                continue
            flush()
            rows.append(r"\clearpage")
            rows.append(r"{\sffamily\bfseries\Large %s}\par\vspace{3mm}"
                        % text)
        elif single:
            # One month owns the full text width; no two-up row wrapper.
            rows.append(text)
        else:
            row.append(text)
    flush()
    # drop a leading \clearpage (the cover already ends with one)
    if rows and rows[0] == r"\clearpage":
        rows.pop(0)
    doc.extend(rows)
    doc.append(NOTES.substitute(
        site=site.label, lat=site.lat, lon=site.lon, tz=site.tz,
        rule=rule, ruletext=RULE_TEXT[rule], source=source))
    doc.append(r"\end{document}")
    return "\n".join(doc)


def _sinhala_preamble():
    if shutil.which("fc-match") is None:
        return ""
    probe = subprocess.run(["fc-match", "-f", "%{family}", "Noto Sans Sinhala"],
                           capture_output=True, text=True)
    if "Sinhala" not in (probe.stdout or ""):
        return ""
    return r"\newfontfamily\sinhalafont{Noto Sans Sinhala}"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("year", type=int)
    ap.add_argument("--site", default="colombo")
    ap.add_argument("--rule", default="dusk", choices=("dusk", "phase"))
    ap.add_argument("--out", default="out/latex")
    ap.add_argument("--name", help="output stem (default pali-<year>-<site>)")
    ap.add_argument("--from-date", help="skip months whose poya is before this")
    ap.add_argument("--for", dest="dedication", metavar="NAME",
                    help="print 'prepared for NAME' on the cover")
    ap.add_argument("--no-sinhala", action="store_true",
                    help="omit Sinhala script and its romanisation entirely")
    ap.add_argument("--no-compile", action="store_true")
    args = ap.parse_args(argv)

    site = astro.get_site(args.site)
    stem = args.name or "pali-%d-%s-%s" % (args.year, site.key, args.rule)
    cut = date.fromisoformat(args.from_date) if args.from_date else None
    show_si = not args.no_sinhala
    blocks, be_first, be_last, _, poyas = build(args.year, site, args.rule,
                                                cut, show_si)
    nm = sum(1 for k, _ in blocks if k == "month")
    if nm == 1:
        # A lone month gets the whole sheet, so enlarge the cells.
        global W, H
        W, H = W * K_SINGLE, H * K_SINGLE
        blocks, be_first, be_last, _, poyas = build(args.year, site, args.rule,
                                                    cut, show_si)
    source = ("Poya dates for %s have not been gazetted yet; they come from "
              "the rule above, which reproduces the official %s lists."
              % (args.year, " and ".join(str(y) for y in GAZETTED))
              if args.year not in GAZETTED else
              "Poya dates for %d are the published Gazette list, which the "
              "engine reproduces exactly (tests\\_gazette.py)." % args.year)
    tex = assemble(site, args.rule, blocks,
                   str(be_first) if be_first == be_last
                   else "%d to %d" % (be_first, be_last),
                   args.year, source, poyas, args.dedication or "", show_si)

    os.makedirs(args.out, exist_ok=True)
    texpath = os.path.join(args.out, stem + ".tex")
    with open(texpath, "w", encoding="utf-8") as fh:
        fh.write(tex)
    print("wrote %s (%d bytes, %d month grids)"
          % (texpath, len(tex.encode()), nm))
    if args.no_compile:
        return 0
    engine = "lualatex"
    if shutil.which(engine) is None:
        print("lualatex not found; source only", file=sys.stderr)
        return 1
    for _ in range(2):  # second pass settles page numbers and fonts
        r = subprocess.run([engine, "-interaction=nonstopmode",
                            "-halt-on-error", "-output-directory", args.out,
                            texpath], capture_output=True, text=True)
        if r.returncode != 0:
            print(r.stdout[-3000:])
            return r.returncode
    pdf = os.path.join(args.out, stem + ".pdf")
    print("wrote %s (%d bytes)" % (pdf, os.path.getsize(pdf)))
    log = os.path.join(args.out, stem + ".log")
    try:
        with open(log, encoding="utf-8", errors="replace") as fh:
            missing = [l for l in fh if "Missing character" in l]
    except OSError:
        missing = []
    if missing:
        print("WARNING: %d missing glyphs" % len(missing), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
