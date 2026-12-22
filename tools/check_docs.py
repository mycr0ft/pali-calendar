"""Check the documentation's hand-written tables against the engine, and
flag em-dashes (which the author treats as an AI tell)."""
import re

from pali_calendar import astro, events_for_year

MON = {m: i for i, m in enumerate(
    "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}
with open("CALENDAR_CALCULATIONS.md", encoding="utf-8") as _fh:
    doc = _fh.read()

# --- appendix table -------------------------------------------------------
rows = re.findall(r"^    (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) "
                  r"(\d{2})  \w{3}  ", doc, re.M)
appendix = sorted("2026-%02d-%s" % (MON[m], d) for m, d in rows)
_, ups = events_for_year(2026, astro.SITES["birmingham"], "phase")
engine = sorted(u.date.isoformat() for u in ups)
print("appendix rows: %d  engine uposathas: %d  match: %s"
      % (len(appendix), len(engine), appendix == engine))
if appendix != engine:
    print("  missing from appendix:", [d for d in engine if d not in appendix])
    print("  extra in appendix    :", [d for d in appendix if d not in engine])

# --- dusk difference list -------------------------------------------------
import sys
dusk = {l.name: l.poya_date for l in
        events_for_year(2026, astro.SITES["birmingham"], "dusk")[0]}
phase = {l.name: l.poya_date for l in
         events_for_year(2026, astro.SITES["birmingham"], "phase")[0]}

sec = doc.split('Under `rule="dusk"`', 1)[1].split("Run `tools/compare_sites.py", 1)[0]
alt = "|".join(re.escape(n).replace(r"\ ", r"\s+")
               for n in sorted(phase, key=len, reverse=True))
listed = {}
for m in re.finditer(r"(%s)\s+(?=(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|"
                     r"Nov|Dec) \d{2})" % alt, sec):
    name = re.sub(r"\s+", " ", m.group(1))
    md = re.match(r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) (\d{2})",
                  sec[m.end():]).groups()
    listed[name] = md
if len(listed) != 13:
    print("dusk table parse: expected 13 poyas, got %d (%s)"
          % (len(listed), sorted(listed)))
    sys.exit(1)
bad = []
for name, (mon, day) in listed.items():
    want = "2026-%02d-%02d" % (MON[mon], int(day))
    if dusk[name].isoformat() != want:
        bad.append((name, "%s %s" % (mon, day), dusk[name].isoformat()))
print("dusk rows checked:", len(listed), "mismatches:", bad or "none")

# --- verdict --------------------------------------------------------------
fail = bool(bad) or appendix != engine or not listed
for path in ("README.md", "CALENDAR_CALCULATIONS.md"):
    with open(path, encoding="utf-8") as _fh:
        txt = _fh.read()
    hits = [l for l in txt.splitlines() if "\u2014" in l]
    print("%s: em-dashes %d" % (path, len(hits)))
    for h in hits[:12]:
        print("   ", h.strip()[:110])
    if hits:
        fail = True

print("DOCS OK" if not fail else "DOCS FAILURES PRESENT")
sys.exit(1 if fail else 0)