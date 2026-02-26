"""
PashuBazaar Full Lifecycle Engine
Generates complete biological lifecycle price trajectory from birth to 10+ years.
"""
from typing import List, Dict, Tuple
from pricing_model import BiologyFirstPricingModel


class FullLifecycleEngine:
    """Full lifecycle from birth through multiple byaats."""

    PUBERTY_AGE = 24
    FIRST_CALVING_AGE = 33
    CALVING_INTERVAL = 14
    LACTATION_DURATION = 10
    DRY_PERIOD = 2
    PREGNANCY_DURATION = 9

    BIRTH_VALUE_FACTOR = 0.15
    WEANING_VALUE_FACTOR = 0.25
    YEARLING_VALUE_FACTOR = 0.40
    HEIFER_VALUE_FACTOR = 0.60
    PRE_BREEDING_FACTOR = 0.75
    PREGNANT_HEIFER_PEAK = 0.90

    BYAAT_PEAK_MULTIPLIERS = {
        1: 1.00, 2: 1.08, 3: 1.12, 4: 1.10,
        5: 1.00, 6: 0.90, 7: 0.80,
    }

    AGING_DECLINE_PER_YEAR = 0.05

    def __init__(self, pricing_model: BiologyFirstPricingModel):
        self.pricing_model = pricing_model

    def generate_full_lifecycle(
        self,
        breed: str = 'Murrah',
        milk_capacity: int = 2,
        max_byaats: int = 4,
        include_growth_phase: bool = True,
        seasonal_overlay: bool = True,
        calf_gender_impact: int = 0
    ) -> Dict:
        lifecycle_data = []
        events = []
        base_peak = self.pricing_model.BASE_PRICE * self.pricing_model.MILK_CAPACITY_MULTIPLIERS.get(milk_capacity, 1.4)
        current_month = 0

        if include_growth_phase:
            growth_data, growth_events = self._generate_growth_phase(base_peak, seasonal_overlay)
            lifecycle_data.extend(growth_data)
            events.extend(growth_events)
            current_month = self.FIRST_CALVING_AGE

        for byaat_num in range(1, max_byaats + 1):
            byaat_data, byaat_events = self._generate_byaat_cycle(
                base_peak=base_peak,
                byaat_num=byaat_num,
                start_age_months=current_month,
                milk_capacity=milk_capacity,
                calf_gender=calf_gender_impact,
                seasonal_overlay=seasonal_overlay
            )
            lifecycle_data.extend(byaat_data)
            events.extend(byaat_events)
            current_month += self.CALVING_INTERVAL

        insights = self._generate_insights(lifecycle_data, events, max_byaats)

        return {
            'lifecycle_data': lifecycle_data,
            'events': events,
            'insights': insights,
            'config': {
                'breed': breed,
                'milk_capacity': milk_capacity,
                'max_byaats': max_byaats,
                'total_months': current_month
            }
        }

    def _generate_growth_phase(self, base_peak: float, seasonal_overlay: bool) -> Tuple[List, List]:
        data = []
        events = []

        events.append({
            'age_months': 0, 'type': 'birth',
            'label': 'Birth', 'description': 'Calf born'
        })

        growth_stages = [
            (0, self.BIRTH_VALUE_FACTOR, 'Newborn'),
            (3, 0.20, 'Young Calf'),
            (6, self.WEANING_VALUE_FACTOR, 'Weaning'),
            (9, 0.32, 'Growing'),
            (12, self.YEARLING_VALUE_FACTOR, 'Yearling'),
            (15, 0.50, 'Sub-adult'),
            (18, self.HEIFER_VALUE_FACTOR, 'Heifer'),
            (21, 0.68, 'Pre-breeding'),
            (24, self.PRE_BREEDING_FACTOR, 'Breeding Age'),
            (27, 0.82, 'Early Pregnancy'),
            (30, 0.88, 'Mid Pregnancy'),
            (33, self.PREGNANT_HEIFER_PEAK, 'Near Calving'),
        ]

        events.append({
            'age_months': self.PUBERTY_AGE, 'type': 'puberty',
            'label': 'Breeding Maturity', 'description': 'Heifer ready for first breeding'
        })
        events.append({
            'age_months': self.PUBERTY_AGE + 1, 'type': 'pregnancy_start',
            'label': 'First Pregnancy', 'description': 'Heifer conceived'
        })

        for i, (age, factor, stage) in enumerate(growth_stages):
            if i < len(growth_stages) - 1:
                next_age, next_factor, _ = growth_stages[i + 1]
                for month in range(age, next_age):
                    t = (month - age) / (next_age - age)
                    interpolated_factor = factor + t * (next_factor - factor)
                    seasonal_mult = 1.0
                    if seasonal_overlay:
                        seasonal_mult = self.pricing_model.MONTHLY_SEASONAL_FACTORS.get(month % 12, 1.0)
                    price = int(base_peak * interpolated_factor * seasonal_mult)

                    data.append({
                        'age_months': month, 'price': price, 'byaat': 0,
                        'phase': 'growth', 'stage': stage if month == age else f'{stage} (growing)',
                        'is_pregnant': month >= self.PUBERTY_AGE + 1,
                        'months_pregnant': max(0, month - self.PUBERTY_AGE - 1) if month >= self.PUBERTY_AGE + 1 else 0,
                        'is_lactating': False, 'is_dry': False, 'lactation_day': 0,
                        'value_factor': round(interpolated_factor, 2),
                        'seasonal_factor': round(seasonal_mult, 2)
                    })

        return data, events

    def _generate_byaat_cycle(
        self, base_peak, byaat_num, start_age_months, milk_capacity, calf_gender, seasonal_overlay
    ) -> Tuple[List, List]:
        data = []
        events = []
        byaat_mult = self.BYAAT_PEAK_MULTIPLIERS.get(byaat_num, 0.80)
        calf_mult = self.pricing_model.CALF_MULTIPLIERS.get(calf_gender, 1.0)
        byaat_peak = base_peak * byaat_mult * calf_mult

        ordinal = lambda n: f"{n}{'st' if n == 1 else 'nd' if n == 2 else 'rd' if n == 3 else 'th'}"

        events.append({
            'age_months': start_age_months, 'type': 'calving',
            'label': f'{ordinal(byaat_num)} Calving',
            'description': f'Byaat {byaat_num} - Fresh calved',
            'byaat': byaat_num, 'peak_price': int(byaat_peak)
        })

        for month_in_cycle in range(self.LACTATION_DURATION):
            age = start_age_months + month_in_cycle
            days_since_calving = month_in_cycle * 30
            lactation_value = self.pricing_model.calculate_lactation_value(days_since_calving, False)
            is_pregnant = month_in_cycle >= 3
            months_pregnant = month_in_cycle - 3 if is_pregnant else 0

            if month_in_cycle == 3:
                events.append({
                    'age_months': age, 'type': 'pregnancy_start',
                    'label': 'Conception',
                    'description': f'Pregnant during {ordinal(byaat_num)} byaat',
                    'byaat': byaat_num
                })

            seasonal_mult = 1.0
            if seasonal_overlay:
                seasonal_mult = self.pricing_model.MONTHLY_SEASONAL_FACTORS.get(age % 12, 1.0)

            preg_premium = 0
            if is_pregnant:
                preg_premium = self.pricing_model.calculate_pregnancy_premium(True, months_pregnant)

            price = int(byaat_peak * lactation_value * seasonal_mult) + preg_premium

            if days_since_calving < 30:
                stage = 'Peak Lactation (0-30d)'
            elif days_since_calving < 60:
                stage = 'Early Lactation (30-60d)'
            elif days_since_calving < 120:
                stage = 'Mid Lactation (60-120d)'
            elif days_since_calving < 240:
                stage = 'Late Lactation (120-240d)'
            else:
                stage = 'End Lactation (240+d)'

            data.append({
                'age_months': age, 'price': price, 'byaat': byaat_num,
                'phase': 'lactation', 'stage': stage,
                'is_pregnant': is_pregnant, 'months_pregnant': months_pregnant,
                'is_lactating': True, 'is_dry': False,
                'lactation_day': days_since_calving,
                'value_factor': round(lactation_value, 2),
                'seasonal_factor': round(seasonal_mult, 2),
                'byaat_multiplier': round(byaat_mult, 2),
                'pregnancy_premium': preg_premium
            })

        # Dry period
        dry_start_age = start_age_months + self.LACTATION_DURATION
        events.append({
            'age_months': dry_start_age, 'type': 'dry_period',
            'label': 'Dry Period',
            'description': 'Resting before next calving',
            'byaat': byaat_num
        })

        for month_in_dry in range(self.DRY_PERIOD + 2):
            age = dry_start_age + month_in_dry
            dry_value = 0.60
            anticipation_bonus = 0.05 * month_in_dry
            months_pregnant = 7 + month_in_dry
            preg_premium = self.pricing_model.calculate_pregnancy_premium(True, min(months_pregnant, 9))
            anticipation_mult = self.pricing_model.calculate_calving_anticipation(True, min(months_pregnant, 9), True)
            seasonal_mult = 1.0
            if seasonal_overlay:
                seasonal_mult = self.pricing_model.MONTHLY_SEASONAL_FACTORS.get(age % 12, 1.0)

            price = int(byaat_peak * (dry_value + anticipation_bonus) * seasonal_mult * anticipation_mult) + preg_premium

            data.append({
                'age_months': age, 'price': price, 'byaat': byaat_num,
                'phase': 'dry', 'stage': f'Dry Period (M{month_in_dry + 1})',
                'is_pregnant': True, 'months_pregnant': months_pregnant,
                'is_lactating': False, 'is_dry': True, 'lactation_day': 0,
                'value_factor': round(dry_value + anticipation_bonus, 2),
                'seasonal_factor': round(seasonal_mult, 2),
                'byaat_multiplier': round(byaat_mult, 2),
                'pregnancy_premium': preg_premium
            })

        return data, events

    def _generate_insights(self, lifecycle_data: List, events: List, max_byaats: int) -> Dict:
        byaat_peaks = {}
        for d in lifecycle_data:
            byaat = d['byaat']
            if byaat > 0:
                if byaat not in byaat_peaks or d['price'] > byaat_peaks[byaat]['price']:
                    byaat_peaks[byaat] = d

        max_price_data = max(lifecycle_data, key=lambda x: x['price'])
        min_price_data = min(lifecycle_data, key=lambda x: x['price'])
        most_profitable_byaat = max(byaat_peaks.keys(), key=lambda b: byaat_peaks[b]['price']) if byaat_peaks else 1

        diminishing_point = None
        for byaat in range(2, max_byaats + 1):
            if byaat in byaat_peaks and byaat - 1 in byaat_peaks:
                if byaat_peaks[byaat]['price'] < byaat_peaks[byaat - 1]['price']:
                    diminishing_point = byaat
                    break

        ordinal = lambda n: f"{n}{'st' if n == 1 else 'nd' if n == 2 else 'rd' if n == 3 else 'th'}"

        return {
            'highest_lifetime_price': max_price_data['price'],
            'highest_lifetime_age': max_price_data['age_months'],
            'highest_lifetime_byaat': max_price_data['byaat'],
            'lowest_lifetime_price': min_price_data['price'],
            'most_profitable_byaat': most_profitable_byaat,
            'most_profitable_peak': byaat_peaks.get(most_profitable_byaat, {}).get('price', 0),
            'byaat_peaks': {b: {'price': d['price'], 'age_months': d['age_months']} for b, d in byaat_peaks.items()},
            'diminishing_returns_byaat': diminishing_point,
            'ideal_sell_windows': [
                {
                    'byaat': b,
                    'optimal_age_months': d['age_months'],
                    'optimal_price': d['price'],
                    'window': f"Month {d['age_months']} (0-30 days after {ordinal(b)} calving)"
                }
                for b, d in byaat_peaks.items()
            ]
        }

    def generate_comparison_data(
        self, breed: str = 'Murrah', milk_capacity: int = 2, max_byaats: int = 4
    ) -> Dict:
        comparison = {}
        base_peak = self.pricing_model.BASE_PRICE * self.pricing_model.MILK_CAPACITY_MULTIPLIERS.get(milk_capacity, 1.4)
        ordinal = lambda n: f"{n}{'st' if n == 1 else 'nd' if n == 2 else 'rd' if n == 3 else 'th'}"

        for byaat_num in range(1, max_byaats + 1):
            byaat_mult = self.BYAAT_PEAK_MULTIPLIERS.get(byaat_num, 0.80)
            byaat_peak = base_peak * byaat_mult
            cycle_data = []

            for month_in_cycle in range(self.CALVING_INTERVAL):
                if month_in_cycle < self.LACTATION_DURATION:
                    days_since_calving = month_in_cycle * 30
                    lactation_value = self.pricing_model.calculate_lactation_value(days_since_calving, False)
                    price = int(byaat_peak * lactation_value)
                    phase = 'lactation'
                else:
                    dry_month = month_in_cycle - self.LACTATION_DURATION
                    dry_value = 0.60 + (0.05 * dry_month)
                    price = int(byaat_peak * dry_value)
                    phase = 'dry'

                cycle_data.append({
                    'month_in_cycle': month_in_cycle,
                    'price': price,
                    'phase': phase
                })

            comparison[f'byaat_{byaat_num}'] = {
                'label': f'{ordinal(byaat_num)} Byaat',
                'peak_price': int(byaat_peak),
                'multiplier': byaat_mult,
                'data': cycle_data
            }

        return comparison

    def generate_ai_lifecycle_explanation(self, insights: Dict, breed: str) -> str:
        most_profitable = insights['most_profitable_byaat']
        peak_price = insights['most_profitable_peak']
        diminishing = insights.get('diminishing_returns_byaat')
        ordinal = lambda n: f"{n}{'st' if n == 1 else 'nd' if n == 2 else 'rd' if n == 3 else 'th'}"

        explanation = f"""**{breed} Ka Full Lifecycle Analysis**

**Sabse Important Baat:**
Aapki {breed} ki sabse zyada value **{ordinal(most_profitable)} byaat** mein hogi - peak price Rs {peak_price:,}!

**Byaat-wise Value Pattern:**
- **1st Byaat**: First-time mother, buyer ko uncertainty hai -> baseline price
- **2nd Byaat**: Proven producer, milk quality established -> +5-8% premium
- **3rd Byaat**: Peak maturity, best milk yield -> +10-12% premium (BEST VALUE)
- **4th Byaat**: Still strong, slight decline starting -> +8-10% premium
- **5th+ Byaat**: Aging factor kicks in -> prices start declining

**Kab Bechein (Ideal Sell Windows):**
Har byaat mein **0-30 days fresh calved** = PEAK price window
- Buyer ko full lactation cycle milta hai
- New calf ka value included
- Maximum ROI opportunity

**Long-term Holding Strategy:**
"""

        if diminishing:
            explanation += f"""
Warning: **Diminishing Returns**: {ordinal(diminishing)} byaat ke baad prices decline hone lagti hain
- Agar 3rd byaat tak peak price mila -> consider selling
- 5th byaat ke baad sharp decline expected"""
        else:
            explanation += """
Good News: 4th byaat tak stable returns expected
- Long-term holding profitable hai agar maintenance cost low hai
- Quality breeding se har byaat mein acchi price milegi"""

        explanation += """

**Pro Tip:**
2nd ya 3rd byaat mein fresh calved buffalo bechna = MAXIMUM PROFIT
Kyunki buyer ko proven animal milti hai + full lactation ahead!"""

        return explanation
