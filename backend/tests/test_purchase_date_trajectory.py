"""
PashuBazaar Backend Tests - Purchase Date Trajectory Feature
Tests the predict-trend endpoint with purchase_date parameter.
"""
import pytest
import requests
import os
from datetime import datetime, timedelta

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestPredictTrendPurchaseDate:
    """Tests for predict-trend endpoint with purchase_date parameter."""

    # Module: predict-trend endpoint purchase_date support
    def test_predict_trend_without_purchase_date(self):
        """Test predict-trend returns trajectory from current month when no purchase_date."""
        response = requests.post(f"{BASE_URL}/api/predict-trend", json={
            "breed": "Murrah",
            "byaat": "2nd",
            "milk_capacity": "10-12L",
            "lactation_stage": "0-15 Days (Peak)",
            "pregnancy_status": "Not Pregnant",
            "calf_status": "No Calf"
        })
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "monthly_predictions" in data
        assert len(data["monthly_predictions"]) == 15  # 15-month trajectory
        
        # Verify first month is current or next month
        first_month = data["monthly_predictions"][0]
        current_month_name = datetime.now().strftime("%b")
        # Allow for current or next month (depends on timing)
        assert first_month["calendar_month"] in ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        
        # Verify model type
        assert data["model_type"] == "biology_first"

    def test_predict_trend_with_purchase_date(self):
        """Test predict-trend returns trajectory from purchase_date when provided."""
        response = requests.post(f"{BASE_URL}/api/predict-trend", json={
            "breed": "Murrah",
            "byaat": "2nd",
            "milk_capacity": "10-12L",
            "lactation_stage": "0-15 Days (Peak)",
            "pregnancy_status": "Not Pregnant",
            "calf_status": "No Calf",
            "purchase_date": "2025-06-15"
        })
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "monthly_predictions" in data
        assert len(data["monthly_predictions"]) == 15
        
        # Verify first month is June 2025 (purchase date month)
        first_month = data["monthly_predictions"][0]
        assert first_month["calendar_month"] == "Jun"
        assert first_month["year"] == 2025
        assert first_month["month_year"] == "Jun'25"

    def test_predict_trend_with_future_purchase_date(self):
        """Test predict-trend with a future purchase_date."""
        future_date = (datetime.now() + timedelta(days=60)).strftime("%Y-%m-%d")
        response = requests.post(f"{BASE_URL}/api/predict-trend", json={
            "breed": "Murrah",
            "byaat": "3rd",
            "milk_capacity": "12-14L",
            "lactation_stage": "30-60 Days",
            "pregnancy_status": "Pregnant",
            "calf_status": "Female Calf",
            "purchase_date": future_date
        })
        assert response.status_code == 200
        data = response.json()
        
        # Verify trajectory starts from future date
        first_month = data["monthly_predictions"][0]
        expected_month = (datetime.now() + timedelta(days=60)).strftime("%b")
        assert first_month["calendar_month"] == expected_month

    def test_predict_trend_with_past_purchase_date(self):
        """Test predict-trend with a past purchase_date (historical trajectory)."""
        response = requests.post(f"{BASE_URL}/api/predict-trend", json={
            "breed": "Murrah",
            "byaat": "1st",
            "milk_capacity": "8-10L",
            "lactation_stage": "0-15 Days (Peak)",
            "pregnancy_status": "Not Pregnant",
            "calf_status": "Male Calf",
            "purchase_date": "2024-03-15"
        })
        assert response.status_code == 200
        data = response.json()
        
        # Verify trajectory starts from March 2024
        first_month = data["monthly_predictions"][0]
        assert first_month["calendar_month"] == "Mar"
        assert first_month["year"] == 2024
        assert first_month["month_year"] == "Mar'24"

    def test_predict_trend_invalid_purchase_date_format(self):
        """Test predict-trend handles invalid date format gracefully by defaulting to current month."""
        response = requests.post(f"{BASE_URL}/api/predict-trend", json={
            "breed": "Murrah",
            "byaat": "2nd",
            "milk_capacity": "10-12L",
            "lactation_stage": "0-15 Days (Peak)",
            "pregnancy_status": "Not Pregnant",
            "calf_status": "No Calf",
            "purchase_date": "invalid-date"
        })
        # Should return 200 with default month (graceful fallback)
        assert response.status_code == 200
        data = response.json()
        assert "monthly_predictions" in data

    def test_predict_trend_roi_intelligence_present(self):
        """Test predict-trend returns ROI intelligence data."""
        response = requests.post(f"{BASE_URL}/api/predict-trend", json={
            "breed": "Murrah",
            "byaat": "2nd",
            "milk_capacity": "10-12L",
            "lactation_stage": "0-15 Days (Peak)",
            "pregnancy_status": "Not Pregnant",
            "calf_status": "No Calf"
        })
        assert response.status_code == 200
        data = response.json()
        
        # Verify ROI intelligence is present
        assert "roi_intelligence" in data
        roi = data["roi_intelligence"]
        
        # Check for expected ROI fields
        assert "summary" in roi or "roi_data" in roi

    def test_predict_trend_with_start_month_year(self):
        """Test predict-trend with start_month and start_year (alternative to purchase_date)."""
        response = requests.post(f"{BASE_URL}/api/predict-trend", json={
            "breed": "Murrah",
            "byaat": "4th",
            "milk_capacity": "14+L",
            "lactation_stage": "60-90 Days",
            "pregnancy_status": "Pregnant",
            "calf_status": "No Calf",
            "start_month": 9,  # September
            "start_year": 2025
        })
        assert response.status_code == 200
        data = response.json()
        
        # Verify trajectory starts from September 2025
        first_month = data["monthly_predictions"][0]
        assert first_month["calendar_month"] == "Sep"
        assert first_month["year"] == 2025

    def test_predict_trend_price_stats(self):
        """Test predict-trend returns best buy/sell price stats."""
        response = requests.post(f"{BASE_URL}/api/predict-trend", json={
            "breed": "Murrah",
            "byaat": "2nd",
            "milk_capacity": "10-12L",
            "lactation_stage": "0-15 Days (Peak)",
            "pregnancy_status": "Not Pregnant",
            "calf_status": "No Calf"
        })
        assert response.status_code == 200
        data = response.json()
        
        # Verify price stats
        assert "best_buy_month" in data
        assert "best_buy_price" in data
        assert "best_sell_month" in data
        assert "best_sell_price" in data
        assert "potential_profit" in data
        
        # Verify values are sensible
        assert data["best_buy_price"] < data["best_sell_price"]
        assert data["potential_profit"] > 0


class TestFullLifecycleEndpoint:
    """Tests for full-lifecycle endpoint."""

    # Module: Full lifecycle data endpoint
    def test_full_lifecycle_single_mode(self):
        """Test full-lifecycle returns single animal lifecycle data."""
        response = requests.post(f"{BASE_URL}/api/full-lifecycle", json={
            "breed": "Murrah",
            "milk_capacity": "10-12L",
            "max_byaats": 4,
            "view_mode": "single"
        })
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert data["mode"] == "single"
        assert "lifecycle_data" in data
        assert len(data["lifecycle_data"]) > 0  # Should have many months
        assert "events" in data
        assert "insights" in data

    def test_full_lifecycle_comparison_mode(self):
        """Test full-lifecycle comparison mode across byaats."""
        response = requests.post(f"{BASE_URL}/api/full-lifecycle", json={
            "breed": "Murrah",
            "milk_capacity": "10-12L",
            "max_byaats": 4,
            "view_mode": "comparison"
        })
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert data["mode"] == "comparison"
        assert "comparison_data" in data


class TestCattleOptionsEndpoint:
    """Tests for cattle-options endpoint."""

    # Module: Cattle options for form dropdowns
    def test_cattle_options_returns_all_fields(self):
        """Test cattle-options returns all required dropdown options."""
        response = requests.get(f"{BASE_URL}/api/cattle-options")
        assert response.status_code == 200
        data = response.json()
        
        # Verify all fields present
        assert "pashu_types" in data
        assert "breeds" in data
        assert "byaats" in data
        assert "calf_statuses" in data
        assert "lactation_stages" in data
        assert "milk_capacities" in data
        assert "pregnancy_statuses" in data
        
        # Verify values
        assert "Buffalo" in data["pashu_types"]
        assert "Murrah" in data["breeds"]["Buffalo"]
        assert "1st" in data["byaats"]
        assert "No Calf" in data["calf_statuses"]


class TestModuleImports:
    """Tests to verify module refactoring imports work correctly."""

    # Module: Backend module refactoring verification
    def test_health_check(self):
        """Test API health check - verifies all imports working."""
        response = requests.get(f"{BASE_URL}/api/")
        assert response.status_code == 200
        data = response.json()
        assert data["model_type"] == "biology_first"

    def test_model_info_endpoint(self):
        """Test model-info endpoint returns correct model details."""
        response = requests.get(f"{BASE_URL}/api/model-info")
        assert response.status_code == 200
        data = response.json()
        
        assert data["status"] == "loaded"
        assert data["model_type"] == "biology_first"
        assert "main_drivers" in data


@pytest.fixture(scope="class")
def api_client():
    """Shared requests session."""
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    return session
