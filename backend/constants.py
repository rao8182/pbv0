"""
PashuBazaar Constants & Enumerations
Shared across all engine modules.
"""
from enum import IntEnum


class LactationStage(IntEnum):
    """Lactation stages - simplified 5 categories."""
    DAYS_0_15 = 0       # Peak period (fresh)
    DAYS_15_30 = 1      # Peak period (fresh)
    DAYS_30_60 = 2      # -5% from peak
    DAYS_60_90 = 3      # -10% from peak
    DAYS_90_PLUS = 4    # -15% from peak (and continues declining)


LACTATION_STAGE_NAMES = {
    LactationStage.DAYS_0_15: '0-15 Days (Peak)',
    LactationStage.DAYS_15_30: '15-30 Days (Peak)',
    LactationStage.DAYS_30_60: '30-60 Days',
    LactationStage.DAYS_60_90: '60-90 Days',
    LactationStage.DAYS_90_PLUS: '90+ Days'
}

# Mapping for API input - days since calving
LACTATION_INPUT_MAP = {
    '0-15 Days (Peak)': 7,
    '15-30 Days (Peak)': 22,
    '30-60 Days': 45,
    '60-90 Days': 75,
    '90+ Days': 120,
    # Legacy mappings
    'Fresh Calved (0-30 days)': 15,
    '0-15 Days': 7,
    '15-30 Days': 22,
    '30-45 Days': 37,
    '45-60 Days': 52,
    '60-75 Days': 67,
    '75-90 Days': 82,
    '1-3 Months': 60,
    '4-6 Months': 150,
    '7-9 Months': 240,
    '10+ Months': 330
}

# Mapping for milk capacity input
MILK_CAPACITY_INPUT_MAP = {
    '6-8L': 0,
    '8-10L': 1,
    '10-12L': 2,
    '12-14L': 3,
    '14+L': 4,
    # Legacy
    'Up to 10L': 1,
    '10-13L': 2,
    '13-16L': 4,
}

# Mapping for byaat input
BYAAT_INPUT_MAP = {
    '1st': 0,
    '2nd': 1,
    '3rd': 2,
    '4th': 3,
    '5th': 4,
    '6th+': 5,
    '4th+': 3,
}

MILK_CAPACITY_ORDER = ['6-8L', '8-10L', '10-12L', '12-14L', '14+L']
BYAAT_ORDER = ['1st', '2nd', '3rd', '4th', '5th', '6th+']
MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

MONTH_TO_QUARTER = {
    0: 'Q1', 1: 'Q1', 2: 'Q1',
    3: 'Q2', 4: 'Q2', 5: 'Q2',
    6: 'Q3', 7: 'Q3', 8: 'Q3',
    9: 'Q4', 10: 'Q4', 11: 'Q4'
}
