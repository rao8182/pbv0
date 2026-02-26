"""
PashuBazaar ML Price Prediction Engine v3
Biology-First Pricing Model - Module Facade

This file re-exports all classes from the decomposed modules for backward compatibility.
The actual logic resides in:
  - constants.py: Enums, mappings, shared constants
  - pricing_model.py: BiologyFirstPricingModel (core price formula)
  - cattle_state.py: CattleState dataclass + create_initial_state
  - trajectory_engine.py: TrajectorySimulator (month-by-month simulation)
  - roi_engine.py: ROICalculator (3-layer ROI intelligence)
  - lifecycle_engine.py: FullLifecycleEngine (birth-to-old-age lifecycle)
  - explainer.py: BiologyFirstExplainer (Hinglish explanations)
"""

# Re-export all public symbols so server.py imports remain unchanged
from constants import (
    LactationStage,
    LACTATION_STAGE_NAMES,
    LACTATION_INPUT_MAP,
    MILK_CAPACITY_INPUT_MAP,
    BYAAT_INPUT_MAP,
    MILK_CAPACITY_ORDER,
    BYAAT_ORDER,
    MONTHS,
    MONTH_TO_QUARTER,
)
from pricing_model import BiologyFirstPricingModel
from cattle_state import CattleState, create_initial_state
from trajectory_engine import TrajectorySimulator
from roi_engine import ROICalculator
from lifecycle_engine import FullLifecycleEngine
from explainer import BiologyFirstExplainer


class BiologyFirstSimulator:
    """
    Facade combining TrajectorySimulator and ROICalculator.
    Maintains the original API so server.py works without changes.
    """

    def __init__(self, pricing_model: BiologyFirstPricingModel = None):
        self.pricing_model = pricing_model or BiologyFirstPricingModel()
        self._trajectory = TrajectorySimulator(self.pricing_model)
        self._roi = ROICalculator(self.pricing_model)

    def advance_one_month(self, state):
        return self._trajectory.advance_one_month(state)

    def simulate_trajectory(self, initial_state, num_months=12):
        return self._trajectory.simulate_trajectory(initial_state, num_months)

    def calculate_roi_intelligence(self, trajectory, initial_state=None, operating_params=None):
        return self._roi.calculate_roi_intelligence(trajectory, initial_state, operating_params)

    def simulate_holding_strategy(self, trajectory, buy_month, sell_month, operating_params=None):
        return self._roi.simulate_holding_strategy(trajectory, buy_month, sell_month, operating_params)

    def generate_roi_ai_explanation(self, roi_intelligence, trajectory):
        return self._roi.generate_roi_ai_explanation(roi_intelligence, trajectory)
