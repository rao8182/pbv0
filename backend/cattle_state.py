"""
PashuBazaar Cattle State
Dataclass representing cattle biological state + factory function.
"""
from dataclasses import dataclass
from datetime import datetime
from constants import (
    BYAAT_ORDER,
    MILK_CAPACITY_ORDER,
    BYAAT_INPUT_MAP,
    LACTATION_INPUT_MAP,
    MILK_CAPACITY_INPUT_MAP,
)


@dataclass
class CattleState:
    """Represents cattle biological state at a point in time."""
    breed: str
    byaat: int
    milk_capacity: int
    days_since_calving: int
    is_pregnant: bool
    months_pregnant: int
    calf_status: int
    calendar_month: int
    is_dry_period: bool = False

    def get_stage_name(self) -> str:
        if self.is_dry_period:
            return 'Dry Period'
        days = self.days_since_calving
        if days < 15:
            return '0-15 Days (Peak)'
        elif days < 30:
            return '15-30 Days (Peak)'
        elif days < 60:
            return '30-60 Days'
        elif days < 90:
            return '60-90 Days'
        else:
            return '90+ Days'

    def get_byaat_name(self) -> str:
        return BYAAT_ORDER[min(self.byaat, 3)]

    def get_milk_capacity_name(self) -> str:
        return MILK_CAPACITY_ORDER[min(self.milk_capacity, 2)]

    def get_calf_status_name(self) -> str:
        if self.calf_status == 2:
            return 'Male Calf'
        elif self.calf_status == 3:
            return 'Female Calf'
        return 'No Calf'


def create_initial_state(
    breed: str,
    byaat: str,
    lactation_stage: str,
    milk_capacity: str,
    pregnancy_status: str,
    calf_status: str,
    start_month: int,
    start_year: int = None
) -> CattleState:
    """Create initial state from user inputs."""
    if start_year is None:
        start_year = datetime.now().year

    byaat_encoded = BYAAT_INPUT_MAP.get(byaat, 0)
    days_since_calving = LACTATION_INPUT_MAP.get(lactation_stage, 15)
    milk_encoded = MILK_CAPACITY_INPUT_MAP.get(milk_capacity, 0)
    is_pregnant = pregnancy_status == 'Pregnant'
    months_pregnant = 5 if is_pregnant else 0
    calf_map = {'Male Calf': 2, 'Female Calf': 3, 'No Calf': 0}
    calf_encoded = calf_map.get(calf_status, 0)
    is_dry = days_since_calving >= 300 and is_pregnant

    state = CattleState(
        breed=breed,
        byaat=byaat_encoded,
        milk_capacity=milk_encoded,
        days_since_calving=days_since_calving,
        is_pregnant=is_pregnant,
        months_pregnant=months_pregnant,
        calf_status=calf_encoded,
        calendar_month=start_month,
        is_dry_period=is_dry
    )
    state.start_year = start_year
    return state
