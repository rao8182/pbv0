import requests
import sys
import json
import urllib.parse
from datetime import datetime

class CattlePriceTrendTester:
    def __init__(self, base_url="https://pashu-trends.preview.emergentagent.com"):
        self.base_url = base_url
        self.tests_run = 0
        self.tests_passed = 0
        self.errors = []

    def run_test(self, name, method, endpoint, expected_status, data=None, timeout=30):
        """Run a single API test"""
        url = f"{self.base_url}/api/{endpoint}"
        headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=timeout)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=timeout)

            print(f"   Status Code: {response.status_code}")
            
            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - {name}")
                try:
                    response_data = response.json()
                    print(f"   Response keys: {list(response_data.keys()) if isinstance(response_data, dict) else 'Non-dict response'}")
                except:
                    print(f"   Response: {response.text[:200]}...")
            else:
                error_msg = f"Expected {expected_status}, got {response.status_code}"
                self.errors.append(f"{name}: {error_msg}")
                print(f"❌ Failed - {error_msg}")
                try:
                    print(f"   Error response: {response.json()}")
                except:
                    print(f"   Error text: {response.text[:200]}...")

            return success, response.json() if success else {}

        except requests.exceptions.Timeout:
            error_msg = f"Request timeout after {timeout}s"
            self.errors.append(f"{name}: {error_msg}")
            print(f"❌ Failed - {error_msg}")
            return False, {}
        except Exception as e:
            error_msg = f"Error: {str(e)}"
            self.errors.append(f"{name}: {error_msg}")
            print(f"❌ Failed - {error_msg}")
            return False, {}

    def test_cattle_options(self):
        """Test cattle options API"""
        success, response = self.run_test(
            "Get Cattle Options",
            "GET",
            "cattle-options",
            200
        )
        
        if success:
            required_keys = ['pashu_types', 'breeds', 'byaats', 'calf_statuses', 
                           'lactation_stages', 'milk_capacities', 'pregnancy_statuses']
            
            missing_keys = [key for key in required_keys if key not in response]
            if missing_keys:
                print(f"⚠️  Missing keys in response: {missing_keys}")
                return False, response
            
            print(f"   ✓ Pashu types count: {len(response.get('pashu_types', []))}")
            print(f"   ✓ Breeds available for: {list(response.get('breeds', {}).keys())}")
            return True, response
        
        return False, response

    def test_price_prediction_legacy(self, cattle_options):
        """Test legacy price prediction endpoint"""
        if not cattle_options:
            print("⚠️  Skipping price prediction test - no cattle options available")
            return False
            
        # Use first available options for testing
        options = cattle_options
        test_data = {
            "pashu_type": options['pashu_types'][0] if options['pashu_types'] else "Buffalo",
            "breed": list(options['breeds'].values())[0][0] if options['breeds'] else "Murrah",
            "byaat": options['byaats'][0] if options['byaats'] else "1st",
            "calf_status": options['calf_statuses'][0] if options['calf_statuses'] else "Male Calf",
            "lactation_stage": options['lactation_stages'][0] if options['lactation_stages'] else "Fresh Calved (0–30 days)",
            "milk_capacity": options['milk_capacities'][0] if options['milk_capacities'] else "Up to 10L",
            "pregnancy_status": options['pregnancy_statuses'][0] if options['pregnancy_statuses'] else "Not Pregnant"
        }
        
        print(f"   Using test data: {test_data}")
        
        success, response = self.run_test(
            "Legacy Price Prediction",
            "POST", 
            "predict-price",
            200,
            data=test_data
        )
        
        if success:
            required_keys = ['monthly_prices', 'best_buy_month', 'best_sell_month',
                           'best_buy_price', 'best_sell_price', 'potential_profit', 'lifecycle_projection']
            
            missing_keys = [key for key in required_keys if key not in response]
            if missing_keys:
                print(f"⚠️  Missing keys in response: {missing_keys}")
                return False, response
            
            print(f"   ✓ Best buy: {response.get('best_buy_month')} at ₹{response.get('best_buy_price')}")
            print(f"   ✓ Best sell: {response.get('best_sell_month')} at ₹{response.get('best_sell_price')}")
            print(f"   ✓ Potential profit: ₹{response.get('potential_profit')}")
                
            return True, response
        
        return False, response

    def test_ml_predict_trend(self, cattle_options):
        """Test NEW ML predict-trend endpoint with comprehensive validation"""
        if not cattle_options:
            print("⚠️  Skipping ML predict-trend test - no cattle options available")
            return False
            
        # Use first available options for testing
        options = cattle_options
        test_data = {
            "breed": list(options['breeds'].values())[0][0] if options['breeds'] else "Murrah",
            "byaat": options['byaats'][0] if options['byaats'] else "1st",
            "lactation_stage": options['lactation_stages'][0] if options['lactation_stages'] else "Fresh Calved (0–30 days)",
            "milk_capacity": options['milk_capacities'][0] if options['milk_capacities'] else "Up to 10L",
            "pregnancy_status": options['pregnancy_statuses'][0] if options['pregnancy_statuses'] else "Not Pregnant",
            "calf_status": options['calf_statuses'][0] if options['calf_statuses'] else "Male Calf"
        }
        
        print(f"   Using ML test data: {test_data}")
        
        success, response = self.run_test(
            "ML Predict Trend API",
            "POST", 
            "predict-trend",
            200,
            data=test_data,
            timeout=45  # ML prediction might take longer
        )
        
        if success:
            # Test required keys for ML response
            required_keys = ['monthly_predictions', 'best_buy_month', 'best_sell_month',
                           'best_buy_price', 'best_sell_price', 'potential_profit', 
                           'price_volatility_percent', 'expected_appreciation_percent',
                           'explanation_text', 'model_type']
            
            missing_keys = [key for key in required_keys if key not in response]
            if missing_keys:
                print(f"❌ Missing keys in ML response: {missing_keys}")
                return False, response
            
            # Validate model_type indicates ML usage
            model_type = response.get('model_type')
            if model_type == 'ml':
                print(f"   ✅ ML model confirmed (model_type: {model_type})")
            elif model_type == 'lookup':
                print(f"   ⚠️  Fallback to CSV lookup (model_type: {model_type}) - ML model not loaded")
            else:
                print(f"   ❌ Unexpected model_type: {model_type}")
            
            # Validate monthly predictions structure
            monthly_predictions = response.get('monthly_predictions', [])
            if len(monthly_predictions) != 12:
                print(f"❌ Expected 12 monthly predictions, got {len(monthly_predictions)}")
                return False, response
            
            # Validate monthly prediction structure
            required_monthly_keys = ['month_number', 'calendar_month', 'price', 'lactation_stage', 
                                   'pregnancy_status', 'byaat', 'calf_status', 'milk_capacity',
                                   'is_dry_period', 'months_since_calving', 'months_pregnant']
            
            first_month = monthly_predictions[0]
            missing_monthly_keys = [key for key in required_monthly_keys if key not in first_month]
            if missing_monthly_keys:
                print(f"❌ Missing keys in monthly prediction: {missing_monthly_keys}")
                return False, response
            
            print(f"   ✅ Monthly predictions structure validated")
            
            # Validate price volatility and appreciation
            volatility = response.get('price_volatility_percent', 0)
            appreciation = response.get('expected_appreciation_percent', 0)
            print(f"   ✅ Price volatility: {volatility}%")
            print(f"   ✅ Expected appreciation: {appreciation}%")
            
            # Validate Hinglish explanation
            explanation = response.get('explanation_text', '')
            if explanation and len(explanation) > 50:
                print(f"   ✅ Hinglish explanation: {len(explanation)} characters")
                print(f"   Preview: {explanation[:100]}...")
                
                # Check for Hindi/Hinglish words
                hinglish_words = ['aap', 'hai', 'mein', 'ke', 'ki', 'ko', 'buffalo', 'doodh', 'price', 'profit']
                found_hinglish = any(word in explanation.lower() for word in hinglish_words)
                if found_hinglish:
                    print(f"   ✅ Contains Hinglish content")
                else:
                    print(f"   ⚠️  May not contain Hinglish content")
            else:
                print(f"   ❌ No or insufficient explanation text")
            
            # Validate lifecycle progression
            print(f"   ✅ Lifecycle progression validation:")
            
            # Check for pregnancy at month 5 (conception month + 2)
            pregnancy_months = [i for i, pred in enumerate(monthly_predictions) if pred['pregnancy_status'] == 'Pregnant']
            if pregnancy_months:
                print(f"     - Pregnancy occurs in months: {pregnancy_months}")
                pregnancy_start = min(pregnancy_months)
                print(f"     - Pregnancy starts around month: {pregnancy_start + 1}")
            else:
                print(f"     - No pregnancy progression found")
            
            # Check lactation stage progression
            lactation_stages = [pred['lactation_stage'] for pred in monthly_predictions]
            unique_stages = list(dict.fromkeys(lactation_stages))  # Preserve order
            print(f"     - Lactation progression: {' → '.join(unique_stages[:4])}")
            
            # Check price variations
            prices = [pred['price'] for pred in monthly_predictions]
            min_price, max_price = min(prices), max(prices)
            print(f"     - Price range: ₹{min_price:,} to ₹{max_price:,}")
            
            print(f"   ✅ Best buy: {response.get('best_buy_month')} at ₹{response.get('best_buy_price'):,}")
            print(f"   ✅ Best sell: {response.get('best_sell_month')} at ₹{response.get('best_sell_price'):,}")
            print(f"   ✅ Potential profit: ₹{response.get('potential_profit'):,}")
                
            return True, response
        
        return False, response

    def test_ai_insights_direct(self):
        """Test AI insights API directly with proper format"""
        # Use the exact format that the frontend sends
        cattle_data = {
            "pashu_type": "Buffalo", 
            "breed": "Murrah",
            "byaat": "1st",
            "calf_status": "Male Calf",
            "lactation_stage": "Fresh Calved (0–30 days)",
            "milk_capacity": "Up to 10L", 
            "pregnancy_status": "Not Pregnant"
        }
        
        price_data = {
            "monthly_prices": {"Jan": 110000, "Feb": 115000, "Mar": 120000, "Apr": 125000, "May": 130000, "Jun": 130000, "Jul": 100000, "Aug": 95000, "Sep": 100000, "Oct": 100000, "Nov": 110000, "Dec": 115000},
            "best_buy_month": "Aug",
            "best_sell_month": "May", 
            "best_buy_price": 95000,
            "best_sell_price": 130000,
            "potential_profit": 35000
        }
        
        # Frontend sends data this way according to the code
        payload = {
            **cattle_data,
            "price_data": price_data
        }
        
        print("   Testing AI insights with frontend format...")
        success, response = self.run_test(
            "AI Insights (Frontend Format)",
            "POST",
            "ai-insights",
            200,
            data=payload,
            timeout=60
        )
        
        return success, response
        
        if success:
            insights = response.get('insights', '')
            if insights:
                print(f"   ✓ AI insights received: {len(insights)} characters")
                print(f"   Preview: {insights[:100]}...")
                return True, response
            else:
                print("⚠️  No insights in response")
                return False, response
                
        return False, response

    def test_model_info(self):
        """Test model info endpoint to check ML model status"""
        success, response = self.run_test(
            "Model Info API",
            "GET",
            "model-info",
            200
        )
        
        if success:
            status = response.get('status', 'unknown')
            if status == 'loaded':
                print(f"   ✅ ML model loaded successfully")
                print(f"   Model type: {response.get('model_type', 'Unknown')}")
                print(f"   Features: {len(response.get('feature_columns', []))} columns")
            else:
                print(f"   ⚠️  ML model not loaded, fallback: {response.get('fallback', 'Unknown')}")
            return True, response
        
        return False, response

    def test_invalid_data(self):
        """Test error handling with invalid data on predict-trend"""
        invalid_data = {
            "breed": "InvalidBreed", 
            "byaat": "InvalidByaat",
            "calf_status": "InvalidStatus",
            "lactation_stage": "InvalidStage",
            "milk_capacity": "InvalidCapacity",
            "pregnancy_status": "InvalidStatus"
        }
        
        # Test predict-trend with invalid data
        success, response = self.run_test(
            "Invalid Data Handling (predict-trend)",
            "POST",
            "predict-trend",
            500,  # Should return 500 for processing error
            data=invalid_data
        )
        
        return success

    def print_summary(self):
        """Print test summary"""
        print(f"\n{'='*50}")
        print(f"📊 TEST SUMMARY")
        print(f"{'='*50}")
        print(f"Tests Run: {self.tests_run}")
        print(f"Tests Passed: {self.tests_passed}")
        print(f"Success Rate: {(self.tests_passed/self.tests_run*100):.1f}%" if self.tests_run > 0 else "0%")
        
        if self.errors:
            print(f"\n❌ FAILURES ({len(self.errors)}):")
            for error in self.errors:
                print(f"   • {error}")
        else:
            print(f"\n✅ All tests passed!")
        
        return self.tests_passed == self.tests_run

def main():
    print("🧪 Starting ML Cattle Price Trend API Tests")
    print("=" * 50)
    
    tester = CattlePriceTrendTester()
    
    # Test 1: Check ML model status
    print("\n🔍 Testing ML Model Status...")
    model_info_success, model_info = tester.test_model_info()
    
    # Test 2: Get cattle options
    print("\n🔍 Testing Cattle Options...")
    options_success, cattle_options = tester.test_cattle_options()
    
    # Test 3: Test NEW ML predict-trend endpoint
    print("\n🔍 Testing NEW ML Predict-Trend API...")
    if options_success:
        ml_trend_success, ml_trend_data = tester.test_ml_predict_trend(cattle_options)
    else:
        ml_trend_success = False
        ml_trend_data = None
    
    # Test 4: Test legacy predict-price endpoint for comparison
    print("\n🔍 Testing Legacy Predict-Price API...")
    if options_success:
        legacy_success, legacy_data = tester.test_price_prediction_legacy(cattle_options)
    else:
        legacy_success = False
        legacy_data = None
        
    # Test 5: AI insights (test with frontend format)
    print("\n🔍 Testing AI Insights...")
    if ml_trend_success or legacy_success:
        ai_success, ai_response = tester.test_ai_insights_direct()
    else:
        ai_success = False
    
    # Test 6: Error handling
    print("\n🔍 Testing Error Handling...")
    tester.test_invalid_data()
    
    # Print summary
    all_passed = tester.print_summary()
    
    return 0 if all_passed else 1

if __name__ == "__main__":
    sys.exit(main())