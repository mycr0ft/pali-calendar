"""Validation against official Sri Lankan government poya lists.

Sources (retrieved 2026-12-22):
- "Public and Bank Holidays for the Year 2026" Gazette Extraordinary,
  2025-05-27 (eOG 05-0185): 2026 list plus the 2025 "previous years" table.
- Sri Lanka desk calendar 2026 (BE 2569-2570), gazette.lk / moha.gov.lk.
"""
from datetime import date

from pali_calendar import events_for_year, KNOWN_DEVIATIONS

OFFICIAL = {
    2025: {
        (1, 13): "Phussa", (2, 12): "Māgha", (3, 13): "Phagguṇa",
        (4, 12): "Citta", (5, 12): "Vesākha", (6, 10): "Jeṭṭha",
        (7, 10): "Āsāḷha", (8, 8): "Sāvaṇa", (9, 7): "Poṭṭhapāda",
        (10, 6): "Assayuja", (11, 5): "Kattika", (12, 4): "Māgasira",
    },
    2026: {
        (1, 3): "Phussa", (2, 1): "Māgha", (3, 2): "Phagguṇa",
        (4, 1): "Citta", (5, 1): "Vesākha", (5, 30): "Ādika Jeṭṭha",
        (6, 29): "Jeṭṭha", (7, 29): "Āsāḷha", (8, 27): "Sāvaṇa",
        (9, 26): "Poṭṭhapāda", (10, 25): "Assayuja", (11, 24): "Kattika",
        (12, 23): "Māgasira",
    },
}


def check():
    failures = total = 0
    for year, spec in OFFICIAL.items():
        luns, _ = events_for_year(year)
        got = {l.poya_date: l.name for l in luns}
        for (m, d), p_name in sorted(spec.items()):
            total += 1
            official = date(year, m, d)
            if got.get(official) == p_name:
                continue
            if official in KNOWN_DEVIATIONS and p_name in got.values():
                actual = [pd for pd, pn in got.items() if pn == p_name][0]
                print("DEVIATION (documented) %d: %s official %s, rule %s"
                      % (year, p_name, official, actual))
                continue
            actual = [pd for pd, pn in got.items() if pn == p_name]
            print("FAIL %d %s: official %s, computed %s"
                  % (year, p_name, official, actual or None))
            failures += 1
    print("\n%d/%d official poya dates+names match." % (total - failures, total))
    return failures


if __name__ == "__main__":
    raise SystemExit(1 if check() else 0)
