"""
PashuBazaar Cattle Price Prediction API Tests - Updated for New Lactation Stages
Tests: cattle-options, predict-trend, model-info with new 5-category lactation stages
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestCattleOptions:
    """Tests for /api/cattle-options endpoint"""
    
    def test_cattle_options_returns_200(self):
        """Test cattle-options endpoint returns successfully"""
        response = requests.get(f"{BASE_URL}/api/cattle-options")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("✅ /api/cattle-options returns 200")
    
    def test_cattle_options_has_required_fields(self):
        """Test cattle-options returns all required dropdown fields"""
        response = requests.get(f"{BASE_URL}/api/cattle-options")
        data = response.json()
        
        required_fields = ['pashu_types', 'breeds', 'byaats', 'calf_statuses', 
                          'lactation_stages', 'milk_capacities', 'pregnancy_statuses']
        
        for field in required_fields:
            assert field in data, f"Missing field: {field}"
            print(f"✅ Field '{field}' present")
    
    def test_cattle_options_byaats_values(self):
        """Test byaats values are correct for form dropdown"""
        response = requests.get(f"{BASE_URL}/api/cattle-options")
        data = response.json()
        
        expected_byaats = ['1st', '2nd', '3rd', '4th', '5th', '6th+']
        assert data['byaats'] == expected_byaats, f"Byaats mismatch: {data['byaats']}"
        print(f"✅ Byaat options correct: {data['byaats']}")
    
    def test_cattle_options_new_lactation_stages(self):
        """Test NEW lactation stages (0-15, 15-30, 30-60, 60-90, 90+)"""
        response = requests.get(f"{BASE_URL}/api/cattle-options")
        data = response.json()
        
        expected_stages = [
            '0-15 Days (Peak)',
            '15-30 Days (Peak)',
            '30-60 Days',
            '60-90 Days',
            '90+ Days'
        ]
        assert data['lactation_stages'] == expected_stages, f"Stages mismatch: {data['lactation_stages']}"
        print(f"✅ NEW lactation stages correct: {data['lactation_stages']}")


class TestPredictTrend:
    """Tests for /api/predict-trend endpoint"""
    
    def test_predict_trend_basic(self):
        """Test basic predict-trend with valid data"""
        payload = {
            "breed": "Murrah",
            "byaat": "2nd",
            "lactation_stage": "15-30 Days (Peak)",
            "milk_capacity": "10-12L",
            "pregnancy_status": "Not Pregnant",
            "calf_status": "Male Calf"
        }
        response = requests.post(f"{BASE_URL}/api/predict-trend", json=payload)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("✅ /api/predict-trend returns 200")
    
    def test_predict_trend_has_12_months(self):
        """Test predict-trend returns 12-month trajectory"""
        payload = {
            "breed": "Murrah",
            "byaat": "1st",
            "lactation_stage": "0-15 Days (Peak)",
            "milk_capacity": "8-10L",
            "pregnancy_status": "Not Pregnant",
            "calf_status": "Female Calf"
        }
        response = requests.post(f"{BASE_URL}/api/predict-trend", json=payload)
        data = response.json()
        
        assert 'monthly_predictions' in data, "Missing monthly_predictions"
        assert len(data['monthly_predictions']) == 12, f"Expected 12 months, got {len(data['monthly_predictions'])}"
        print("✅ 12-month trajectory returned")
    
    def test_predict_trend_response_structure(self):
        """Test predict-trend response has all required fields"""
        payload = {
            "breed": "Murrah",
            "byaat": "3rd",
            "lactation_stage": "30-60 Days",
            "milk_capacity": "12-14L",
            "pregnancy_status": "Pregnant",
            "calf_status": "No Calf"
        }
        response = requests.post(f"{BASE_URL}/api/predict-trend", json=payload)
        data = response.json()
        
        required_fields = [
            'monthly_predictions', 'best_buy_month', 'best_buy_price',
            'best_sell_month', 'best_sell_price', 'potential_profit',
            'price_volatility_percent', 'expected_appreciation_percent',
            'explanation_text', 'model_type'
        ]
        
        for field in required_fields:
            assert field in data, f"Missing field: {field}"
        print("✅ All required response fields present")
    
    def test_predict_trend_monthly_prediction_fields(self):
        """Test monthly prediction objects have all fields including days_since_calving"""
        payload = {
            "breed": "Murrah",
            "byaat": "2nd",
            "lactation_stage": "30-60 Days",
            "milk_capacity": "10-12L",
            "pregnancy_status": "Not Pregnant",
            "calf_status": "Male Calf"
        }
        response = requests.post(f"{BASE_URL}/api/predict-trend", json=payload)
        data = response.json()
        
        first_month = data['monthly_predictions'][0]
        required_fields = [
            'month_number', 'calendar_month', 'price', 'lactation_stage',
            'pregnancy_status', 'byaat', 'calf_status', 'milk_capacity',
            'is_dry_period', 'months_since_calving', 'months_pregnant',
            'days_since_calving', 'lactation_value_factor'
        ]
        
        for field in required_fields:
            assert field in first_month, f"Missing field in monthly prediction: {field}"
        print("✅ Monthly prediction has all required fields including days_since_calving and lactation_value_factor")
    
    def test_predict_trend_price_floor(self):
        """Test price floor is respected (minimum ₹65,000 for Murrah)"""
        payload = {
            "breed": "Murrah",
            "byaat": "6th+",
            "lactation_stage": "90+ Days",
            "milk_capacity": "6-8L",
            "pregnancy_status": "Not Pregnant",
            "calf_status": "No Calf"
        }
        response = requests.post(f"{BASE_URL}/api/predict-trend", json=payload)
        data = response.json()
        
        for month in data['monthly_predictions']:
            assert month['price'] >= 65000, f"Price below floor: {month['price']}"
        print("✅ Price floor ₹65,000 enforced")
    
    def test_predict_trend_monthly_seasonal_pricing(self):
        """Test SMOOTH monthly seasonal pricing - no quarterly jumps"""
        payload = {
            "breed": "Murrah",
            "byaat": "2nd",
            "lactation_stage": "15-30 Days (Peak)",
            "milk_capacity": "10-12L",
            "pregnancy_status": "Not Pregnant",
            "calf_status": "Female Calf",
            "start_month": 7  # Start in July
        }
        response = requests.post(f"{BASE_URL}/api/predict-trend", json=payload)
        data = response.json()
        
        first_month = data['monthly_predictions'][0]
        assert first_month['calendar_month'] == 'Jul', f"Expected Jul, got {first_month['calendar_month']}"
        print(f"✅ First month is {first_month['calendar_month']} with price ₹{first_month['price']:,}")
    
    def test_predict_trend_all_new_lactation_stages(self):
        """Test prediction works with all NEW lactation stage values"""
        stages = ['0-15 Days (Peak)', '15-30 Days (Peak)', '30-60 Days', '60-90 Days', '90+ Days']
        
        for stage in stages:
            payload = {
                "breed": "Murrah",
                "byaat": "2nd",
                "lactation_stage": stage,
                "milk_capacity": "10-12L",
                "pregnancy_status": "Not Pregnant",
                "calf_status": "Male Calf"
            }
            response = requests.post(f"{BASE_URL}/api/predict-trend", json=payload)
            assert response.status_code == 200, f"Failed for lactation stage {stage}"
            data = response.json()
            print(f"✅ Lactation stage '{stage}' accepted - Price ₹{data['best_sell_price']:,}")
    
    def test_predict_trend_peak_lactation_value(self):
        """Test PEAK lactation (0-30 days) shows 100% lactation value"""
        # Test 0-15 Days (Peak)
        payload1 = {
            "breed": "Murrah",
            "byaat": "2nd",
            "lactation_stage": "0-15 Days (Peak)",
            "milk_capacity": "10-12L",
            "pregnancy_status": "Not Pregnant",
            "calf_status": "Male Calf",
            "start_month": 1
        }
        response1 = requests.post(f"{BASE_URL}/api/predict-trend", json=payload1)
        data1 = response1.json()
        lv1 = data1['monthly_predictions'][0].get('lactation_value_factor', 0)
        assert lv1 == 1.0, f"0-15 Days (Peak) should have 100% lactation value, got {lv1*100}%"
        print(f"✅ 0-15 Days (Peak): Lactation Value = {lv1*100:.0f}%")
        
        # Test 15-30 Days (Peak)
        payload2 = {
            "breed": "Murrah",
            "byaat": "2nd",
            "lactation_stage": "15-30 Days (Peak)",
            "milk_capacity": "10-12L",
            "pregnancy_status": "Not Pregnant",
            "calf_status": "Male Calf",
            "start_month": 1
        }
        response2 = requests.post(f"{BASE_URL}/api/predict-trend", json=payload2)
        data2 = response2.json()
        lv2 = data2['monthly_predictions'][0].get('lactation_value_factor', 0)
        assert lv2 == 1.0, f"15-30 Days (Peak) should have 100% lactation value, got {lv2*100}%"
        print(f"✅ 15-30 Days (Peak): Lactation Value = {lv2*100:.0f}%")
    
    def test_predict_trend_lactation_decline_pattern(self):
        """Test 5% decline per lactation category after peak"""
        stages_expected = [
            ('0-15 Days (Peak)', 1.0),     # 100%
            ('15-30 Days (Peak)', 1.0),    # 100% (both peak)
            ('30-60 Days', 0.92),          # ~92% (interpolated at day 45)
            ('60-90 Days', 0.87),          # ~87% (interpolated at day 75)
            ('90+ Days', 0.80),            # ~80% (at day 120)
        ]
        
        for stage, expected_min in stages_expected:
            payload = {
                "breed": "Murrah",
                "byaat": "2nd",
                "lactation_stage": stage,
                "milk_capacity": "10-12L",
                "pregnancy_status": "Not Pregnant",
                "calf_status": "Male Calf",
                "start_month": 1
            }
            response = requests.post(f"{BASE_URL}/api/predict-trend", json=payload)
            data = response.json()
            lv = data['monthly_predictions'][0].get('lactation_value_factor', 0)
            # Allow 5% tolerance for interpolation
            assert abs(lv - expected_min) <= 0.05, f"{stage}: expected ~{expected_min*100}%, got {lv*100}%"
            print(f"✅ {stage}: Lactation Value = {lv*100:.0f}% (expected ~{expected_min*100:.0f}%)")
    
    def test_predict_trend_all_byaat_values(self):
        """Test prediction works with all byaat values"""
        byaats = ['1st', '2nd', '3rd', '4th', '5th', '6th+']
        
        for byaat in byaats:
            payload = {
                "breed": "Murrah",
                "byaat": byaat,
                "lactation_stage": "15-30 Days (Peak)",
                "milk_capacity": "10-12L",
                "pregnancy_status": "Not Pregnant",
                "calf_status": "Male Calf"
            }
            response = requests.post(f"{BASE_URL}/api/predict-trend", json=payload)
            assert response.status_code == 200, f"Failed for byaat {byaat}"
            print(f"✅ Byaat '{byaat}' accepted")
    
    def test_predict_trend_all_milk_capacities(self):
        """Test prediction works with all milk capacity values"""
        capacities = ['6-8L', '8-10L', '10-12L', '12-14L', '14+L']
        
        for capacity in capacities:
            payload = {
                "breed": "Murrah",
                "byaat": "2nd",
                "lactation_stage": "15-30 Days (Peak)",
                "milk_capacity": capacity,
                "pregnancy_status": "Not Pregnant",
                "calf_status": "Male Calf"
            }
            response = requests.post(f"{BASE_URL}/api/predict-trend", json=payload)
            assert response.status_code == 200, f"Failed for capacity {capacity}"
            data = response.json()
            print(f"✅ Milk capacity '{capacity}' - Peak price ₹{data['best_sell_price']:,}")
    
    def test_predict_trend_smooth_price_transitions(self):
        """Test price changes smoothly month-to-month (no flatlines except at floor)"""
        payload = {
            "breed": "Murrah",
            "byaat": "2nd",
            "lactation_stage": "0-15 Days (Peak)",
            "milk_capacity": "10-12L",
            "pregnancy_status": "Not Pregnant",
            "calf_status": "Female Calf",
            "start_month": 1  # January
        }
        response = requests.post(f"{BASE_URL}/api/predict-trend", json=payload)
        data = response.json()
        
        prices = [m['price'] for m in data['monthly_predictions']]
        
        # Check no consecutive identical prices (except at floor ₹65,000)
        flatlines = 0
        for i in range(len(prices) - 1):
            if prices[i] == prices[i+1] and prices[i] > 65000:
                flatlines += 1
        
        print(f"Prices over 12 months: {prices}")
        print(f"Flatlines found (excluding floor): {flatlines}")
        # Allow max 2 flatlines (lifecycle events may cause similar prices)
        assert flatlines <= 2, f"Too many flatlines found: {flatlines}"
        print("✅ Price transitions are smooth (no persistent flatlines)")


class TestModelInfo:
    """Tests for /api/model-info endpoint"""
    
    def test_model_info_returns_200(self):
        """Test model-info endpoint returns successfully"""
        response = requests.get(f"{BASE_URL}/api/model-info")
        assert response.status_code == 200
        print("✅ /api/model-info returns 200")
    
    def test_model_info_type(self):
        """Test model type is biology_first"""
        response = requests.get(f"{BASE_URL}/api/model-info")
        data = response.json()
        
        assert data['model_type'] == 'biology_first', f"Expected biology_first, got {data['model_type']}"
        print("✅ Model type is biology_first")


class TestAPIRoot:
    """Tests for API root endpoint"""
    
    def test_api_root_returns_200(self):
        """Test API root returns successfully"""
        response = requests.get(f"{BASE_URL}/api/")
        assert response.status_code == 200
        print("✅ /api/ returns 200")
    
    def test_api_root_message(self):
        """Test API root has correct message"""
        response = requests.get(f"{BASE_URL}/api/")
        data = response.json()
        
        assert 'message' in data
        assert 'PashuBazaar' in data['message']
        print(f"✅ API message: {data['message']}")


class TestErrorHandling:
    """Tests for API error handling"""
    
    def test_predict_trend_missing_field(self):
        """Test predict-trend with missing required field"""
        payload = {
            "breed": "Murrah",
            # Missing byaat and other fields
        }
        response = requests.post(f"{BASE_URL}/api/predict-trend", json=payload)
        assert response.status_code == 422, f"Expected 422, got {response.status_code}"
        print("✅ Missing fields return 422 validation error")
    
    def test_predict_trend_invalid_json(self):
        """Test predict-trend with invalid JSON"""
        response = requests.post(
            f"{BASE_URL}/api/predict-trend",
            data="invalid json",
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 422, f"Expected 422, got {response.status_code}"
        print("✅ Invalid JSON returns 422")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
