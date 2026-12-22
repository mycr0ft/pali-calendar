"""Pali names used by the Sri Lankan Buddhist calendar.

Sri Lankan poya names (Bak, Vesak, Poson, Esala, ...) are Sinhala renderings
of these Pali month names; this project uses the Pali forms directly.

Month <-> nakshatra anchor (amanta scheme): a lunation is named after the
nakshatra the moon occupies at its full moon.  Nakshatra index 0 = Asvini
(the anchor for Assayuja), each spanning 13deg20' of sidereal longitude.
"""

# Ordered by the lunisolar year, starting at Citta.
MONTHS = [
    "Citta",       # Sinhala: Bak
    "Vesākha",     # Vesak
    "Jeṭṭha",      # Poson
    "Āsāḷha",      # Esala   (vassa begins the day after)
    "Sāvaṇa",      # Nikini
    "Poṭṭhapāda",  # Binara
    "Assayuja",    # Vap     (pavāraṇā / end of vassa)
    "Kattika",     # Il
    "Māgasira",    # Unduvap
    "Phussa",      # Duruthu
    "Māgha",       # Navam
    "Phagguṇa",    # Medin
]

# nakshatra index (0 = Asvini) -> month name
NAKSHATRA_TO_MONTH = {
    0: "Assayuja",     # Asvini
    2: "Kattika",      # Krttika
    4: "Māgasira",     # Mrgasiras
    7: "Phussa",       # Pusya
    9: "Māgha",        # Magha
    10: "Phagguṇa",    # Purvaphalguni
    13: "Citta",       # Citra
    15: "Vesākha",     # Visakha
    17: "Jeṭṭha",      # Jyestha
    19: "Āsāḷha",      # Purvasadha
    21: "Sāvaṇa",      # Sravana
    24: "Poṭṭhapāda",  # Purvabhadrapada
}

# Vinaya uposatha: 8th and 15th of each paksa (tithi index = day - 1).
UPOSATHA_TITHIS = {
    7: "aṭṭhamī (8th waxing)",
    14: "pāṭimokkha uposatha, full moon (poya)",
    22: "aṭṭhamī (8th waning)",
    29: "pāṭimokkha uposatha, new moon",
}

# Pali month -> (Sinhala transliteration, Sinhala script).  The Sinhala
# names are the ones printed on Sri Lankan calendars; the Pali forms above
# are what this project computes with.
SINHALA_MONTHS = {
    "Citta":      ("Bak",       "බක්"),
    "Vesākha":    ("Vesak",     "වෙසක්"),
    "Jeṭṭha":     ("Poson",     "පොසොන්"),
    "Āsāḷha":     ("Esala",     "ඇසළ"),
    "Sāvaṇa":     ("Nikini",    "නිකිණි"),
    "Poṭṭhapāda": ("Binara",    "බිනර"),
    "Assayuja":   ("Vap",       "වප්"),
    "Kattika":    ("Il",        "ඉල්"),
    "Māgasira":   ("Unduvap",   "උඳුවප්"),
    "Phussa":     ("Duruthu",   "දුරුතු"),
    "Māgha":      ("Navam",     "නවම්"),
    "Phagguṇa":   ("Medin",     "මැදින්"),
}

# Unicode moon-phase glyphs in the US almanac reading, which is also the
# physical one: the disc is shaded the way the moon looks, so a filled
# disc is the dark (new) moon and an open disc the full moon.  Keyed by
# tithi index, matching UPOSATHA_TITHIS.
GLYPHS = {7: "\u25d0", 14: "\u25cb", 22: "\u25d1", 29: "\u25cf"}
PHASE_NAMES = {7: "first quarter", 14: "full moon",
               22: "last quarter", 29: "new moon"}
# Short column label for tabular output.
GLYPH_COLUMN = ("", "\u25d0", "\u25cb", "\u25d1", "\u25cf")


def glyph(tithi, default=" "):
    """Unicode phase glyph for a tithi index, or `default`."""
    return GLYPHS.get(tithi, default)


def phase_name(tithi):
    return PHASE_NAMES.get(tithi, "")


def lunar_day(tithi):
    """(pakkha, day) for a tithi index: sukka 1-15, kanha 1-15."""
    return ("sukka", tithi + 1) if tithi < 15 else ("kanha", tithi - 14)

