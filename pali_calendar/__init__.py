"""pali-calendar: Sri Lankan Buddhist calendar in Pali terms.

Uposatha days (8th waxing, full, 8th waning, new) computed with an
astronomical ephemeris, civil dates placed by the sun-at-dusk rule
validated against the official Gazette poya lists at Colombo and
recomputed locally for any registered observance site, months named in
Pali, years in the Sri Lankan Buddhist era (CE + 543, +544 from the
Vesakha poya).
"""
from .astro import SITES, Site, get_site
from .calendar import (
    Lunation, Uposatha, events_for_year, buddhist_era, table,
    KNOWN_DEVIATIONS,
)

__version__ = "0.2.0"
