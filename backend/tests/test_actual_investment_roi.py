"""
PashuBazaar - Actual Investment ROI Tests
Tests: POST /api/actual-investment-roi endpoint
Features: Capital ROI, Cashflow ROI, Risk-Adjusted ROI based on user's actual purchase
"""
import pytest
import requests
import os
from datetime import date, timedelta

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Standard test payload with actual investment details
def get_test_payload(purchase_date=None, purchase_price=85000):
    """Generate test payload with dynamic or fixed purchase date"""
    if purchase_date is None:
        # Default: 3 months ago for sufficient holding period
        purchase_date = (date.today() - timedelta(days=100)).isoformat()
    
    return {
        "breed": "Murrah",
        "byaat": "2nd",
        "milk_capacity": "10-12L",
        "lactation_stage": "90+ Days",
        "pregnancy_status": "Pregnant",
        "calf_status": "No Calf",
        "purchase_date": purchase_date,
        "purchase_price": purchase_price
    }


class TestActualInvestmentROIBasic:
    """Basic endpoint tests for /api/actual-investment-roi"""
    
    def test_endpoint_returns_200(self):
        """Test POST /api/actual-investment-roi returns valid response with 200"""
        payload = get_test_payload()
        response = requests.post(f"{BASE_URL}/api/actual-investment-roi", json=payload)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        print("✅ POST /api/actual-investment-roi returns 200 OK")
    
    def test_endpoint_with_all_params(self):
        """Test endpoint with all parameters including custom assumptions"""
        payload = get_test_payload()
        payload.update({
            "milk_price_per_liter": 60,
            "feed_cost_per_day": 280,
            "vet_maintenance_monthly": 2000,
            "peak_milk_capacity": 10.0
        })
        response = requests.post(f"{BASE_URL}/api/actual-investment-roi", json=payload)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("✅ POST /api/actual-investment-roi accepts custom operating assumptions")


class TestInvestmentSummary:
    """Tests for investment_summary in response"""
    
    def test_returns_investment_summary(self):
        """Test response returns investment_summary with holding_days and holding_months"""
        payload = get_test_payload()
        response = requests.post(f"{BASE_URL}/api/actual-investment-roi", json=payload)
        data = response.json()
        
        assert 'investment_summary' in data, "Missing investment_summary in response"
        summary = data['investment_summary']
        
        required_fields = ['purchase_date', 'purchase_price', 'current_estimated_price', 
                          'holding_days', 'holding_months']
        for field in required_fields:
            assert field in summary, f"Missing field in investment_summary: {field}"
        
        # Validate holding period is calculated
        assert summary['holding_days'] > 0, "holding_days should be positive"
        assert summary['holding_months'] > 0, "holding_months should be positive"
        
        print(f"✅ investment_summary present with all required fields")
        print(f"   Holding: {summary['holding_days']} days / {summary['holding_months']} months")
        print(f"   Current estimated price: ₹{summary['current_estimated_price']:,}")


class TestCapitalROI:
    """Tests for capital_roi in response"""
    
    def test_returns_capital_roi(self):
        """Test response returns capital_roi with capital_roi_percent and capital_gain"""
        payload = get_test_payload()
        response = requests.post(f"{BASE_URL}/api/actual-investment-roi", json=payload)
        data = response.json()
        
        assert 'capital_roi' in data, "Missing capital_roi in response"
        capital = data['capital_roi']
        
        required_fields = ['capital_gain', 'capital_roi_percent', 'annualized_capital_roi']
        for field in required_fields:
            assert field in capital, f"Missing field in capital_roi: {field}"
        
        # Validate types
        assert isinstance(capital['capital_gain'], (int, float)), "capital_gain should be numeric"
        assert isinstance(capital['capital_roi_percent'], (int, float)), "capital_roi_percent should be numeric"
        
        print(f"✅ capital_roi present with all required fields")
        print(f"   Capital Gain: ₹{capital['capital_gain']:,}")
        print(f"   Capital ROI: {capital['capital_roi_percent']}%")
        print(f"   Annualized: {capital['annualized_capital_roi']}%")


class TestCashflowROI:
    """Tests for cashflow_roi in response"""
    
    def test_returns_cashflow_roi(self):
        """Test response returns cashflow_roi with total_milk_revenue, total_operating_cost, net_cashflow"""
        payload = get_test_payload()
        response = requests.post(f"{BASE_URL}/api/actual-investment-roi", json=payload)
        data = response.json()
        
        assert 'cashflow_roi' in data, "Missing cashflow_roi in response"
        cashflow = data['cashflow_roi']
        
        required_fields = ['total_milk_revenue', 'total_operating_cost', 'net_cashflow',
                          'cashflow_roi_percent', 'lactating_days', 'dry_days']
        for field in required_fields:
            assert field in cashflow, f"Missing field in cashflow_roi: {field}"
        
        # Validate logical consistency
        assert cashflow['total_milk_revenue'] >= 0, "total_milk_revenue should be non-negative"
        assert cashflow['total_operating_cost'] >= 0, "total_operating_cost should be non-negative"
        
        print(f"✅ cashflow_roi present with all required fields")
        print(f"   Total Milk Revenue: ₹{cashflow['total_milk_revenue']:,}")
        print(f"   Total Operating Cost: ₹{cashflow['total_operating_cost']:,}")
        print(f"   Net Cashflow: ₹{cashflow['net_cashflow']:,}")
        print(f"   Cashflow ROI: {cashflow['cashflow_roi_percent']}%")
    
    def test_returns_monthly_breakdown(self):
        """Test response returns monthly_breakdown array"""
        payload = get_test_payload()
        response = requests.post(f"{BASE_URL}/api/actual-investment-roi", json=payload)
        data = response.json()
        
        cashflow = data.get('cashflow_roi', {})
        assert 'monthly_breakdown' in cashflow, "Missing monthly_breakdown in cashflow_roi"
        
        breakdown = cashflow['monthly_breakdown']
        assert isinstance(breakdown, list), "monthly_breakdown should be an array"
        assert len(breakdown) > 0, "monthly_breakdown should not be empty"
        
        # Check structure of first month
        first_month = breakdown[0]
        required_month_fields = ['month', 'milk_factor', 'milk_produced_liters', 
                                 'milk_revenue', 'operating_cost', 'net_cashflow', 'is_dry_period']
        for field in required_month_fields:
            assert field in first_month, f"Missing field in monthly_breakdown entry: {field}"
        
        print(f"✅ monthly_breakdown present with {len(breakdown)} months")
        print(f"   First month: Milk={first_month['milk_produced_liters']}L, Net=₹{first_month['net_cashflow']}")


class TestRiskAdjustedROI:
    """Tests for risk_adjusted in response"""
    
    def test_returns_risk_adjusted(self):
        """Test response returns risk_adjusted with combined_roi, risk_adjusted_roi, risk_level"""
        payload = get_test_payload()
        response = requests.post(f"{BASE_URL}/api/actual-investment-roi", json=payload)
        data = response.json()
        
        assert 'risk_adjusted' in data, "Missing risk_adjusted in response"
        risk = data['risk_adjusted']
        
        required_fields = ['combined_roi', 'risk_probability_score', 'risk_adjusted_roi', 
                          'risk_level', 'risk_factors']
        for field in required_fields:
            assert field in risk, f"Missing field in risk_adjusted: {field}"
        
        # Validate risk_level
        valid_levels = ['Low', 'Medium', 'High']
        assert risk['risk_level'] in valid_levels, f"Invalid risk_level: {risk['risk_level']}"
        
        # Validate risk probability score range
        assert 0.5 <= risk['risk_probability_score'] <= 1.0, "risk_probability_score out of range"
        
        print(f"✅ risk_adjusted present with all required fields")
        print(f"   Combined ROI: {risk['combined_roi']}%")
        print(f"   Risk-Adjusted ROI: {risk['risk_adjusted_roi']}%")
        print(f"   Risk Level: {risk['risk_level']}")
        print(f"   Risk Probability Score: {risk['risk_probability_score']}")
    
    def test_returns_risk_factors(self):
        """Test risk_factors sub-object has all expected factors"""
        payload = get_test_payload()
        response = requests.post(f"{BASE_URL}/api/actual-investment-roi", json=payload)
        data = response.json()
        
        risk_factors = data.get('risk_adjusted', {}).get('risk_factors', {})
        
        expected_factors = ['conception_risk', 'milk_volatility', 'seasonality_risk', 
                           'aging_factor', 'health_buffer']
        for factor in expected_factors:
            assert factor in risk_factors, f"Missing risk factor: {factor}"
            assert 0 <= risk_factors[factor] <= 1.5, f"Risk factor {factor} out of range: {risk_factors[factor]}"
        
        print(f"✅ All risk_factors present and in valid range")


class TestStrategy:
    """Tests for strategy in response"""
    
    def test_returns_strategy(self):
        """Test response returns strategy with type and description"""
        payload = get_test_payload()
        response = requests.post(f"{BASE_URL}/api/actual-investment-roi", json=payload)
        data = response.json()
        
        assert 'strategy' in data, "Missing strategy in response"
        strategy = data['strategy']
        
        required_fields = ['type', 'description']
        for field in required_fields:
            assert field in strategy, f"Missing field in strategy: {field}"
        
        # Validate strategy type
        valid_strategies = ['Short-Term Flip', 'Milk Yield Strategy', 'Balanced Strategy', 
                          'High Risk / Low Reward', 'Moderate Opportunity']
        assert strategy['type'] in valid_strategies, f"Invalid strategy type: {strategy['type']}"
        
        print(f"✅ strategy present: {strategy['type']}")
        print(f"   Description: {strategy['description']}")


class TestInsights:
    """Tests for insights (Hinglish) in response"""
    
    def test_returns_insights_array(self):
        """Test response returns insights array (Hinglish)"""
        payload = get_test_payload()
        response = requests.post(f"{BASE_URL}/api/actual-investment-roi", json=payload)
        data = response.json()
        
        assert 'insights' in data, "Missing insights in response"
        insights = data['insights']
        
        assert isinstance(insights, list), "insights should be an array"
        
        print(f"✅ insights array present with {len(insights)} insights")
        for i, insight in enumerate(insights):
            print(f"   [{i+1}] {insight[:80]}...")
    
    def test_returns_ai_explanation(self):
        """Test response returns ai_explanation (detailed Hinglish analysis)"""
        payload = get_test_payload()
        response = requests.post(f"{BASE_URL}/api/actual-investment-roi", json=payload)
        data = response.json()
        
        assert 'ai_explanation' in data, "Missing ai_explanation in response"
        explanation = data['ai_explanation']
        
        assert len(explanation) > 100, "ai_explanation seems too short"
        # Should contain ROI-related content
        assert 'ROI' in explanation or 'Investment' in explanation, "ai_explanation missing ROI content"
        
        print(f"✅ ai_explanation present ({len(explanation)} chars)")


class TestEdgeCases:
    """Tests for edge cases and error handling"""
    
    def test_insufficient_holding_period(self):
        """Test handling of insufficient holding period (<30 days) gracefully"""
        # Purchase date 10 days ago - should trigger insufficient data response
        recent_date = (date.today() - timedelta(days=10)).isoformat()
        payload = get_test_payload(purchase_date=recent_date)
        
        response = requests.post(f"{BASE_URL}/api/actual-investment-roi", json=payload)
        assert response.status_code == 200, f"Expected 200 (graceful handling), got {response.status_code}"
        
        data = response.json()
        
        # Should return error indication, not a full result
        assert 'error' in data or 'message' in data, "Should return error/message for insufficient data"
        
        if 'error' in data:
            assert data['error'] == 'insufficient_data', f"Expected 'insufficient_data' error, got: {data['error']}"
            print(f"✅ Insufficient holding period handled gracefully")
            print(f"   Message: {data.get('message', 'N/A')}")
            print(f"   Holding days: {data.get('holding_days', 'N/A')}")
    
    def test_invalid_date_format(self):
        """Test handling of invalid date format"""
        payload = get_test_payload()
        payload['purchase_date'] = "15-06-2025"  # Invalid format (DD-MM-YYYY instead of YYYY-MM-DD)
        
        response = requests.post(f"{BASE_URL}/api/actual-investment-roi", json=payload)
        assert response.status_code == 400, f"Expected 400 for invalid date, got {response.status_code}"
        
        print("✅ Invalid date format returns 400 Bad Request")
    
    def test_future_purchase_date(self):
        """Test behavior with future purchase date"""
        future_date = (date.today() + timedelta(days=30)).isoformat()
        payload = get_test_payload(purchase_date=future_date)
        
        response = requests.post(f"{BASE_URL}/api/actual-investment-roi", json=payload)
        # Should either reject or handle gracefully
        data = response.json()
        
        # Either error response or negative holding period
        if 'error' in data:
            print(f"✅ Future date handled with error: {data.get('error')}")
        elif 'investment_summary' in data:
            holding = data['investment_summary'].get('holding_days', 0)
            print(f"✅ Future date handled - holding_days: {holding}")
    
    def test_zero_purchase_price(self):
        """Test handling of zero purchase price"""
        payload = get_test_payload(purchase_price=0)
        
        response = requests.post(f"{BASE_URL}/api/actual-investment-roi", json=payload)
        # Should handle gracefully (division by zero protection)
        assert response.status_code in [200, 400, 422], f"Unexpected status: {response.status_code}"
        
        print(f"✅ Zero purchase price handled with status: {response.status_code}")
    
    def test_very_old_purchase_date(self):
        """Test with purchase date 2 years ago"""
        old_date = (date.today() - timedelta(days=730)).isoformat()
        payload = get_test_payload(purchase_date=old_date)
        
        response = requests.post(f"{BASE_URL}/api/actual-investment-roi", json=payload)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert 'cashflow_roi' in data, "Should return cashflow_roi for long holding period"
        
        # Should have significant monthly breakdown
        breakdown = data.get('cashflow_roi', {}).get('monthly_breakdown', [])
        assert len(breakdown) > 12, f"Expected >12 months in breakdown, got {len(breakdown)}"
        
        print(f"✅ Long holding period (2 years) handled correctly")
        print(f"   Monthly breakdown: {len(breakdown)} months")


class TestOperatingParams:
    """Tests for custom operating parameters"""
    
    def test_returns_operating_params_used(self):
        """Test response returns operating_params that were used in calculation"""
        payload = get_test_payload()
        payload.update({
            "milk_price_per_liter": 65,
            "feed_cost_per_day": 300,
            "vet_maintenance_monthly": 2500,
            "peak_milk_capacity": 11.0
        })
        
        response = requests.post(f"{BASE_URL}/api/actual-investment-roi", json=payload)
        data = response.json()
        
        assert 'operating_params' in data, "Missing operating_params in response"
        params = data['operating_params']
        
        # Verify returned params match input
        assert params['milk_price_per_liter'] == 65, "milk_price_per_liter mismatch"
        assert params['feed_cost_per_day'] == 300, "feed_cost_per_day mismatch"
        assert params['vet_maintenance_monthly'] == 2500, "vet_maintenance_monthly mismatch"
        assert params['peak_milk_capacity'] == 11.0, "peak_milk_capacity mismatch"
        
        print("✅ operating_params correctly echoed in response")
    
    def test_default_operating_params(self):
        """Test default operating params are used when not provided"""
        payload = get_test_payload()
        # Don't include custom params
        
        response = requests.post(f"{BASE_URL}/api/actual-investment-roi", json=payload)
        data = response.json()
        
        params = data.get('operating_params', {})
        
        # Check default values
        assert params.get('milk_price_per_liter') == 55, "Default milk price should be 55"
        assert params.get('feed_cost_per_day') == 250, "Default feed cost should be 250"
        assert params.get('vet_maintenance_monthly') == 1500, "Default vet cost should be 1500"
        
        print("✅ Default operating params correctly applied")


class TestCurrentState:
    """Tests for current_state in response"""
    
    def test_returns_current_state(self):
        """Test response returns current_state of the animal"""
        payload = get_test_payload()
        response = requests.post(f"{BASE_URL}/api/actual-investment-roi", json=payload)
        data = response.json()
        
        assert 'current_state' in data, "Missing current_state in response"
        state = data['current_state']
        
        required_fields = ['lactation_stage', 'pregnancy_status', 'is_dry_period', 'byaat']
        for field in required_fields:
            assert field in state, f"Missing field in current_state: {field}"
        
        print(f"✅ current_state present")
        print(f"   Lactation: {state['lactation_stage']}")
        print(f"   Pregnancy: {state['pregnancy_status']}")
        print(f"   Dry Period: {state['is_dry_period']}")


class TestROICalculationLogic:
    """Tests to verify ROI calculation logic"""
    
    def test_combined_roi_formula(self):
        """Test combined_roi = capital_roi + cashflow_roi"""
        payload = get_test_payload()
        response = requests.post(f"{BASE_URL}/api/actual-investment-roi", json=payload)
        data = response.json()
        
        capital = data['capital_roi']['capital_roi_percent']
        cashflow = data['cashflow_roi']['cashflow_roi_percent']
        combined = data['risk_adjusted']['combined_roi']
        
        expected = capital + cashflow
        assert abs(combined - expected) < 0.5, f"Combined ROI mismatch: {combined} != {capital} + {cashflow}"
        
        print(f"✅ Combined ROI formula verified: {capital} + {cashflow} = {combined}")
    
    def test_risk_adjusted_formula(self):
        """Test risk_adjusted_roi = combined_roi * risk_probability_score"""
        payload = get_test_payload()
        response = requests.post(f"{BASE_URL}/api/actual-investment-roi", json=payload)
        data = response.json()
        
        combined = data['risk_adjusted']['combined_roi']
        risk_score = data['risk_adjusted']['risk_probability_score']
        risk_adj = data['risk_adjusted']['risk_adjusted_roi']
        
        expected = combined * risk_score
        assert abs(risk_adj - expected) < 1, f"Risk-adjusted formula mismatch: {risk_adj} != {combined} * {risk_score}"
        
        print(f"✅ Risk-adjusted formula verified: {combined} * {risk_score} ≈ {risk_adj}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
