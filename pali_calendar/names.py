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
