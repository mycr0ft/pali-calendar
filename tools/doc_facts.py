"""Regenerate every number quoted in CALENDAR_CALCULATIONS.md.

    .venv/bin/python tools/doc_facts.py

Takes about half a minute: the last two sections scan 1900-2100.  If any
number here changes, a number in the document is stale.
"""
from collections import Counter
from datetime import date

from pali_calendar import astro, events_for_year

MON = {m: i for i, m in enumerate(
    "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}

# --- timeanddate.com/moon/phases/usa/birmingham?year=2026 ---------------
TAD = """Jan 3 Jan 10 Jan 18 Jan 25
Feb 1 Feb 9 Feb 17 Feb 24
Mar 3 Mar 11 Mar 18 Mar 25
Apr 1 Apr 9 Apr 17 Apr 23
May 1 May 9 May 16 May 23
May 31 Jun 8 Jun 14 Jun 21
Jun 29 Jul 7 Jul 14 Jul 21
Jul 29 Aug 5 Aug 12 Aug 19
Aug 27 Sep 4 Sep 10 Sep 18
Sep 26 Oct 3 Oct 10 Oct 18
Oct 25 Nov 1 Nov 9 Nov 17
Nov 24 Dec 1 Dec 8 Dec 16
Dec 23 Dec 30"""
tad = []
for line in TAD.splitlines():
    tok = line.split()
    for i in range(0, len(tok), 2):
        tad.append("%d-%02d-%02d" % (2026, MON[tok[i]], int(tok[i + 1])))

_, ups = events_for_year(2026, astro.SITES["birmingham"], "phase")
ours = [u.date.isoformat() for u in ups]
print("[timeanddate] printed %d, engine %d, identical=%s"
      % (len(tad), len(ours), tad == ours))

print("[composition] 2026 phase uposatha tithis:", dict(sorted(
    Counter(u.tithi for u in ups).items())))

l = next(l for l in events_for_year(2026)[0] if l.name == "Vesākha")
sl, ml, _ = astro.ecliptic_longitudes(l.new_moon_utc)
print("[vesakha] opening new moon %s UTC, tropical sun %.2f, ayanamsha %.3f, "
      "sidereal %.2f"
      % (l.new_moon_utc.isoformat()[:16], sl, astro.ayanamsha(l.new_moon_utc),
         (sl - astro.ayanamsha(l.new_moon_utc)) % 360))
print("[vesakha] full moon %s UTC" % l.full_moon_utc.isoformat()[:16])

print("[dusk] tithi at sunset, 2026-04-30 and 2026-05-01")
for key in ("colombo", "birmingham", "denver"):
    s = astro.SITES[key]
    for d in (date(2026, 4, 30), date(2026, 5, 1)):
        th, sett = astro.tithi_at_sunset(d, s)
        print("   %-10s %s %s tithi %2d" % (key, d, s.local_str(sett, "%H:%M"), th))

print("[phussa] 2026-01-02 / 03 and the full-moon geometry")
for key in ("colombo", "birmingham"):
    s = astro.SITES[key]
    for d in (date(2026, 1, 2), date(2026, 1, 3)):
        th, sett = astro.tithi_at_sunset(d, s)
        print("   %-10s %s %s tithi %2d" % (key, d, s.local_str(sett, "%H:%M"), th))
import ephem
d = ephem.Date("2026/01/03 10:02:00")
print("   separation %.2f deg" % (float(ephem.separation(ephem.Sun(d), ephem.Moon(d)))
                                  * 57.29577951308232))
ph = next(x for x in events_for_year(2026)[0] if x.name == "Phussa")
sl, ml, _ = astro.ecliptic_longitudes(ph.full_moon_utc)
ay = astro.ayanamsha(ph.full_moon_utc)
msid = (ml - ay) % 360
NAK = ("Aśvinī Bharaṇī Kṛttikā Rohiṇī Mṛgaśirā Ārdrā Punarvasu Puṣya Āśleṣā "
       "Maghā Pūrvaphālgunī Uttaraphālgunī Hasta Citrā Svātī Viśākhā Anurādhā "
       "Jyeṣṭhā Mūla Pūrvāṣāḍhā Uttarāṣāḍhā Śravaṇa Śatabhiṣā Pūrvabhādrapadā "
       "Uttarabhādrapadā Revatī").split()
print("   full moon moon-sidereal %.2f -> %s" % (msid, NAK[int(msid // (360 / 27))]))
print("   opening new moon sun-sidereal %.2f"
      % ((astro.ecliptic_longitudes(ph.new_moon_utc)[0] - ay) % 360))

print("[ksaya] 2027-05-04..08 colombo dusk tithis")
for i in range(4, 9):
    d = date(2027, 5, i)
    th, sett = astro.tithi_at_sunset(d, astro.SITES["colombo"])
    print("   %s %s tithi %2d"
          % (d, astro.SITES["colombo"].local_str(sett, "%H:%M"), th))

# --- one pass over 1900-2100 -------------------------------------------
site = astro.SITES["colombo"]
d0 = date(2025, 9, 1)
dusk = {}
for i in range(560):
    dd = date.fromordinal(d0.toordinal() + i)
    dusk[dd] = astro.tithi_at_sunset(dd, site)[0]
targets = {7, 14, 22, 29}
direct = ksaya = 0
dates = sorted(dusk)
for i in range(len(dates) - 1):
    a, b = dates[i], dates[i + 1]
    th, nxt = dusk[a], dusk[b]
    if th in targets and nxt != th:
        direct += a.year == 2026
    elif 1 < (nxt - th) % 30 <= 3:
        for k in range(1, (nxt - th) % 30):
            if (th + k) % 30 in targets:
                ksaya += b.year == 2026
print("[branch] colombo 2026: %d direct, %d compressed" % (direct, ksaya))

vesak, april, adhika_vesakha = [], 0, []
for y in range(1900, 2101):
    luns = events_for_year(y)[0]
    v = next((x for x in luns if x.name == "Vesākha"), None)
    if v:
        vesak.append((v.poya_date.month, v.poya_date.day, y))
        april += v.poya_date.month == 4
    if any(x.name == "Ādika Vesākha" for x in luns):
        adhika_vesakha.append(y)
print("[vesak spread] earliest day-of-year %s, latest %s, April years %d"
      % (min(vesak), max(vesak), april))
print("[adhika vesakha] %s" % adhika_vesakha)

print("[smoke]")
for y in (1900, 1995, 2033, 2050, 2500):
    luns, ups = events_for_year(y)
    print("   %d lunations %d uposathas %d adhika %s"
          % (y, len(luns), len(ups), [x.name for x in luns if x.adika]))
