"""
PashuBazaar ML Price Prediction Engine
12-Month Price Projection Engine

Combines ML model predictions with biological lifecycle simulation
to generate realistic 12-month price trajectories.
"""
import numpy as np
from pathlib import Path
from typing import List, Dict, Tuple, Optional
import pickle
import json
import lightgbm as lgb

from lifecycle_simulator import (
    LifecycleSimulator, 
    CattleState, 
    create_initial_state,
    LACTATION_STAGE_NAMES,
    MILK_CAPACITY_ORDER,
    BYAAT_ORDER
)
from data_preprocessing import MONTHS


class PriceProjectionEngine:
    """
    Combines ML price prediction with biological lifecycle simulation
    for 12-month forward price projection.
    """
    
    def __init__(self, model_dir: str = None):
        """
        Initialize the projection engine.
        
        Args:
            model_dir: Directory containing trained model and encoders
        """
        self.model = None
        self.encoders = None
        self.feature_columns = None
        self.simulator = LifecycleSimulator(conception_month=3)
        
        if model_dir:
            self.load_model(model_dir)
    
    def load_model(self, model_dir: str):
        """
        Load trained model and encoders.
        """
        model_path = Path(model_dir)
        
        # Load LightGBM model
        self.model = lgb.Booster(model_file=str(model_path / 'price_model.txt'))
        
        # Load encoders
        with open(model_path / 'encoders.pkl', 'rb') as f:
            self.encoders = pickle.load(f)
        
        # Load metadata
        with open(model_path / 'model_metadata.json', 'r') as f:
            metadata = json.load(f)
        
        self.feature_columns = metadata['feature_columns']
        
        print(f"Model loaded from {model_path}")
    
    def _encode_breed(self, breed: str) -> int:
        """Encode breed using saved encoder."""
        if self.encoders and 'breed' in self.encoders:
            try:
                return int(self.encoders['breed'].transform([breed])[0])
            except ValueError:
                return 0
        return 0
    
    def _encode_pashu_type(self, pashu_type: str = 'Buffalo') -> int:
        """Encode pashu type using saved encoder."""
        if self.encoders and 'pashu_type' in self.encoders:
            try:
                return int(self.encoders['pashu_type'].transform([pashu_type])[0])
            except ValueError:
                return 0
        return 0
    
    def predict_single_price(self, state: CattleState) -> float:
        """
        Predict price for a single cattle state.
        
        Args:
            state: CattleState object
            
        Returns:
            Predicted price
        """
        breed_encoded = self._encode_breed(state.breed)
        pashu_type_encoded = self._encode_pashu_type()
        
        features = state.to_feature_dict(breed_encoded, pashu_type_encoded)
        
        # Create feature vector in correct order
        X = np.array([[features[col] for col in self.feature_columns]])
        
        return float(self.model.predict(X)[0])
    
    def simulate_price_trajectory(
        self,
        breed: str,
        byaat: str,
        lactation_stage: str,
        milk_capacity: str,
        pregnancy_status: str,
        calf_status: str,
        start_month: int = None
    ) -> Dict:
        """
        Simulate 12-month price trajectory.
        
        Args:
            breed: Cattle breed
            byaat: Byaat (parity)
            lactation_stage: Current lactation stage
            milk_capacity: Milk capacity
            pregnancy_status: Pregnancy status
            calf_status: Calf status
            start_month: Starting calendar month (0-11), defaults to current month
            
        Returns:
            Dictionary containing trajectory data and analysis
        """
        from datetime import datetime
        
        if start_month is None:
            start_month = datetime.now().month - 1  # 0-indexed
        
        # Create initial state
        initial_state = create_initial_state(
            breed=breed,
            byaat=byaat,
            lactation_stage=lactation_stage,
            milk_capacity=milk_capacity,
            pregnancy_status=pregnancy_status,
            calf_status=calf_status,
            start_month=start_month
        )
        
        # Simulate lifecycle
        trajectory = self.simulator.simulate_trajectory(initial_state, num_months=12)
        
        # Predict prices for each state
        monthly_predictions = []
        for i, state in enumerate(trajectory):
            price = self.predict_single_price(state)
            
            monthly_predictions.append({
                'month_number': i + 1,
                'calendar_month': MONTHS[state.calendar_month],
                'price': round(price),
                'lactation_stage': state.get_stage_name(),
                'pregnancy_status': 'Pregnant' if state.is_pregnant else 'Not Pregnant',
                'byaat': state.get_byaat_name(),
                'calf_status': state.get_calf_status_name(),
                'milk_capacity': state.get_milk_capacity_name(),
                'is_dry_period': state.is_dry_period,
                'months_since_calving': state.months_since_calving,
                'months_pregnant': state.months_pregnant if state.is_pregnant else 0
            })
        
        # Calculate buy/sell signals
        prices = [p['price'] for p in monthly_predictions]
        min_price_idx = np.argmin(prices)
        max_price_idx = np.argmax(prices)
        
        result = {
            'monthly_predictions': monthly_predictions,
            'best_buy_month': monthly_predictions[min_price_idx]['calendar_month'],
            'best_buy_price': prices[min_price_idx],
            'best_buy_month_number': min_price_idx + 1,
            'best_sell_month': monthly_predictions[max_price_idx]['calendar_month'],
            'best_sell_price': prices[max_price_idx],
            'best_sell_month_number': max_price_idx + 1,
            'potential_profit': prices[max_price_idx] - prices[min_price_idx],
            'price_volatility_percent': round((max(prices) - min(prices)) / np.mean(prices) * 100, 1),
            'expected_appreciation_percent': round((prices[max_price_idx] - prices[min_price_idx]) / prices[min_price_idx] * 100, 1),
            'initial_state': {
                'breed': breed,
                'byaat': byaat,
                'lactation_stage': lactation_stage,
                'milk_capacity': milk_capacity,
                'pregnancy_status': pregnancy_status,
                'calf_status': calf_status,
                'start_month': MONTHS[start_month]
            }
        }
        
        return result


class HinglishExplanationEngine:
    """
    Generates natural language explanations in Hinglish
    for cattle price trajectories.
    """
    
    MONTH_HINDI = {
        'Jan': 'January', 'Feb': 'February', 'Mar': 'March',
        'Apr': 'April', 'May': 'May', 'Jun': 'June',
        'Jul': 'July', 'Aug': 'August', 'Sep': 'September',
        'Oct': 'October', 'Nov': 'November', 'Dec': 'December'
    }
    
    def generate_explanation(self, trajectory_result: Dict) -> str:
        """
        Generate Hinglish explanation for price trajectory.
        
        Args:
            trajectory_result: Output from PriceProjectionEngine.simulate_price_trajectory()
            
        Returns:
            Hinglish explanation string
        """
        predictions = trajectory_result['monthly_predictions']
        initial = trajectory_result['initial_state']
        
        # Analyze key events in trajectory
        events = self._identify_key_events(predictions)
        
        # Build explanation
        explanation_parts = []
        
        # Opening - current state
        explanation_parts.append(self._explain_current_state(initial, predictions[0]))
        
        # Price trend analysis
        explanation_parts.append(self._explain_price_trend(trajectory_result))
        
        # Key lifecycle events
        explanation_parts.append(self._explain_lifecycle_events(events, predictions))
        
        # Recommendation
        explanation_parts.append(self._generate_recommendation(trajectory_result))
        
        return "\n\n".join(explanation_parts)
    
    def _identify_key_events(self, predictions: List[Dict]) -> Dict:
        """Identify key events in the trajectory."""
        events = {
            'pregnancy_start': None,
            'calving': None,
            'dry_period_start': None,
            'price_peak': None,
            'price_low': None
        }
        
        for i, pred in enumerate(predictions):
            # Check for pregnancy start
            if i > 0 and pred['pregnancy_status'] == 'Pregnant' and predictions[i-1]['pregnancy_status'] != 'Pregnant':
                events['pregnancy_start'] = i
            
            # Check for calving (byaat change or fresh calved after not being)
            if i > 0:
                if pred['byaat'] != predictions[i-1]['byaat']:
                    events['calving'] = i
                elif pred['lactation_stage'] == 'Fresh Calved (0–30 days)' and predictions[i-1]['lactation_stage'] != 'Fresh Calved (0–30 days)':
                    events['calving'] = i
            
            # Check for dry period
            if pred['is_dry_period'] and (i == 0 or not predictions[i-1]['is_dry_period']):
                events['dry_period_start'] = i
        
        # Price peak and low
        prices = [p['price'] for p in predictions]
        events['price_peak'] = np.argmax(prices)
        events['price_low'] = np.argmin(prices)
        
        return events
    
    def _explain_current_state(self, initial: Dict, first_pred: Dict) -> str:
        """Explain current cattle state."""
        stage = initial['lactation_stage'].split('(')[0].strip()
        
        if 'Fresh' in stage:
            state_desc = "abhi fresh calved hai, matlab doodh dena abhi shuru kiya hai"
        elif '1–3' in stage:
            state_desc = "1-3 months ke lactation mein hai, yeh peak milk production ka time hai"
        elif '4–6' in stage:
            state_desc = "4-6 months ke lactation mein hai, achha doodh de rahi hai"
        elif '7–9' in stage:
            state_desc = "7-9 months ke lactation mein hai, doodh dheere dheere kam ho raha hai"
        else:
            state_desc = "10+ months lactation mein hai, dry period ke kareeb hai"
        
        pregnancy = "aur pregnant bhi hai" if initial['pregnancy_status'] == 'Pregnant' else ""
        
        return f"Aapki {initial['breed']} buffalo {stage} stage mein hai, matlab {state_desc} {pregnancy}. Daily doodh capacity {initial['milk_capacity']} hai aur yeh {initial['byaat']} byaat ki hai."
    
    def _explain_price_trend(self, result: Dict) -> str:
        """Explain overall price trend."""
        best_buy = result['best_buy_month']
        best_sell = result['best_sell_month']
        profit = result['potential_profit']
        appreciation = result['expected_appreciation_percent']
        
        return f"Agle 12 mahino mein, **{best_buy}** mein price sabse kam (₹{result['best_buy_price']:,}) aur **{best_sell}** mein sabse zyada (₹{result['best_sell_price']:,}) hone ka anuman hai. Agar {best_buy} mein khareedo aur {best_sell} mein becho, toh lagbhag ₹{profit:,} ka profit ({appreciation}% return) ho sakta hai."
    
    def _explain_lifecycle_events(self, events: Dict, predictions: List[Dict]) -> str:
        """Explain key lifecycle events impact on price."""
        explanations = []
        
        if events['pregnancy_start'] is not None:
            month = predictions[events['pregnancy_start']]['calendar_month']
            explanations.append(f"**{month}** mein buffalo pregnant hone ki sambhavana hai, jo price ko thoda badha sakta hai kyunki pregnant buffalo ki market value zyada hoti hai.")
        
        if events['dry_period_start'] is not None:
            month = predictions[events['dry_period_start']]['calendar_month']
            explanations.append(f"**{month}** ke aas paas dry period shuru hoga jab doodh band ho jayega. Is time price kam hota hai.")
        
        if events['calving'] is not None:
            month = predictions[events['calving']]['calendar_month']
            explanations.append(f"**{month}** mein naya bachcha hone ki sambhavana hai, jisse price phir se badh jayega (fresh calved premium).")
        
        # Peak price explanation
        peak_month = predictions[events['price_peak']]
        peak_stage = peak_month['lactation_stage'].split('(')[0].strip()
        explanations.append(f"**{peak_month['calendar_month']}** mein price peak hoga kyunki us time {peak_stage} stage mein hogi{'aur pregnant bhi' if peak_month['pregnancy_status'] == 'Pregnant' else ''}.")
        
        return " ".join(explanations)
    
    def _generate_recommendation(self, result: Dict) -> str:
        """Generate final recommendation."""
        buy_month_num = result['best_buy_month_number']
        sell_month_num = result['best_sell_month_number']
        
        if sell_month_num < buy_month_num:
            # Sell comes before buy in the cycle
            return f"**Recommendation**: Agar aapke paas yeh buffalo hai, toh {result['best_sell_month']} tak hold karna best rahega jab price peak pe hogi. Agar kharidna chahte ho, toh {result['best_buy_month']} tak wait karo jab price low hogi."
        else:
            return f"**Recommendation**: Abhi se {result['best_sell_month']} tak hold karo maximum profit ke liye. Bechne ka optimal time {result['best_sell_month']} hai. Naya pashu kharidne ka best time {result['best_buy_month']} hoga."


# Test
if __name__ == "__main__":
    # Test the projection engine (requires trained model)
    model_dir = Path(__file__).parent / 'ml_model'
    
    if (model_dir / 'price_model.txt').exists():
        print("Testing Price Projection Engine")
        print("=" * 60)
        
        engine = PriceProjectionEngine(str(model_dir))
        
        result = engine.simulate_price_trajectory(
            breed='Murrah',
            byaat='1st',
            lactation_stage='Fresh Calved (0–30 days)',
            milk_capacity='Up to 10L',
            pregnancy_status='Not Pregnant',
            calf_status='Male Calf'
        )
        
        print("\nMonthly Predictions:")
        for pred in result['monthly_predictions']:
            print(f"  Month {pred['month_number']:2d} ({pred['calendar_month']}): "
                  f"₹{pred['price']:,} | {pred['lactation_stage'][:15]:15s} | "
                  f"{pred['pregnancy_status']:12s} | Byaat: {pred['byaat']}")
        
        print(f"\nBest Buy:  {result['best_buy_month']} @ ₹{result['best_buy_price']:,}")
        print(f"Best Sell: {result['best_sell_month']} @ ₹{result['best_sell_price']:,}")
        print(f"Potential Profit: ₹{result['potential_profit']:,}")
        print(f"Expected Return: {result['expected_appreciation_percent']}%")
        
        print("\n" + "=" * 60)
        print("Hinglish Explanation:")
        print("=" * 60)
        
        explainer = HinglishExplanationEngine()
        explanation = explainer.generate_explanation(result)
        print(explanation)
    else:
        print("Model not found. Run model_training.py first.")
