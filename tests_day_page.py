#!/usr/bin/env python3
"""Gate for the day page: one screen per day, plan pairing, markup.

Loads a small plan written here, renders cards for a handful of dates, and
checks the parts a reader would notice: the Gregorian date, the Pali month,
the moon line, the reading that the plan deals for that day, the link that a
sutta reference earns, and that --no-sinhala really removes the script. Also
starts the server on a spare port and asks it for two dates, because a page
that renders but does not serve is not the feature.

    .venv/bin/python tests_day_page.py
"""

import os
import re
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import date

# Same rule as the other gates: no personal sites.json, so the run means the
# same thing on a workstation and on CI.
_cfg = os.path.join(tempfile.mkdtemp(), "sites.json")
with open(_cfg, "w", encoding="utf-8") as _fh:
    _fh.write("{}")
os.environ["PALI_SITES"] = _cfg

_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_ROOT, "tools"))

import day_page  # noqa: E402
from pali_calendar import astro  # noqa: E402

PLAN = """\
# a plan small enough to reason about
@start 2027-05-18
2027-05-19  -  poya, keep the day for practice
MN 12  Mahasihanada Sutta, the great lion's roar
AN 5.57  Upajjhatthana Sutta, the five subjects
SN 56.11  Dhammacakkappavattana Sutta, setting the wheel rolling
"""

# The same shape, but the poya keeps a light reading instead of going empty.
DHP_PLAN = """\
@start 2027-05-18
2027-05-19  Dhp 19-24  Yamakavagga and Appamadavagga, Pairs and Diligence
MN 12  Mahasihanada Sutta, the great lion's roar
"""


def plan_file(text):
    path = os.path.join(tempfile.mkdtemp(), "plan.txt")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return path


def main():
    checks = 0
    fails = []

    def check(cond, msg):
        nonlocal checks
        checks += 1
        if not cond:
            fails.append(msg)

    # The plan: a pinned rest day takes its date, and the undated lines are
    # dealt one per day from @start, stepping over the pinned day.
    plan = day_page.load_plan(plan_file(PLAN))
    check(len(plan) == 4, "plan dealt %d entries, want 4" % len(plan))
    rest = [d for d, e in plan.items() if e["rest"]]
    check(rest == [date(2027, 5, 19)], "rest day landed on %s" % rest)
    check(plan[date(2027, 5, 18)]["ref"] == "MN 12",
          "18 May got %r, want MN 12" % plan[date(2027, 5, 18)]["ref"])
    check(plan[date(2027, 5, 20)]["ref"] == "AN 5.57",
          "the day after the poya got %r, want AN 5.57"
          % plan[date(2027, 5, 20)]["ref"])
    check(plan[date(2027, 5, 21)]["ref"] == "SN 56.11",
          "21 May got %r, want SN 56.11" % plan[date(2027, 5, 21)]["ref"])
    check(plan[date(2027, 5, 18)]["label"].startswith("Mahasihanada"),
          "the sutta title was lost: %r" % plan[date(2027, 5, 18)]["label"])
    check(plan[date(2027, 5, 18)]["link"].endswith("mn12"),
          "MN 12 did not earn a link: %r" % plan[date(2027, 5, 18)]["link"])
    check(plan[date(2027, 5, 20)]["link"].endswith("an5.57"),
          "AN 5.57 did not earn a link: %r" % plan[date(2027, 5, 20)]["link"])

    # The Saṃyutta pages a run of short suttas as one discourse and writes the
    # span with an en dash, which has to reach SuttaCentral as a hyphen.
    span = day_page._entry("SN 12.72\u201381  Causes and Conditions")
    check(span["ref"] == "SN 12.72\u201381",
          "the range reference came back as %r" % span["ref"])
    check(span["link"] == "https://suttacentral.net/sn12.72-81",
          "the range did not earn a link: %r" % span["link"])

    # A poya carries Dhammapada verses, and SuttaCentral pages the verses by
    # vagga, so the link goes to the chapter that holds the first verse.
    for ref, want in (("Dhp 1-6", "dhp1-20"),
                      ("Dhp 19-24", "dhp1-20"),
                      ("Dhp 383-423", "dhp383-423"),
                      ("Dhp 21", "dhp21-32")):
        e = day_page._entry(ref + "  Yamakavagga, Pairs")
        check(e["link"] == "https://suttacentral.net/" + want,
              "%s linked to %r, want %s" % (ref, e["link"], want))

    # An empty or missing plan is a page with no readings, not a crash.
    check(day_page.load_plan("/nonexistent/plan.txt") == {},
          "a missing plan did not fall back to empty")

    site = astro.SITES["colombo"]
    path = plan_file(PLAN)
    card = day_page.render(date(2027, 5, 18), site, "dusk", plan, path)
    want_day = date(2027, 5, 18).strftime("%A")
    for want in ("18", "May", "2027", "Ves", "MN 12", want_day):
        check(want in card, "the card for 18 May 2027 lacks %r" % want)
    check(card.count("<html") == 1 and card.rstrip().endswith("</html>"),
          "the card is not one whole document")
    check("\u2014" not in card, "the card carries an em-dash")
    check(re.search(r'class="g"', card) is not None,
          "the big moon mark has no glyph on a half-moon day")
    check("https://suttacentral.net/mn12" in card,
          "the reading is not linked in the week table")

    poya = day_page.render(date(2027, 5, 19), site, "dusk", plan, path)
    check("Rest day" in poya, "the pinned rest day did not render as a rest day")
    check("keep the day for practice" in poya, "the rest day lost its note")
    check("\u25cb" in poya, "the poya card lost its full-moon glyph")

    # A poya with verses says so, and an ordinary day does not borrow the line.
    dhp_plan = day_page.load_plan(plan_file(DHP_PLAN))
    poya = day_page.render(date(2027, 5, 19), site, "dusk", dhp_plan,
                           plan_file(DHP_PLAN))
    check("Dhp 19-24" in poya, "the poya card lost its verses")
    check("Yamakavagga" in poya, "the poya card lost the vagga name")
    check("https://suttacentral.net/dhp1-20" in poya,
          "the verses are not linked to the vagga page")
    check("A poya" in poya, "the poya card has no note about the light reading")

    # A missed day still has a way back. The card names the last reading the
    # plan actually filled, stepping over a rest day rather than pointing at
    # it, and the first day of the plan invents nothing before it.
    after_rest = day_page.render(date(2027, 5, 20), site, "dusk", plan, path)
    check("Last reading, Tue 18 May:" in after_rest,
          "the day after a rest day lost the way back to 18 May")
    check("https://suttacentral.net/mn12" in after_rest,
          "the last reading before the rest day is not linked")
    day_after = day_page.render(date(2027, 5, 21), site, "dusk", plan, path)
    check("Yesterday:" in day_after, "yesterday's reading is not named")
    check("https://suttacentral.net/an5.57" in day_after,
          "yesterday's reading is not linked")
    first = day_page.render(date(2027, 5, 18), site, "dusk", plan, path)
    check("Yesterday:" not in first and "Last reading," not in first,
          "the first day of the plan invented a reading before it")
    ordinary = day_page.render(date(2027, 5, 18), site, "dusk", dhp_plan,
                               plan_file(DHP_PLAN))
    check("A poya" not in ordinary,
          "an ordinary day borrowed the poya note")

    # Past the end of the plan the card says so rather than pretending.
    late = day_page.render(date(2027, 8, 1), site, "dusk", plan, path)
    check("Nothing scheduled" in late, "an unplanned day claimed a reading")
    check("The plan ends on 21 May 2027" in late,
          "the card after the plan ends does not say when the plan ended")

    # --no-sinhala drops the script and keeps the Latin-script month name.
    plain = day_page.render(date(2027, 5, 18), site, "dusk", plan, path,
                            sinhala=False)
    check(not re.search(r"[\u0d80-\u0dff]", plain),
          "--no-sinhala left Sinhala script behind")
    check("Ves" in plain, "--no-sinhala dropped the month name as well")
    check(re.search(r"[\u0d80-\u0dff]", card) is not None,
          "the default card lost the Sinhala script")

    # The commands the README prints carry no --site, so the default has to
    # resolve on its own. A Site object is not a key, and defaulting the
    # option to astro.DEFAULT_SITE once made every documented command die.
    out = subprocess.run(
        [sys.executable, os.path.join(_ROOT, "tools", "day_page.py"),
         "--plan", path, "--date", "2027-05-18"],
        capture_output=True, text=True)
    check(out.returncode == 0,
          "day_page.py without --site exited %d: %s"
          % (out.returncode, out.stderr.strip()[-200:]))
    check("MN 12" in out.stdout,
          "day_page.py without --site did not render 18 May 2027")
    check(astro.get_site(astro.DEFAULT_SITE) is astro.DEFAULT_SITE,
          "get_site did not pass a Site object straight through")

    # A year written for a static host: every page present, index.html for
    # today, and a Today link that resolves inside the dump even when the
    # dump year is not this year.
    import glob
    dump = os.path.join(tempfile.mkdtemp(), "day")
    n = day_page.write_month(site, "dusk", plan, path, 2027, dump)
    check(n == 365, "the 2027 batch wrote %d pages, want 365" % n)
    files = glob.glob(os.path.join(dump, "*.html"))
    check(len(files) == 366, "the dump holds %d html files, want 365 + index"
          % len(files))
    with open(os.path.join(dump, "index.html"), encoding="utf-8") as fh:
        check(date.today().strftime("%A") in fh.read(),
              "index.html is not today's card")
    with open(os.path.join(dump, "2027-05-19.html"), encoding="utf-8") as fh:
        page = fh.read()
    for link in re.findall(r'href="([^"/:]+\.html)"', page):
        check(os.path.exists(os.path.join(dump, link)),
              "the static page links %r, which is not in the dump" % link)

    # The server, on a port the kernel hands us, for two dates and a 404.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    proc = subprocess.Popen(
        [sys.executable, os.path.join(_ROOT, "tools", "day_page.py"),
         "--plan", path, "--site", "colombo", "--serve", str(port)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        base = "http://127.0.0.1:%d" % port
        body = None
        for _ in range(40):
            try:
                body = urllib.request.urlopen(base + "/2027-05-18",
                                              timeout=2).read().decode()
                break
            except OSError:
                time.sleep(0.1)
        check(body is not None, "the server never answered")
        if body:
            check("MN 12" in body, "the served card lost its reading")
            check('href="/2027-05-17"' in body,
                  "the served card does not step back to the day before")
        check(urllib.request.urlopen(base + "/", timeout=2).status == 200,
              "the root path did not serve today")
        try:
            urllib.request.urlopen(base + "/nonsense", timeout=2)
            check(False, "a nonsense path was served instead of a 404")
        except urllib.error.HTTPError as exc:
            check(exc.code == 404, "a nonsense path gave %d, want 404" % exc.code)
            page = exc.read().decode()
            check(exc.headers.get("Content-Type") == "text/html; charset=utf-8",
                  "the 404 did not come back as html")
            check("--bg:#f6f4ef" in page and "No such page" in page,
                  "the 404 is bare, not dressed in the card's css")
            check('href="/"' in page, "the 404 offers no way back to today")
    finally:
        proc.terminate()
        proc.wait(timeout=5)

    print("%d checks, %d failures" % (checks, len(fails)))
    for f in fails:
        print("  FAIL %s" % f)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
