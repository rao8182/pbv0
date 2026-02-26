"""
PashuBazaar Biology-First Pricing Model
Core price calculation engine. All factors contribute to price - no flatlines.
"""
from constants import MONTH_TO_QUARTER


class BiologyFirstPricingModel:
    """
    Pricing model ensuring ALL factors contribute to price variations.

    Formula:
    PRICE = BASE x MILK x BYAAT x CALF x LACTATION x SEASONAL x ANTICIPATION + PREGNANCY
    """

    BASE_PRICE = 65000
    MIN_PRICE = 65000

    MILK_CAPACITY_MULTIPLIERS = {
        0: 1.00,  # 6-8L
        1: 1.20,  # 8-10L
        2: 1.40,  # 10-12L
        3: 1.60,  # 12-14L
        4: 1.80,  # 14+L
    }

    BYAAT_MULTIPLIERS = {
        0: 1.00,
        1: 1.05,
        2: 1.1025,
        3: 1.1025,
        4: 0.992,
        5: 0.893,
    }

    CALF_MULTIPLIERS = {
        0: 1.00,
        2: 1.05,
        3: 1.10,
    }

    QUARTERLY_MULTIPLIERS = {
        'Q3': 1.00,
        'Q4': 1.10,
        'Q1': 1.21,
        'Q2': 1.331,
    }

    MONTHLY_SEASONAL_FACTORS = {
        0: 1.06, 1: 1.08, 2: 1.10,
        3: 1.12, 4: 1.10, 5: 1.06,
        6: 1.02, 7: 1.00, 8: 1.01,
        9: 1.03, 10: 1.04, 11: 1.05,
    }

    LACTATION_VALUE_CURVE = {
        0: 1.00, 15: 1.00, 29: 1.00,
        30: 0.95, 60: 0.90, 90: 0.85,
        120: 0.80, 150: 0.75, 180: 0.72,
        210: 0.68, 240: 0.65, 270: 0.62,
        300: 0.60, 330: 0.60,
    }

    PREGNANCY_PREMIUM_BASE = 12000

    def get_quarter(self, calendar_month: int) -> str:
        return MONTH_TO_QUARTER.get(calendar_month, 'Q1')

    def calculate_lactation_value(self, days_since_calving: int, is_dry_period: bool = False) -> float:
        if is_dry_period:
            return 0.60

        sorted_days = sorted(self.LACTATION_VALUE_CURVE.keys())
        lower_day = 0
        upper_day = sorted_days[-1]

        for d in sorted_days:
            if d <= days_since_calving:
                lower_day = d
            if d >= days_since_calving:
                upper_day = d
                break

        if lower_day == upper_day:
            return self.LACTATION_VALUE_CURVE[lower_day]

        lower_value = self.LACTATION_VALUE_CURVE[lower_day]
        upper_value = self.LACTATION_VALUE_CURVE[upper_day]
        t = (days_since_calving - lower_day) / (upper_day - lower_day)
        return lower_value + t * (upper_value - lower_value)

    def calculate_pregnancy_premium(self, is_pregnant: bool, months_pregnant: int) -> int:
        if not is_pregnant:
            return 0
        if months_pregnant <= 2:
            return int(self.PREGNANCY_PREMIUM_BASE * 0.4)
        elif months_pregnant <= 4:
            return int(self.PREGNANCY_PREMIUM_BASE * 0.6)
        elif months_pregnant <= 6:
            return int(self.PREGNANCY_PREMIUM_BASE * 0.8)
        elif months_pregnant <= 7:
            return int(self.PREGNANCY_PREMIUM_BASE * 1.0)
        elif months_pregnant <= 8:
            return int(self.PREGNANCY_PREMIUM_BASE * 1.3)
        else:
            return int(self.PREGNANCY_PREMIUM_BASE * 1.5)

    def calculate_calving_anticipation(self, is_pregnant: bool, months_pregnant: int, is_dry_period: bool) -> float:
        if not is_pregnant:
            return 1.0
        if months_pregnant >= 8:
            return 1.05
        elif months_pregnant >= 7:
            return 1.03
        elif is_dry_period and months_pregnant >= 6:
            return 1.02
        return 1.0

    def predict_price(
        self,
        milk_capacity: int,
        byaat: int,
        days_since_calving: int,
        is_pregnant: bool,
        months_pregnant: int,
        calf_status: int,
        calendar_month: int,
        is_dry_period: bool = False
    ) -> int:
        milk_mult = self.MILK_CAPACITY_MULTIPLIERS.get(milk_capacity, 1.0)
        byaat_mult = self.BYAAT_MULTIPLIERS.get(min(byaat, 5), 0.893)
        calf_mult = self.CALF_MULTIPLIERS.get(calf_status, 1.0)
        lactation_value = self.calculate_lactation_value(days_since_calving, is_dry_period)
        seasonal_mult = self.MONTHLY_SEASONAL_FACTORS.get(calendar_month, 1.0)
        anticipation_mult = self.calculate_calving_anticipation(is_pregnant, months_pregnant, is_dry_period)
        pregnancy_premium = self.calculate_pregnancy_premium(is_pregnant, months_pregnant)

        price = (self.BASE_PRICE * milk_mult * byaat_mult * calf_mult *
                 lactation_value * seasonal_mult * anticipation_mult) + pregnancy_premium

        return int(round(price, -3))
