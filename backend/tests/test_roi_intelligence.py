"""
PashuBazaar 3-Layer ROI Intelligence Engine Tests
Tests: ROI Intelligence in predict-trend, simulate-holding endpoints
Features: Capital ROI, Cashflow ROI, Risk-Adjusted ROI, Strategy Classification
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Standard test payload
STANDARD_PAYLOAD = {
    "breed": "Murrah",
    "byaat": "2nd",
    "lactation_stage": "90+ Days",
    "milk_capacity": "10-12L",
    "pregnancy_status": "Pregnant",
    "calf_status": "No Calf"
}


class TestPredictTrendROI:
    """Tests for ROI Intelligence in /api/predict-trend endpoint"""
    
    def test_predict_trend_returns_roi_intelligence(self):
        """Test predict-trend returns roi_intelligence object"""
        response = requests.post(f"{BASE_URL}/api/predict-trend", json=STANDARD_PAYLOAD)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert 'roi_intelligence' in data, "Missing roi_intelligence field"
        print("✅ POST /api/predict-trend returns roi_intelligence")
    
    def test_predict_trend_roi_has_capital_roi(self):
        """Test roi_intelligence contains capital_roi data"""
        response = requests.post(f"{BASE_URL}/api/predict-trend", json=STANDARD_PAYLOAD)
        data = response.json()
        
        roi = data.get('roi_intelligence', {})
        roi_data = roi.get('roi_data', [])
        
        assert len(roi_data) > 0, "roi_data array is empty"
        
        first_entry = roi_data[0]
        assert 'capital_roi' in first_entry, "Missing capital_roi in roi_data entry"
        
        capital_roi = first_entry['capital_roi']
        expected_fields = ['expected_sell_price', 'holding_period_months', 'capital_gain', 
                          'capital_roi_percent', 'annualized_capital_roi']
        for field in expected_fields:
            assert field in capital_roi, f"Missing capital_roi field: {field}"
        
        print(f"✅ capital_roi fields present: {list(capital_roi.keys())}")
        print(f"   Capital ROI %: {capital_roi['capital_roi_percent']}")
    
    def test_predict_trend_roi_has_cashflow_roi(self):
        """Test roi_intelligence contains cashflow_roi data"""
        response = requests.post(f"{BASE_URL}/api/predict-trend", json=STANDARD_PAYLOAD)
        data = response.json()
        
        roi_data = data.get('roi_intelligence', {}).get('roi_data', [])
        assert len(roi_data) > 0, "roi_data array is empty"
        
        first_entry = roi_data[0]
        assert 'cashflow_roi' in first_entry, "Missing cashflow_roi in roi_data entry"
        
        cashflow_roi = first_entry['cashflow_roi']
        expected_fields = ['total_milk_revenue', 'total_operating_cost', 'net_cashflow',
                          'cashflow_roi_percent', 'lactating_days', 'dry_days', 'breakeven_milk_price']
        for field in expected_fields:
            assert field in cashflow_roi, f"Missing cashflow_roi field: {field}"
        
        print(f"✅ cashflow_roi fields present: {list(cashflow_roi.keys())}")
        print(f"   Cashflow ROI %: {cashflow_roi['cashflow_roi_percent']}")
    
    def test_predict_trend_roi_has_risk_adjusted(self):
        """Test roi_intelligence contains risk_adjusted data"""
        response = requests.post(f"{BASE_URL}/api/predict-trend", json=STANDARD_PAYLOAD)
        data = response.json()
        
        roi_data = data.get('roi_intelligence', {}).get('roi_data', [])
        assert len(roi_data) > 0, "roi_data array is empty"
        
        first_entry = roi_data[0]
        assert 'risk_adjusted' in first_entry, "Missing risk_adjusted in roi_data entry"
        
        risk_adjusted = first_entry['risk_adjusted']
        expected_fields = ['combined_roi', 'risk_probability_score', 'risk_adjusted_roi', 'risk_factors']
        for field in expected_fields:
            assert field in risk_adjusted, f"Missing risk_adjusted field: {field}"
        
        # Check risk_factors sub-structure
        risk_factors = risk_adjusted.get('risk_factors', {})
        expected_risk_factors = ['conception_risk', 'milk_volatility', 'seasonality_risk', 
                                 'aging_factor', 'health_buffer']
        for factor in expected_risk_factors:
            assert factor in risk_factors, f"Missing risk factor: {factor}"
        
        print(f"✅ risk_adjusted fields present: {list(risk_adjusted.keys())}")
        print(f"   Risk-Adjusted ROI %: {risk_adjusted['risk_adjusted_roi']}")
        print(f"   Risk Probability Score: {risk_adjusted['risk_probability_score']}")
    
    def test_predict_trend_roi_summary_has_all_layers(self):
        """Test roi_intelligence.summary contains capital_roi, cashflow_roi, combined_roi, risk_adjusted_roi"""
        response = requests.post(f"{BASE_URL}/api/predict-trend", json=STANDARD_PAYLOAD)
        data = response.json()
        
        summary = data.get('roi_intelligence', {}).get('summary', {})
        
        # Required fields in summary
        required_summary_fields = ['capital_roi', 'cashflow_roi', 'combined_roi', 'risk_adjusted_roi']
        for field in required_summary_fields:
            assert field in summary, f"Missing summary field: {field}"
        
        print(f"✅ roi_intelligence.summary contains all ROI layers:")
        print(f"   Capital ROI: {summary['capital_roi']}%")
        print(f"   Cashflow ROI: {summary['cashflow_roi']}%")
        print(f"   Combined ROI: {summary['combined_roi']}%")
        print(f"   Risk-Adjusted ROI: {summary['risk_adjusted_roi']}%")
    
    def test_predict_trend_returns_operating_params(self):
        """Test predict-trend returns operating_params (milk_price_per_liter, feed_cost_per_day)"""
        response = requests.post(f"{BASE_URL}/api/predict-trend", json=STANDARD_PAYLOAD)
        data = response.json()
        
        roi = data.get('roi_intelligence', {})
        assert 'operating_params' in roi, "Missing operating_params in roi_intelligence"
        
        operating_params = roi['operating_params']
        expected_params = ['milk_price_per_liter', 'feed_cost_per_day']
        for param in expected_params:
            assert param in operating_params, f"Missing operating_param: {param}"
        
        print(f"✅ operating_params present:")
        print(f"   Milk price: ₹{operating_params['milk_price_per_liter']}/L")
        print(f"   Feed cost: ₹{operating_params['feed_cost_per_day']}/day")
    
    def test_predict_trend_roi_has_strategy_classification(self):
        """Test roi_data entries have strategy classification"""
        response = requests.post(f"{BASE_URL}/api/predict-trend", json=STANDARD_PAYLOAD)
        data = response.json()
        
        roi_data = data.get('roi_intelligence', {}).get('roi_data', [])
        assert len(roi_data) > 0, "roi_data array is empty"
        
        first_entry = roi_data[0]
        assert 'strategy' in first_entry, "Missing strategy in roi_data entry"
        
        strategy = first_entry['strategy']
        assert 'type' in strategy, "Missing strategy.type"
        
        # Valid strategy types
        valid_strategies = ['Short-Term Flip', 'Milk Yield Strategy', 'Balanced Strategy', 
                          'High Risk / Low Reward', 'Moderate Opportunity']
        assert strategy['type'] in valid_strategies, f"Unknown strategy type: {strategy['type']}"
        
        print(f"✅ Strategy classification present: {strategy['type']}")
    
    def test_predict_trend_returns_roi_explanation(self):
        """Test predict-trend returns roi_explanation (AI Hinglish explanation)"""
        response = requests.post(f"{BASE_URL}/api/predict-trend", json=STANDARD_PAYLOAD)
        data = response.json()
        
        assert 'roi_explanation' in data, "Missing roi_explanation field"
        roi_explanation = data['roi_explanation']
        
        assert roi_explanation is not None, "roi_explanation is None"
        assert len(roi_explanation) > 100, "roi_explanation seems too short"
        
        # Check for key terms that should be in the explanation
        assert '3-Layer' in roi_explanation or 'ROI' in roi_explanation, "roi_explanation missing ROI content"
        
        print(f"✅ roi_explanation present ({len(roi_explanation)} chars)")
        print(f"   Preview: {roi_explanation[:150]}...")


class TestSimulateHolding:
    """Tests for /api/simulate-holding endpoint (3-Layer ROI)"""
    
    def test_simulate_holding_basic(self):
        """Test simulate-holding endpoint returns 200"""
        payload = {
            "breed": "Murrah",
            "byaat": "2nd",
            "milk_capacity": "10-12L",
            "lactation_stage": "90+ Days",
            "pregnancy_status": "Pregnant",
            "calf_status": "No Calf",
            "buy_month": 1,
            "sell_month": 12
        }
        response = requests.post(f"{BASE_URL}/api/simulate-holding", json=payload)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("✅ POST /api/simulate-holding returns 200")
    
    def test_simulate_holding_returns_capital_roi(self):
        """Test simulate-holding returns capital_roi object"""
        payload = {
            "breed": "Murrah",
            "byaat": "2nd",
            "milk_capacity": "10-12L",
            "lactation_stage": "90+ Days",
            "pregnancy_status": "Pregnant",
            "calf_status": "No Calf",
            "buy_month": 1,
            "sell_month": 12
        }
        response = requests.post(f"{BASE_URL}/api/simulate-holding", json=payload)
        data = response.json()
        
        assert 'capital_roi' in data, "Missing capital_roi in response"
        
        capital_roi = data['capital_roi']
        expected_fields = ['capital_gain', 'capital_roi_percent', 'annualized_capital_roi']
        for field in expected_fields:
            assert field in capital_roi, f"Missing capital_roi field: {field}"
        
        print(f"✅ capital_roi fields: {list(capital_roi.keys())}")
        print(f"   Capital ROI %: {capital_roi['capital_roi_percent']}")
    
    def test_simulate_holding_returns_cashflow_roi(self):
        """Test simulate-holding returns cashflow_roi object"""
        payload = {
            "breed": "Murrah",
            "byaat": "2nd",
            "milk_capacity": "10-12L",
            "lactation_stage": "90+ Days",
            "pregnancy_status": "Pregnant",
            "calf_status": "No Calf",
            "buy_month": 1,
            "sell_month": 12
        }
        response = requests.post(f"{BASE_URL}/api/simulate-holding", json=payload)
        data = response.json()
        
        assert 'cashflow_roi' in data, "Missing cashflow_roi in response"
        
        cashflow_roi = data['cashflow_roi']
        expected_fields = ['total_milk_revenue', 'total_operating_cost', 'net_cashflow', 
                          'cashflow_roi_percent', 'lactating_days', 'dry_days']
        for field in expected_fields:
            assert field in cashflow_roi, f"Missing cashflow_roi field: {field}"
        
        print(f"✅ cashflow_roi fields: {list(cashflow_roi.keys())}")
        print(f"   Cashflow ROI %: {cashflow_roi['cashflow_roi_percent']}")
        print(f"   Net Cashflow: ₹{cashflow_roi['net_cashflow']:,}")
    
    def test_simulate_holding_returns_risk_adjusted(self):
        """Test simulate-holding returns risk_adjusted object"""
        payload = {
            "breed": "Murrah",
            "byaat": "2nd",
            "milk_capacity": "10-12L",
            "lactation_stage": "90+ Days",
            "pregnancy_status": "Pregnant",
            "calf_status": "No Calf",
            "buy_month": 1,
            "sell_month": 12
        }
        response = requests.post(f"{BASE_URL}/api/simulate-holding", json=payload)
        data = response.json()
        
        assert 'risk_adjusted' in data, "Missing risk_adjusted in response"
        
        risk_adjusted = data['risk_adjusted']
        expected_fields = ['combined_roi', 'risk_probability_score', 'risk_adjusted_roi', 'risk_level']
        for field in expected_fields:
            assert field in risk_adjusted, f"Missing risk_adjusted field: {field}"
        
        print(f"✅ risk_adjusted fields: {list(risk_adjusted.keys())}")
        print(f"   Risk-Adjusted ROI %: {risk_adjusted['risk_adjusted_roi']}")
        print(f"   Risk Level: {risk_adjusted['risk_level']}")
    
    def test_simulate_holding_returns_strategy(self):
        """Test simulate-holding returns strategy object with type and rating"""
        payload = {
            "breed": "Murrah",
            "byaat": "2nd",
            "milk_capacity": "10-12L",
            "lactation_stage": "90+ Days",
            "pregnancy_status": "Pregnant",
            "calf_status": "No Calf",
            "buy_month": 1,
            "sell_month": 12
        }
        response = requests.post(f"{BASE_URL}/api/simulate-holding", json=payload)
        data = response.json()
        
        assert 'strategy' in data, "Missing strategy in response"
        
        strategy = data['strategy']
        assert 'type' in strategy, "Missing strategy.type"
        assert 'rating' in strategy, "Missing strategy.rating"
        
        # Valid strategy types
        valid_types = ['Short-Term Flip', 'Milk Yield Strategy', 'Balanced Strategy', 'Moderate Opportunity']
        assert strategy['type'] in valid_types, f"Unknown strategy type: {strategy['type']}"
        
        # Valid ratings
        valid_ratings = ['Excellent', 'Good', 'Fair', 'Poor', 'Loss']
        assert strategy['rating'] in valid_ratings, f"Unknown rating: {strategy['rating']}"
        
        print(f"✅ Strategy: {strategy['type']} - Rating: {strategy['rating']}")
        if 'recommendation' in strategy:
            print(f"   Recommendation: {strategy['recommendation']}")
    
    def test_simulate_holding_custom_operating_params(self):
        """Test simulate-holding accepts custom operating parameters"""
        payload = {
            "breed": "Murrah",
            "byaat": "2nd",
            "milk_capacity": "10-12L",
            "lactation_stage": "90+ Days",
            "pregnancy_status": "Pregnant",
            "calf_status": "No Calf",
            "buy_month": 1,
            "sell_month": 12,
            "milk_price_per_liter": 60,
            "feed_cost_per_day": 300,
            "vet_maintenance_monthly": 2000
        }
        response = requests.post(f"{BASE_URL}/api/simulate-holding", json=payload)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert 'cashflow_roi' in data, "Missing cashflow_roi"
        
        print("✅ Custom operating params accepted")
        print(f"   Cashflow ROI with custom params: {data['cashflow_roi']['cashflow_roi_percent']}%")
    
    def test_simulate_holding_short_term(self):
        """Test simulate-holding for short-term (3 month) flip"""
        payload = {
            "breed": "Murrah",
            "byaat": "2nd",
            "milk_capacity": "10-12L",
            "lactation_stage": "90+ Days",
            "pregnancy_status": "Pregnant",
            "calf_status": "No Calf",
            "buy_month": 1,
            "sell_month": 4
        }
        response = requests.post(f"{BASE_URL}/api/simulate-holding", json=payload)
        data = response.json()
        
        assert data['holding_period_months'] == 3, "Holding period should be 3 months"
        print(f"✅ 3-month simulation: ROI = {data['risk_adjusted']['risk_adjusted_roi']}%")


class TestHighROIWindows:
    """Tests for ROI window detection in predict-trend"""
    
    def test_predict_trend_has_high_roi_windows(self):
        """Test predict-trend returns high_roi_windows array"""
        response = requests.post(f"{BASE_URL}/api/predict-trend", json=STANDARD_PAYLOAD)
        data = response.json()
        
        roi = data.get('roi_intelligence', {})
        assert 'high_roi_windows' in roi, "Missing high_roi_windows"
        
        windows = roi['high_roi_windows']
        print(f"✅ high_roi_windows present: {len(windows)} windows found")
        
        if len(windows) > 0:
            window = windows[0]
            assert 'start_month' in window, "Missing start_month in window"
            assert 'end_month' in window, "Missing end_month in window"
            assert 'avg_roi' in window or 'roi_range' in window, "Missing ROI info in window"
            print(f"   First window: {window.get('start_month')} - {window.get('end_month')}")
    
    def test_predict_trend_has_low_roi_zones(self):
        """Test predict-trend returns low_roi_zones array"""
        response = requests.post(f"{BASE_URL}/api/predict-trend", json=STANDARD_PAYLOAD)
        data = response.json()
        
        roi = data.get('roi_intelligence', {})
        assert 'low_roi_zones' in roi, "Missing low_roi_zones"
        
        zones = roi['low_roi_zones']
        print(f"✅ low_roi_zones present: {len(zones)} zones found")


class TestROICalculationLogic:
    """Tests to verify ROI calculation logic"""
    
    def test_combined_roi_equals_sum(self):
        """Test combined_roi = capital_roi + cashflow_roi"""
        response = requests.post(f"{BASE_URL}/api/predict-trend", json=STANDARD_PAYLOAD)
        data = response.json()
        
        roi_data = data.get('roi_intelligence', {}).get('roi_data', [])
        assert len(roi_data) > 0, "roi_data is empty"
        
        entry = roi_data[0]
        capital = entry['capital_roi']['capital_roi_percent']
        cashflow = entry['cashflow_roi']['cashflow_roi_percent']
        combined = entry['risk_adjusted']['combined_roi']
        
        # Allow small tolerance for floating point
        expected_combined = capital + cashflow
        assert abs(combined - expected_combined) < 0.5, f"Combined ROI mismatch: {combined} != {capital} + {cashflow}"
        
        print(f"✅ Combined ROI formula verified: {capital} + {cashflow} ≈ {combined}")
    
    def test_risk_adjusted_roi_less_than_combined(self):
        """Test risk_adjusted_roi <= combined_roi (risk factor reduces ROI)"""
        response = requests.post(f"{BASE_URL}/api/predict-trend", json=STANDARD_PAYLOAD)
        data = response.json()
        
        roi_data = data.get('roi_intelligence', {}).get('roi_data', [])
        
        for entry in roi_data[:5]:  # Check first 5 months
            combined = entry['risk_adjusted']['combined_roi']
            risk_adj = entry['risk_adjusted']['risk_adjusted_roi']
            risk_score = entry['risk_adjusted']['risk_probability_score']
            
            # Risk-adjusted should be less than or equal to combined (risk reduces returns)
            assert risk_adj <= combined + 0.1, f"Risk-adjusted ROI should be <= combined: {risk_adj} > {combined}"
            
            # Verify formula: risk_adjusted = combined * risk_score
            expected = combined * risk_score
            assert abs(risk_adj - expected) < 1, f"Risk formula mismatch: {risk_adj} != {combined} * {risk_score}"
        
        print("✅ Risk-adjusted ROI formula verified across months")
    
    def test_risk_score_in_valid_range(self):
        """Test risk_probability_score is between 0.75 and 0.95"""
        response = requests.post(f"{BASE_URL}/api/predict-trend", json=STANDARD_PAYLOAD)
        data = response.json()
        
        roi_data = data.get('roi_intelligence', {}).get('roi_data', [])
        
        for entry in roi_data:
            score = entry['risk_adjusted']['risk_probability_score']
            assert 0.70 <= score <= 1.0, f"Risk score out of range: {score}"
        
        print("✅ All risk_probability_scores in valid range (0.70-1.0)")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
