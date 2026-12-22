"""pali-calendar: Sri Lankan Buddhist calendar in Pali terms.

Uposatha days (8th waxing, full, 8th waning, new) computed with an
astronomical ephemeris, civil dates placed by the Gazette-validated
Colombo-sunset rule, months named in Pali, years in the Sri Lankan
Buddhist era (CE + 543, +544 from the Vesakha poya).
"""
from .calendar import (
    Lunation, Uposatha, events_for_year, buddhist_era, table,
    KNOWN_DEVIATIONS,
)

__version__ = "0.1.0"
