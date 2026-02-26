"""
PashuBazaar Trajectory Engine
Simulates cattle lifecycle progression month-by-month.
"""
import numpy as np
from typing import List, Dict
from datetime import datetime
from constants import MONTHS
from pricing_model import BiologyFirstPricingModel
from cattle_state import CattleState


class TrajectorySimulator:
    """Simulates cattle lifecycle with day-level granularity."""

    CONCEPTION_DAY = 90
    PREGNANCY_DURATION_DAYS = 280
    CALF_WEANING_DAY = 180
    DRY_PERIOD_START_DAY = 300
    DAYS_PER_MONTH = 30

    def __init__(self, pricing_model: BiologyFirstPricingModel = None):
        self.pricing_model = pricing_model or BiologyFirstPricingModel()

    def advance_one_month(self, state: CattleState) -> CattleState:
        """Advance cattle state by one month (~30 days)."""
        if state.is_pregnant and state.months_pregnant >= 9:
            new_byaat = min(state.byaat + 1, 3)
            new_calf = 2 if np.random.random() > 0.5 else 3
            return CattleState(
                breed=state.breed,
                byaat=new_byaat,
                milk_capacity=state.milk_capacity,
                days_since_calving=15,
                is_pregnant=False,
                months_pregnant=0,
                calf_status=new_calf,
                calendar_month=(state.calendar_month + 1) % 12,
                is_dry_period=False
            )

        new_days_since_calving = state.days_since_calving + self.DAYS_PER_MONTH
        new_is_pregnant = state.is_pregnant
        new_months_pregnant = state.months_pregnant

        if not state.is_pregnant and new_days_since_calving >= self.CONCEPTION_DAY and state.days_since_calving < self.CONCEPTION_DAY:
            new_is_pregnant = True
            new_months_pregnant = 1
        elif state.is_pregnant:
            new_months_pregnant = state.months_pregnant + 1

        new_calf_status = state.calf_status
        if new_days_since_calving >= self.CALF_WEANING_DAY:
            new_calf_status = 0

        is_dry = (new_is_pregnant and
                  new_months_pregnant >= 7 and
                  new_days_since_calving >= self.DRY_PERIOD_START_DAY)

        return CattleState(
            breed=state.breed,
            byaat=state.byaat,
            milk_capacity=state.milk_capacity,
            days_since_calving=new_days_since_calving,
            is_pregnant=new_is_pregnant,
            months_pregnant=new_months_pregnant,
            calf_status=new_calf_status,
            calendar_month=(state.calendar_month + 1) % 12,
            is_dry_period=is_dry
        )

    def simulate_trajectory(
        self,
        initial_state: CattleState,
        num_months: int = 12
    ) -> List[Dict]:
        """Simulate n-month trajectory with biology-first pricing."""
        trajectory = []
        current_state = initial_state
        current_year = getattr(initial_state, 'start_year', None) or datetime.now().year
        start_month = initial_state.calendar_month

        for i in range(num_months):
            year_offset = (start_month + i) // 12
            display_year = current_year + year_offset

            lactation_value = self.pricing_model.calculate_lactation_value(
                current_state.days_since_calving,
                current_state.is_dry_period
            )

            price = self.pricing_model.predict_price(
                milk_capacity=current_state.milk_capacity,
                byaat=current_state.byaat,
                days_since_calving=current_state.days_since_calving,
                is_pregnant=current_state.is_pregnant,
                months_pregnant=current_state.months_pregnant,
                calf_status=current_state.calf_status,
                calendar_month=current_state.calendar_month,
                is_dry_period=current_state.is_dry_period
            )

            month_name = MONTHS[current_state.calendar_month]
            year_short = str(display_year)[-2:]
            month_with_year = f"{month_name}'{year_short}"

            trajectory.append({
                'month_number': i + 1,
                'calendar_month': month_name,
                'month_year': month_with_year,
                'year': display_year,
                'price': price,
                'lactation_stage': current_state.get_stage_name(),
                'days_since_calving': current_state.days_since_calving,
                'pregnancy_status': 'Pregnant' if current_state.is_pregnant else 'Not Pregnant',
                'byaat': current_state.get_byaat_name(),
                'calf_status': current_state.get_calf_status_name(),
                'milk_capacity': current_state.get_milk_capacity_name(),
                'is_dry_period': current_state.is_dry_period,
                'months_since_calving': current_state.days_since_calving // 30,
                'months_pregnant': current_state.months_pregnant if current_state.is_pregnant else 0,
                'lactation_value_factor': round(lactation_value, 2)
            })

            current_state = self.advance_one_month(current_state)

        return trajectory
