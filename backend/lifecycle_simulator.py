"""
PashuBazaar ML Price Prediction Engine
Biological Lifecycle Simulator Module

Implements deterministic biological progression rules for cattle:
- Lactation stage progression
- Pregnancy progression and calving
- Milk yield decline curves
"""
import numpy as np
from dataclasses import dataclass, field
from typing import List, Optional, Tuple
from enum import IntEnum


class LactationStage(IntEnum):
    """Lactation stages with ordinal encoding."""
    FRESH_CALVED = 0      # 0-30 days
    MONTHS_1_3 = 1        # 1-3 months
    MONTHS_4_6 = 2        # 4-6 months
    MONTHS_7_9 = 3        # 7-9 months
    MONTHS_10_PLUS = 4    # 10+ months / approaching dry


class CalfStatus(IntEnum):
    """Calf status encoding."""
    NO_CALF = 0
    MALE_CALF = 2
    FEMALE_CALF = 3


LACTATION_STAGE_NAMES = {
    LactationStage.FRESH_CALVED: 'Fresh Calved (0–30 days)',
    LactationStage.MONTHS_1_3: '1–3 Months',
    LactationStage.MONTHS_4_6: '4–6 Months',
    LactationStage.MONTHS_7_9: '7–9 Months',
    LactationStage.MONTHS_10_PLUS: '10+ Months'
}

MILK_CAPACITY_ORDER = ['Up to 10L', '10–13L', '13–16L']
BYAAT_ORDER = ['1st', '2nd', '3rd', '4th+']


@dataclass
class CattleState:
    """
    Represents the biological state of a cattle at a point in time.
    """
    breed: str
    byaat: int  # 0-3 (1st, 2nd, 3rd, 4th+)
    lactation_stage: int  # 0-4
    months_since_calving: int  # Actual months count
    milk_capacity: int  # 0-2 (Up to 10L, 10-13L, 13-16L)
    is_pregnant: bool
    months_pregnant: int  # 0-9
    calf_status: int  # 0, 2, 3
    calendar_month: int  # 0-11
    
    # Derived/computed fields
    is_dry_period: bool = False
    effective_milk_capacity: int = field(init=False)
    
    def __post_init__(self):
        self.effective_milk_capacity = self._calculate_effective_milk()
        self.is_dry_period = self._check_dry_period()
    
    def _calculate_effective_milk(self) -> int:
        """
        Calculate effective milk capacity considering lactation decline.
        Peak milk is around months 2-3, then gradual decline.
        """
        base_capacity = self.milk_capacity
        
        # Milk yield curve (relative to peak)
        # Peak at months 2-3, then decline
        if self.months_since_calving <= 1:
            # Just calved, building up
            factor = 0.85
        elif self.months_since_calving <= 3:
            # Peak production
            factor = 1.0
        elif self.months_since_calving <= 6:
            # Slight decline
            factor = 0.9
        elif self.months_since_calving <= 9:
            # Moderate decline
            factor = 0.75
        else:
            # Approaching dry, significant decline
            factor = 0.5
        
        # For dry period, no milk
        if self.is_dry_period:
            return 0
        
        # Capacity might drop to lower tier
        if factor < 0.7 and base_capacity > 0:
            return max(0, base_capacity - 1)
        
        return base_capacity
    
    def _check_dry_period(self) -> bool:
        """
        Check if cattle is in dry period (2 months before calving).
        """
        if self.is_pregnant and self.months_pregnant >= 7:
            return True
        if self.months_since_calving >= 10 and self.is_pregnant:
            return True
        return False
    
    def to_feature_dict(self, breed_encoded: int = 0, pashu_type_encoded: int = 0) -> dict:
        """
        Convert state to feature dictionary for ML model.
        """
        return {
            'breed_encoded': breed_encoded,
            'pashu_type_encoded': pashu_type_encoded,
            'byaat_encoded': self.byaat,
            'lactation_stage_encoded': self.lactation_stage,
            'milk_capacity_encoded': self.effective_milk_capacity,
            'is_pregnant': int(self.is_pregnant),
            'calf_status_encoded': self.calf_status,
            'month_sin': np.sin(2 * np.pi * self.calendar_month / 12),
            'month_cos': np.cos(2 * np.pi * self.calendar_month / 12),
            'month_num': self.calendar_month
        }
    
    def get_stage_name(self) -> str:
        """Get human-readable lactation stage name."""
        return LACTATION_STAGE_NAMES.get(self.lactation_stage, 'Unknown')
    
    def get_byaat_name(self) -> str:
        """Get human-readable byaat name."""
        return BYAAT_ORDER[min(self.byaat, 3)]
    
    def get_milk_capacity_name(self) -> str:
        """Get human-readable milk capacity."""
        return MILK_CAPACITY_ORDER[min(self.effective_milk_capacity, 2)]
    
    def get_calf_status_name(self) -> str:
        """Get human-readable calf status."""
        if self.calf_status == CalfStatus.MALE_CALF:
            return 'Male Calf'
        elif self.calf_status == CalfStatus.FEMALE_CALF:
            return 'Female Calf'
        return 'No Calf'


class LifecycleSimulator:
    """
    Simulates cattle biological lifecycle progression over time.
    
    Key biological rules:
    1. Lactation progresses through stages over 10-12 months
    2. Pregnancy occurs 2-4 months after calving
    3. Pregnancy lasts 9-10 months
    4. Calving resets lactation and increments byaat
    5. Milk yield peaks at 2-3 months, then declines
    """
    
    # Configuration constants
    CONCEPTION_WINDOW_START = 2  # Months after calving
    CONCEPTION_WINDOW_END = 4    # Months after calving
    PREGNANCY_DURATION = 9       # Months
    CALF_WEANING_MONTH = 6       # Months when calf is typically sold/weaned
    
    def __init__(self, conception_month: int = 3):
        """
        Args:
            conception_month: Month after calving when conception typically occurs
        """
        self.conception_month = conception_month
    
    def _update_lactation_stage(self, months_since_calving: int) -> int:
        """
        Determine lactation stage based on months since calving.
        """
        if months_since_calving < 1:
            return LactationStage.FRESH_CALVED
        elif months_since_calving < 4:
            return LactationStage.MONTHS_1_3
        elif months_since_calving < 7:
            return LactationStage.MONTHS_4_6
        elif months_since_calving < 10:
            return LactationStage.MONTHS_7_9
        else:
            return LactationStage.MONTHS_10_PLUS
    
    def _should_conceive(self, state: CattleState) -> bool:
        """
        Determine if cattle should conceive this month.
        """
        if state.is_pregnant:
            return False
        
        # Conception happens within window after calving
        return state.months_since_calving == self.conception_month
    
    def _should_calve(self, state: CattleState) -> bool:
        """
        Determine if cattle should calve this month.
        """
        return state.is_pregnant and state.months_pregnant >= self.PREGNANCY_DURATION
    
    def _update_calf_status(self, state: CattleState, just_calved: bool) -> int:
        """
        Update calf status based on lifecycle.
        """
        if just_calved:
            # New calf born - alternate sex for simulation
            return CalfStatus.MALE_CALF if np.random.random() > 0.5 else CalfStatus.FEMALE_CALF
        
        # Calf is weaned/sold after ~6 months
        if state.months_since_calving >= self.CALF_WEANING_MONTH:
            return CalfStatus.NO_CALF
        
        return state.calf_status
    
    def advance_one_month(self, state: CattleState) -> CattleState:
        """
        Advance cattle state by one month.
        
        Returns:
            New CattleState after one month of progression
        """
        # Check for calving first
        just_calved = self._should_calve(state)
        
        if just_calved:
            # Calving occurs - reset cycle
            new_byaat = min(state.byaat + 1, 3)  # Cap at 4th+
            new_calf_status = self._update_calf_status(state, just_calved=True)
            
            return CattleState(
                breed=state.breed,
                byaat=new_byaat,
                lactation_stage=LactationStage.FRESH_CALVED,
                months_since_calving=0,
                milk_capacity=state.milk_capacity,  # Base capacity stays same
                is_pregnant=False,
                months_pregnant=0,
                calf_status=new_calf_status,
                calendar_month=(state.calendar_month + 1) % 12
            )
        
        # Normal month progression
        new_months_since_calving = state.months_since_calving + 1
        new_lactation_stage = self._update_lactation_stage(new_months_since_calving)
        
        # Check for conception
        new_is_pregnant = state.is_pregnant or self._should_conceive(state)
        new_months_pregnant = (state.months_pregnant + 1) if state.is_pregnant else (1 if new_is_pregnant else 0)
        
        # Update calf status
        new_calf_status = self._update_calf_status(state, just_calved=False)
        
        return CattleState(
            breed=state.breed,
            byaat=state.byaat,
            lactation_stage=new_lactation_stage,
            months_since_calving=new_months_since_calving,
            milk_capacity=state.milk_capacity,
            is_pregnant=new_is_pregnant,
            months_pregnant=new_months_pregnant,
            calf_status=new_calf_status,
            calendar_month=(state.calendar_month + 1) % 12
        )
    
    def simulate_trajectory(
        self, 
        initial_state: CattleState, 
        num_months: int = 12
    ) -> List[CattleState]:
        """
        Simulate cattle lifecycle for multiple months.
        
        Args:
            initial_state: Starting biological state
            num_months: Number of months to simulate
            
        Returns:
            List of CattleState objects for each month
        """
        trajectory = [initial_state]
        current_state = initial_state
        
        for _ in range(num_months - 1):
            current_state = self.advance_one_month(current_state)
            trajectory.append(current_state)
        
        return trajectory


def create_initial_state(
    breed: str,
    byaat: str,
    lactation_stage: str,
    milk_capacity: str,
    pregnancy_status: str,
    calf_status: str,
    start_month: int
) -> CattleState:
    """
    Create initial CattleState from user input strings.
    
    Args:
        breed: Breed name (e.g., 'Murrah')
        byaat: Byaat string (e.g., '1st', '2nd')
        lactation_stage: Lactation stage string
        milk_capacity: Milk capacity string
        pregnancy_status: 'Pregnant' or 'Not Pregnant'
        calf_status: 'Male Calf', 'Female Calf', or 'No Calf'
        start_month: Starting calendar month (0-11)
        
    Returns:
        CattleState object
    """
    # Parse byaat
    byaat_map = {b: i for i, b in enumerate(BYAAT_ORDER)}
    byaat_encoded = byaat_map.get(byaat, 0)
    
    # Parse lactation stage
    lactation_map = {
        'Fresh Calved (0–30 days)': (LactationStage.FRESH_CALVED, 0),
        '1–3 Months': (LactationStage.MONTHS_1_3, 2),
        '4–6 Months': (LactationStage.MONTHS_4_6, 5),
        '7–9 Months': (LactationStage.MONTHS_7_9, 8),
        '10+ Months': (LactationStage.MONTHS_10_PLUS, 11)
    }
    lactation_encoded, months_since = lactation_map.get(
        lactation_stage, 
        (LactationStage.FRESH_CALVED, 0)
    )
    
    # Parse milk capacity
    milk_map = {m: i for i, m in enumerate(MILK_CAPACITY_ORDER)}
    milk_encoded = milk_map.get(milk_capacity, 0)
    
    # Parse pregnancy
    is_pregnant = pregnancy_status == 'Pregnant'
    # Estimate months pregnant based on lactation stage
    months_pregnant = 5 if is_pregnant else 0  # Assume mid-pregnancy if pregnant
    
    # Parse calf status
    calf_map = {'Male Calf': CalfStatus.MALE_CALF, 'Female Calf': CalfStatus.FEMALE_CALF, 'No Calf': CalfStatus.NO_CALF}
    calf_encoded = calf_map.get(calf_status, CalfStatus.NO_CALF)
    
    return CattleState(
        breed=breed,
        byaat=byaat_encoded,
        lactation_stage=lactation_encoded,
        months_since_calving=months_since,
        milk_capacity=milk_encoded,
        is_pregnant=is_pregnant,
        months_pregnant=months_pregnant,
        calf_status=calf_encoded,
        calendar_month=start_month
    )


# Test
if __name__ == "__main__":
    # Test lifecycle simulation
    print("Testing Lifecycle Simulator")
    print("=" * 50)
    
    initial = create_initial_state(
        breed='Murrah',
        byaat='1st',
        lactation_stage='Fresh Calved (0–30 days)',
        milk_capacity='Up to 10L',
        pregnancy_status='Not Pregnant',
        calf_status='Male Calf',
        start_month=1  # February
    )
    
    simulator = LifecycleSimulator(conception_month=3)
    trajectory = simulator.simulate_trajectory(initial, num_months=12)
    
    months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
    
    for i, state in enumerate(trajectory):
        print(f"Month {i+1} ({months[state.calendar_month]}): "
              f"{state.get_stage_name()[:15]:15s} | "
              f"{'Pregnant' if state.is_pregnant else 'Not Preg':10s} | "
              f"Byaat: {state.get_byaat_name()} | "
              f"Milk: {state.get_milk_capacity_name()} | "
              f"{'DRY' if state.is_dry_period else ''}")
