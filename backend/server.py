"""
PashuBazaar Trends API
Production FastAPI Server with ML-based Price Prediction
"""
from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone
import pandas as pd

# Load environment
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Import ML components
from biology_first_model import (
    BiologyFirstPricingModel, 
    BiologyFirstSimulator, 
    BiologyFirstExplainer,
    FullLifecycleEngine,
    create_initial_state,
    LACTATION_STAGE_NAMES,
    MILK_CAPACITY_ORDER,
    BYAAT_ORDER,
    MONTHS
)

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Load CSV for options (fallback)
CSV_PATH = ROOT_DIR / 'data' / 'cattle_prices.csv'
cattle_df = pd.read_csv(CSV_PATH)
cattle_df.columns = cattle_df.columns.str.strip()

# Initialize Biology-First ML components
pricing_model = BiologyFirstPricingModel()
simulator = BiologyFirstSimulator(pricing_model)
explainer = BiologyFirstExplainer()
lifecycle_engine = FullLifecycleEngine(pricing_model)

# Create the main app
app = FastAPI(
    title="PashuBazaar Trends API",
    description="ML-powered cattle price prediction with lifecycle simulation",
    version="2.0.0"
)

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# ============== Pydantic Models ==============

class StatusCheck(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class StatusCheckCreate(BaseModel):
    client_name: str

class PredictTrendRequest(BaseModel):
    """Request model for price trend prediction."""
    breed: str = Field(..., description="Cattle breed (e.g., Murrah)")
    byaat: str = Field(..., description="Byaat/parity (1st, 2nd, 3rd, 4th+)")
    milk_capacity: str = Field(..., description="Milk capacity per day")
    lactation_stage: str = Field(..., description="Current lactation stage")
    pregnancy_status: str = Field(..., description="Pregnant or Not Pregnant")
    calf_status: str = Field(default="No Calf", description="Calf status")
    start_month: Optional[int] = Field(None, description="Starting month (1-12), defaults to current")
    start_year: Optional[int] = Field(None, description="Starting year (e.g., 2026), defaults to current")
    purchase_date: Optional[str] = Field(None, description="Purchase date in YYYY-MM-DD format for investment tracking")

class MonthlyPrediction(BaseModel):
    """Monthly prediction details."""
    month_number: int
    calendar_month: str
    month_year: Optional[str] = None  # Month with year (e.g., "Feb'26")
    year: Optional[int] = None  # Full year (e.g., 2026)
    price: int
    lactation_stage: str
    pregnancy_status: str
    byaat: str
    calf_status: str
    milk_capacity: str
    is_dry_period: bool
    months_since_calving: int
    months_pregnant: int
    days_since_calving: Optional[int] = None  # Day-level tracking
    lactation_value_factor: Optional[float] = None  # Biology factor for transparency

class PredictTrendResponse(BaseModel):
    """Response model for price trend prediction."""
    monthly_predictions: List[MonthlyPrediction]
    best_buy_month: str
    best_buy_price: int
    best_sell_month: str
    best_sell_price: int
    potential_profit: int
    price_volatility_percent: float
    expected_appreciation_percent: float
    explanation_text: str
    model_type: str = "ml"  # "ml" or "lookup"

class CattleOptions(BaseModel):
    """Available options for cattle form."""
    pashu_types: List[str]
    breeds: Dict[str, List[str]]
    byaats: List[str]
    calf_statuses: List[str]
    lactation_stages: List[str]
    milk_capacities: List[str]
    pregnancy_statuses: List[str]

class AIInsightsRequest(BaseModel):
    """Request for AI insights."""
    pashu_type: str = "Buffalo"
    breed: str
    byaat: str
    calf_status: str
    lactation_stage: str
    milk_capacity: str
    pregnancy_status: str
    price_data: Optional[dict] = None

# ============== Helper Functions ==============

def get_unique_values(column: str) -> List[str]:
    """Get unique values from CSV column."""
    return cattle_df[column].dropna().unique().tolist()

def get_breeds_by_pashu_type() -> Dict[str, List[str]]:
    """Get breeds grouped by pashu type."""
    breeds_dict = {}
    for pashu_type in cattle_df['Pashu Type'].unique():
        breeds = cattle_df[cattle_df['Pashu Type'] == pashu_type]['Breed'].unique().tolist()
        breeds_dict[pashu_type] = breeds
    return breeds_dict

# ============== API Endpoints ==============

@api_router.get("/")
async def root():
    """API health check."""
    return {
        "message": "PashuBazaar Trends API v2.0 - Biology First Model",
        "model_type": "biology_first",
        "description": "Price driven by milk yield, lactation stage, pregnancy - seasonal effects are secondary"
    }

@api_router.get("/cattle-options", response_model=CattleOptions)
async def get_cattle_options():
    """Get all available options for cattle input form."""
    return CattleOptions(
        pashu_types=get_unique_values('Pashu Type'),
        breeds=get_breeds_by_pashu_type(),
        byaats=['1st', '2nd', '3rd', '4th', '5th', '6th+'],
        calf_statuses=['No Calf', 'Male Calf', 'Female Calf'],
        lactation_stages=[
            '0-15 Days (Peak)',
            '15-30 Days (Peak)',
            '30-60 Days',
            '60-90 Days',
            '90+ Days'
        ],
        milk_capacities=['6-8L', '8-10L', '10-12L', '12-14L', '14+L'],
        pregnancy_statuses=['Not Pregnant', 'Pregnant']
    )

@api_router.post("/predict-trend")
async def predict_trend(request: PredictTrendRequest):
    """
    Predict 15-month price trajectory using Biology-First model.
    
    Price is driven by:
    1. MILK YIELD (main driver) - based on lactation stage
    2. Pregnancy premium
    3. Byaat multiplier
    4. Seasonal effects (secondary - only ±10-15%)
    
    If purchase_date is provided, trajectory starts from that date.
    """
    try:
        from datetime import datetime
        
        # Determine start month and year
        if request.purchase_date:
            # Parse purchase date and use as starting point
            try:
                purchase_dt = datetime.strptime(request.purchase_date, "%Y-%m-%d")
                start_month = purchase_dt.month - 1  # 0-indexed
                start_year = purchase_dt.year
            except ValueError:
                start_month = datetime.now().month - 1
                start_year = datetime.now().year
        elif request.start_month and request.start_year:
            start_month = request.start_month - 1
            start_year = request.start_year
        elif request.start_month:
            start_month = request.start_month - 1
            start_year = datetime.now().year
        else:
            start_month = datetime.now().month - 1
            start_year = datetime.now().year
        
        # Create initial state
        initial_state = create_initial_state(
            breed=request.breed,
            byaat=request.byaat,
            lactation_stage=request.lactation_stage,
            milk_capacity=request.milk_capacity,
            pregnancy_status=request.pregnancy_status,
            calf_status=request.calf_status,
            start_month=start_month,
            start_year=start_year
        )
        
        # Simulate 15-month trajectory using biology-first model
        trajectory = simulator.simulate_trajectory(initial_state, 15)
        
        # Calculate ROI Intelligence
        try:
            roi_intelligence = simulator.calculate_roi_intelligence(trajectory)
            logging.info(f"ROI calculated: {roi_intelligence.get('summary', {})}")
        except Exception as roi_err:
            logging.error(f"ROI calculation error: {roi_err}")
            roi_intelligence = {}
        
        # Calculate stats
        prices = [t['price'] for t in trajectory]
        min_idx = prices.index(min(prices))
        max_idx = prices.index(max(prices))
        
        # Generate explanation
        explanation = explainer.generate_explanation(trajectory, {
            'breed': request.breed,
            'byaat': request.byaat,
            'lactation_stage': request.lactation_stage,
            'milk_capacity': request.milk_capacity,
            'pregnancy_status': request.pregnancy_status,
            'calf_status': request.calf_status
        })
        
        # Generate ROI explanation
        try:
            roi_explanation = simulator.generate_roi_ai_explanation(roi_intelligence, trajectory)
        except Exception as roi_exp_err:
            logging.error(f"ROI explanation error: {roi_exp_err}")
            roi_explanation = ""
        
        logging.info(f"Building response with ROI data present: {bool(roi_intelligence)}")
        
        # Build response
        response_data = {
            'monthly_predictions': [MonthlyPrediction(**t).model_dump() for t in trajectory],
            'best_buy_month': trajectory[min_idx]['calendar_month'],
            'best_buy_price': min(prices),
            'best_sell_month': trajectory[max_idx]['calendar_month'],
            'best_sell_price': max(prices),
            'potential_profit': max(prices) - min(prices),
            'price_volatility_percent': round((max(prices) - min(prices)) / (sum(prices)/len(prices)) * 100, 1),
            'expected_appreciation_percent': round((max(prices) - min(prices)) / min(prices) * 100, 1),
            'explanation_text': explanation,
            'model_type': "biology_first",
            'roi_intelligence': roi_intelligence,
            'roi_explanation': roi_explanation
        }
        
        return response_data
    
    except Exception as e:
        logging.error(f"Prediction error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Legacy endpoint for backward compatibility
@api_router.post("/predict-price")
async def predict_price_legacy(request: dict):
    """Legacy endpoint - redirects to new predict-trend."""
    trend_request = PredictTrendRequest(
        breed=request.get('breed', 'Murrah'),
        byaat=request.get('byaat', '1st'),
        lactation_stage=request.get('lactation_stage', 'Fresh Calved (0–30 days)'),
        milk_capacity=request.get('milk_capacity', 'Up to 10L'),
        pregnancy_status=request.get('pregnancy_status', 'Not Pregnant'),
        calf_status=request.get('calf_status', 'No Calf')
    )
    
    result = await predict_trend(trend_request)
    
    # Convert to legacy format
    monthly_prices = {p.calendar_month: p.price for p in result.monthly_predictions}
    
    return {
        'monthly_prices': monthly_prices,
        'best_buy_month': result.best_buy_month,
        'best_buy_price': result.best_buy_price,
        'best_sell_month': result.best_sell_month,
        'best_sell_price': result.best_sell_price,
        'potential_profit': result.potential_profit,
        'lifecycle_projection': [p.model_dump() for p in result.monthly_predictions],
        'monthly_predictions': [p.model_dump() for p in result.monthly_predictions],
        'explanation_text': result.explanation_text,
        'model_type': result.model_type,
        'price_volatility_percent': result.price_volatility_percent,
        'expected_appreciation_percent': result.expected_appreciation_percent
    }

@api_router.post("/ai-insights")
async def get_ai_insights(request: AIInsightsRequest):
    """
    Get AI-powered insights about cattle price trends.
    Uses OpenAI for enhanced insights, falls back to biology-first explanation.
    """
    from emergentintegrations.llm.chat import LlmChat, UserMessage
    
    openai_key = os.environ.get('OPENAI_API_KEY')
    price_data = request.price_data or {}
    trajectory = price_data.get('monthly_predictions', price_data.get('lifecycle_projection', []))
    
    # Build lifecycle summary with milk yield factors
    lifecycle_summary = ""
    if trajectory:
        lifecycle_summary = "\n\nCattle Lifecycle Projection (Biology-First Model):\n"
        for item in trajectory[:6]:
            stage = item.get('lactation_stage', '')[:20]
            preg = item.get('pregnancy_status', '')
            price = item.get('price', 0)
            milk_factor = item.get('milk_yield_factor', 1.0)
            dry = '[DRY]' if item.get('is_dry_period') else ''
            lifecycle_summary += f"- Month {item.get('month_number', '')}: {stage} | Milk:{milk_factor:.0%} | {preg} | ₹{price:,} {dry}\n"
    
    prompt = f"""Aap ek cattle market expert ho. User ne ye cattle details diye hain:

Breed: {request.breed}
Byaat (Parity): {request.byaat}
Lactation Stage: {request.lactation_stage}
Milk Capacity: {request.milk_capacity}
Pregnancy Status: {request.pregnancy_status}
{lifecycle_summary}

Best Buy Month: {price_data.get('best_buy_month', 'N/A')} @ ₹{price_data.get('best_buy_price', 0):,}
Best Sell Month: {price_data.get('best_sell_month', 'N/A')} @ ₹{price_data.get('best_sell_price', 0):,}
Potential Profit: ₹{price_data.get('potential_profit', 0):,}

IMPORTANT CONTEXT - Biology-First Pricing:
- MAIN driver: Milk yield (lactation stage) - accounts for 60-70% of price variation
- Pregnancy premium: ₹15,000 added when pregnant
- Seasonal effect: Only 10-15% (NOT 35%)
- Dry period: Lowest prices when buffalo stops milking

Please provide practical Hinglish advice:
1. How milk yield decline affects price month-by-month
2. Why pregnancy adds premium (future calf value)
3. Best strategy considering this animal's specific lifecycle position

Keep response under 200 words, farmer-friendly language."""

    if openai_key:
        try:
            chat = LlmChat(
                api_key=openai_key,
                session_id=f"cattle-insights-{uuid.uuid4()}",
                system_message="You are a helpful cattle market advisor who speaks in Hinglish. Explain how BIOLOGY (milk yield, pregnancy) drives price more than calendar month."
            ).with_model("openai", "gpt-4o")
            
            response = await chat.send_message(UserMessage(text=prompt))
            return {"insights": response}
        except Exception as e:
            logging.error(f"AI insights error: {e}")
    
    # Fallback to biology-first explanation
    if trajectory:
        explanation = explainer.generate_explanation(trajectory, {
            'breed': request.breed,
            'byaat': request.byaat,
            'lactation_stage': request.lactation_stage,
            'milk_capacity': request.milk_capacity,
            'pregnancy_status': request.pregnancy_status,
            'calf_status': request.calf_status
        })
        return {"insights": explanation}
    
    return {"insights": "Price data required. Please run prediction first."}

@api_router.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate):
    """Create a status check entry."""
    status_dict = input.model_dump()
    status_obj = StatusCheck(**status_dict)
    doc = status_obj.model_dump()
    doc['timestamp'] = doc['timestamp'].isoformat()
    await db.status_checks.insert_one(doc)
    return status_obj

@api_router.get("/status", response_model=List[StatusCheck])
async def get_status_checks():
    """Get all status checks."""
    status_checks = await db.status_checks.find({}, {"_id": 0}).to_list(1000)
    for check in status_checks:
        if isinstance(check['timestamp'], str):
            check['timestamp'] = datetime.fromisoformat(check['timestamp'])
    return status_checks

@api_router.get("/model-info")
async def get_model_info():
    """Get information about the pricing model."""
    return {
        "status": "loaded",
        "model_type": "biology_first",
        "description": "Price driven by milk yield (lactation stage), pregnancy premium, byaat multiplier",
        "seasonal_effect": "10-15% only",
        "main_drivers": [
            "milk_yield_factor (60-70%)",
            "pregnancy_premium (₹15K)",
            "byaat_multiplier",
            "seasonal_adjustment (10-15%)"
        ]
    }

# ============== FULL LIFECYCLE ENDPOINT ==============

class FullLifecycleRequest(BaseModel):
    """Request for full biological lifecycle data."""
    breed: str = 'Murrah'
    milk_capacity: str = '10-12L'
    max_byaats: int = 4
    include_growth_phase: bool = True
    seasonal_overlay: bool = True
    calf_gender: str = 'No Calf'
    view_mode: str = 'single'  # 'single' or 'comparison'

@api_router.post("/full-lifecycle")
async def get_full_lifecycle(request: FullLifecycleRequest):
    """
    Get full biological lifecycle price trajectory from birth through multiple byaats.
    Shows price evolution over 10+ years including growth, lactation, dry periods, and aging.
    """
    try:
        # Parse milk capacity
        milk_capacity_map = {
            '6-8L': 0, '8-10L': 1, '10-12L': 2, '12-14L': 3, '14+L': 4
        }
        milk_encoded = milk_capacity_map.get(request.milk_capacity, 2)
        
        # Parse calf gender
        calf_map = {'No Calf': 0, 'Male Calf': 2, 'Female Calf': 3}
        calf_encoded = calf_map.get(request.calf_gender, 0)
        
        if request.view_mode == 'comparison':
            # Generate comparison data across byaats
            comparison_data = lifecycle_engine.generate_comparison_data(
                breed=request.breed,
                milk_capacity=milk_encoded,
                max_byaats=request.max_byaats
            )
            return {
                'mode': 'comparison',
                'comparison_data': comparison_data,
                'breed': request.breed,
                'milk_capacity': request.milk_capacity
            }
        else:
            # Generate single animal lifecycle
            lifecycle_result = lifecycle_engine.generate_full_lifecycle(
                breed=request.breed,
                milk_capacity=milk_encoded,
                max_byaats=request.max_byaats,
                include_growth_phase=request.include_growth_phase,
                seasonal_overlay=request.seasonal_overlay,
                calf_gender_impact=calf_encoded
            )
            
            # Generate AI explanation
            ai_explanation = lifecycle_engine.generate_ai_lifecycle_explanation(
                lifecycle_result['insights'],
                request.breed
            )
            
            return {
                'mode': 'single',
                'lifecycle_data': lifecycle_result['lifecycle_data'],
                'events': lifecycle_result['events'],
                'insights': lifecycle_result['insights'],
                'ai_explanation': ai_explanation,
                'config': lifecycle_result['config'],
                'breed': request.breed,
                'milk_capacity': request.milk_capacity
            }
    
    except Exception as e:
        logging.error(f"Full lifecycle error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ============== HOLDING STRATEGY SIMULATOR ENDPOINT ==============

class HoldingStrategyRequest(BaseModel):
    """Request for holding strategy simulation."""
    breed: str = 'Murrah'
    byaat: str = '2nd'
    milk_capacity: str = '10-12L'
    lactation_stage: str = '0-15 Days (Peak)'
    pregnancy_status: str = 'Not Pregnant'
    calf_status: str = 'No Calf'
    buy_month: int = 1
    sell_month: int = 12
    # Operating parameters for Cashflow ROI
    milk_price_per_liter: Optional[int] = 55
    feed_cost_per_day: Optional[int] = 250
    vet_maintenance_monthly: Optional[int] = 1500

@api_router.post("/simulate-holding")
async def simulate_holding_strategy(request: HoldingStrategyRequest):
    """
    Simulate a buy-hold-sell strategy with 3-Layer ROI analysis.
    Returns Capital ROI, Cashflow ROI, Risk-Adjusted ROI, and strategy recommendations.
    """
    try:
        from datetime import datetime
        start_month = datetime.now().month - 1
        
        # Create initial state
        initial_state = create_initial_state(
            breed=request.breed,
            byaat=request.byaat,
            lactation_stage=request.lactation_stage,
            milk_capacity=request.milk_capacity,
            pregnancy_status=request.pregnancy_status,
            calf_status=request.calf_status,
            start_month=start_month
        )
        
        # Generate trajectory
        trajectory = simulator.simulate_trajectory(initial_state, 15)
        
        # Operating parameters
        operating_params = {
            'milk_price_per_liter': request.milk_price_per_liter,
            'feed_cost_per_day': request.feed_cost_per_day,
            'vet_maintenance_monthly': request.vet_maintenance_monthly
        }
        
        # Simulate the holding strategy with 3-layer ROI
        result = simulator.simulate_holding_strategy(
            trajectory,
            request.buy_month,
            request.sell_month,
            operating_params
        )
        
        return result
    
    except Exception as e:
        logging.error(f"Holding strategy error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ============== ACTUAL INVESTMENT ROI ENDPOINT ==============

class ActualInvestmentRequest(BaseModel):
    """Request for actual investment ROI calculation."""
    # Animal details
    breed: str = 'Murrah'
    byaat: str = '2nd'
    milk_capacity: str = '10-12L'
    lactation_stage: str = '0-15 Days (Peak)'
    pregnancy_status: str = 'Not Pregnant'
    calf_status: str = 'No Calf'
    
    # User's actual investment details
    purchase_date: str  # ISO format: "2025-06-15"
    purchase_price: int  # Actual price paid
    
    # Operating assumptions (defaults provided)
    milk_price_per_liter: Optional[int] = 55
    feed_cost_per_day: Optional[int] = 250
    vet_maintenance_monthly: Optional[int] = 1500
    peak_milk_capacity: Optional[float] = 9.0  # L/day

@api_router.post("/actual-investment-roi")
async def calculate_actual_investment_roi(request: ActualInvestmentRequest):
    """
    Calculate ROI based on user's actual investment.
    
    Takes purchase date and price, calculates holding period,
    then computes Capital ROI, Cashflow ROI, and Risk-Adjusted ROI.
    """
    try:
        from datetime import datetime, date
        
        # Parse purchase date
        try:
            purchase_date = datetime.strptime(request.purchase_date, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD")
        
        current_date = date.today()
        
        # Calculate holding period
        holding_days = (current_date - purchase_date).days
        holding_months = holding_days / 30.0
        
        # Edge case: insufficient holding period
        if holding_days < 30:
            return {
                "error": "insufficient_data",
                "message": "Holding period too short. Need at least 1 month for ROI analysis.",
                "holding_days": holding_days,
                "holding_months": round(holding_months, 1)
            }
        
        # Get current month for trajectory calculation
        start_month = purchase_date.month - 1  # 0-indexed
        
        # Create initial state at purchase time
        initial_state = create_initial_state(
            breed=request.breed,
            byaat=request.byaat,
            lactation_stage=request.lactation_stage,
            milk_capacity=request.milk_capacity,
            pregnancy_status=request.pregnancy_status,
            calf_status=request.calf_status,
            start_month=start_month
        )
        
        # Generate trajectory from purchase date to now
        months_needed = int(holding_months) + 2
        trajectory = simulator.simulate_trajectory(initial_state, max(months_needed, 3))
        
        # Get current estimated price (last point in trajectory up to holding period)
        current_month_index = min(int(holding_months), len(trajectory) - 1)
        current_state = trajectory[current_month_index]
        current_estimated_price = current_state['price']
        
        # Operating parameters
        operating_params = {
            'milk_price_per_liter': request.milk_price_per_liter,
            'feed_cost_per_day': request.feed_cost_per_day,
            'vet_maintenance_monthly': request.vet_maintenance_monthly,
            'peak_daily_milk': request.peak_milk_capacity
        }
        
        # ========== 1. CAPITAL ROI (Actual) ==========
        capital_gain = current_estimated_price - request.purchase_price
        capital_roi_percent = (capital_gain / request.purchase_price) * 100 if request.purchase_price > 0 else 0
        annualized_capital_roi = (capital_roi_percent / holding_months) * 12 if holding_months > 0 else 0
        
        # ========== 2. CASHFLOW ROI (Actual Milk Income) ==========
        total_milk_revenue = 0
        total_operating_cost = 0
        lactating_days = 0
        dry_days = 0
        monthly_breakdown = []
        
        # Simulate each month
        for month_idx in range(int(holding_months)):
            if month_idx >= len(trajectory):
                break
                
            month_data = trajectory[month_idx]
            is_dry = month_data.get('is_dry_period', False)
            days_since_calving = month_data.get('days_since_calving', 0)
            
            # Milk factor based on lactation stage
            if is_dry:
                milk_factor = 0
                dry_days += 30
            else:
                lactating_days += 30
                if days_since_calving < 30:
                    milk_factor = 1.0
                elif days_since_calving < 60:
                    milk_factor = 0.95
                elif days_since_calving < 90:
                    milk_factor = 0.90
                elif days_since_calving < 180:
                    milk_factor = 0.80
                elif days_since_calving < 270:
                    milk_factor = 0.65
                else:
                    milk_factor = 0.50
            
            # Monthly calculations
            monthly_milk = request.peak_milk_capacity * milk_factor * 30
            monthly_milk_revenue = monthly_milk * request.milk_price_per_liter
            monthly_operating_cost = request.feed_cost_per_day * 30 + request.vet_maintenance_monthly
            
            total_milk_revenue += monthly_milk_revenue
            total_operating_cost += monthly_operating_cost
            
            monthly_breakdown.append({
                'month': month_idx + 1,
                'calendar_month': month_data.get('month_year', month_data.get('calendar_month', '')),
                'milk_factor': round(milk_factor, 2),
                'milk_produced_liters': round(monthly_milk, 1),
                'milk_revenue': round(monthly_milk_revenue),
                'operating_cost': round(monthly_operating_cost),
                'net_cashflow': round(monthly_milk_revenue - monthly_operating_cost),
                'is_dry_period': is_dry
            })
        
        net_cashflow = total_milk_revenue - total_operating_cost
        cashflow_roi_percent = (net_cashflow / request.purchase_price) * 100 if request.purchase_price > 0 else 0
        
        # ========== 3. RISK-ADJUSTED ROI ==========
        combined_roi = capital_roi_percent + cashflow_roi_percent
        
        # Calculate risk factors based on current state
        byaat_num = int(request.byaat[0]) if request.byaat[0].isdigit() else 1
        
        conception_risk = 0.70 if byaat_num >= 5 else (0.85 if byaat_num >= 4 else 0.92)
        milk_volatility = 0.92
        aging_factor = 0.85 if byaat_num >= 5 else (0.92 if byaat_num >= 4 else 1.0)
        health_buffer = 0.95
        
        # Seasonality based on current month
        current_month_name = current_date.strftime('%b')
        q3_months = ['Jul', 'Aug', 'Sep']
        q2_months = ['Apr', 'May', 'Jun']
        if current_month_name in q3_months:
            seasonality_risk = 0.92
        elif current_month_name in q2_months:
            seasonality_risk = 1.0
        else:
            seasonality_risk = 0.96
        
        risk_probability_score = conception_risk * milk_volatility * seasonality_risk * aging_factor * health_buffer
        risk_probability_score = max(0.75, min(0.95, risk_probability_score))
        
        risk_adjusted_roi = combined_roi * risk_probability_score
        
        # Risk level
        if risk_probability_score >= 0.90:
            risk_level = 'Low'
        elif risk_probability_score >= 0.82:
            risk_level = 'Medium'
        else:
            risk_level = 'High'
        
        # ========== STRATEGY CLASSIFICATION ==========
        if capital_roi_percent > 30 and cashflow_roi_percent < 10:
            strategy_type = 'Short-Term Flip'
            strategy_desc = 'Capital appreciation focused'
        elif cashflow_roi_percent > 15 and capital_roi_percent < 20:
            strategy_type = 'Milk Yield Strategy'
            strategy_desc = 'Cashflow income focused'
        elif capital_roi_percent > 20 and cashflow_roi_percent > 10:
            strategy_type = 'Balanced Strategy'
            strategy_desc = 'Good capital + cashflow balance'
        elif risk_adjusted_roi < 5:
            strategy_type = 'High Risk / Low Reward'
            strategy_desc = 'Consider exit strategy'
        else:
            strategy_type = 'Moderate Opportunity'
            strategy_desc = 'Average performance'
        
        # ========== SMART INSIGHTS (Hinglish) ==========
        insights = []
        
        # Insight based on ROI breakdown
        if capital_roi_percent > 20 and cashflow_roi_percent < 0:
            insights.append("Aapne sahi time pe buy kiya tha! Capital appreciation strong hai, lekin dry period ki wajah se milk income kam rahi.")
        elif cashflow_roi_percent > 15 and capital_roi_percent < 10:
            insights.append("Yeh pashu resale se zyada milk income ke liye profitable raha. Cashflow strong hai!")
        elif capital_roi_percent < 5 and cashflow_roi_percent < 5:
            insights.append("Entry timing thoda weak tha. Next calving cycle ka wait karna better ho sakta hai.")
        elif risk_adjusted_roi > 30:
            insights.append("Excellent investment! Both capital aur cashflow ROI healthy hai.")
        
        # Warning for peak purchase
        if capital_roi_percent < -5:
            insights.append("⚠️ Aapne peak pricing ke paas purchase kiya tha. Future ROI next calving pe depend karega.")
        
        # Holding period insight
        if holding_months < 6:
            insights.append(f"Abhi sirf {int(holding_months)} months hold kiya hai. 6+ months ke baad clearer picture milegi.")
        
        # Dry period warning
        if dry_days > lactating_days:
            insights.append(f"⚠️ {int(dry_days/30)} months dry period mein gaye, isliye cashflow negative hai.")
        
        # Generate AI explanation
        ai_explanation = f"""**Aapka Actual Investment Analysis** 📊

**Investment Summary:**
• Purchase: {purchase_date.strftime('%d %b %Y')} @ ₹{request.purchase_price:,}
• Current Value: ₹{current_estimated_price:,}
• Holding Period: {int(holding_months)} months ({holding_days} days)

**ROI Breakdown:**
┌─────────────────────────────────┐
│ Capital ROI:        {capital_roi_percent:+.1f}%      │
│ Cashflow ROI:       {cashflow_roi_percent:+.1f}%      │
│ Combined ROI:       {combined_roi:+.1f}%      │
│ Risk-Adjusted ROI:  {risk_adjusted_roi:+.1f}%      │
│ Risk Level:         {risk_level}           │
└─────────────────────────────────┘

**Cashflow Details:**
• Total Milk Revenue: ₹{int(total_milk_revenue):,}
• Total Operating Cost: ₹{int(total_operating_cost):,}
• Net Cashflow: ₹{int(net_cashflow):,}
• Lactating Days: {lactating_days} | Dry Days: {dry_days}

**Strategy: {strategy_type}**
{strategy_desc}

**Key Insights:**
"""
        for insight in insights:
            ai_explanation += f"• {insight}\n"
        
        return {
            # Investment summary
            'investment_summary': {
                'purchase_date': request.purchase_date,
                'purchase_price': request.purchase_price,
                'current_estimated_price': current_estimated_price,
                'holding_days': holding_days,
                'holding_months': round(holding_months, 1)
            },
            
            # Capital ROI
            'capital_roi': {
                'capital_gain': capital_gain,
                'capital_roi_percent': round(capital_roi_percent, 1),
                'annualized_capital_roi': round(annualized_capital_roi, 1)
            },
            
            # Cashflow ROI
            'cashflow_roi': {
                'total_milk_revenue': round(total_milk_revenue),
                'total_operating_cost': round(total_operating_cost),
                'net_cashflow': round(net_cashflow),
                'cashflow_roi_percent': round(cashflow_roi_percent, 1),
                'lactating_days': lactating_days,
                'dry_days': dry_days,
                'monthly_breakdown': monthly_breakdown
            },
            
            # Risk-Adjusted ROI
            'risk_adjusted': {
                'combined_roi': round(combined_roi, 1),
                'risk_probability_score': round(risk_probability_score, 2),
                'risk_adjusted_roi': round(risk_adjusted_roi, 1),
                'risk_level': risk_level,
                'risk_factors': {
                    'conception_risk': round(conception_risk, 2),
                    'milk_volatility': round(milk_volatility, 2),
                    'seasonality_risk': round(seasonality_risk, 2),
                    'aging_factor': round(aging_factor, 2),
                    'health_buffer': round(health_buffer, 2)
                }
            },
            
            # Strategy
            'strategy': {
                'type': strategy_type,
                'description': strategy_desc
            },
            
            # Smart insights
            'insights': insights,
            'ai_explanation': ai_explanation,
            
            # Operating parameters used
            'operating_params': {
                'milk_price_per_liter': request.milk_price_per_liter,
                'feed_cost_per_day': request.feed_cost_per_day,
                'vet_maintenance_monthly': request.vet_maintenance_monthly,
                'peak_milk_capacity': request.peak_milk_capacity
            },
            
            # Current animal state
            'current_state': {
                'lactation_stage': current_state.get('lactation_stage', ''),
                'pregnancy_status': current_state.get('pregnancy_status', ''),
                'is_dry_period': current_state.get('is_dry_period', False),
                'byaat': current_state.get('byaat', request.byaat)
            }
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Actual investment ROI error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ============== App Configuration ==============

# Include the router
app.include_router(api_router)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Startup event
@app.on_event("startup")
async def startup_event():
    """Log startup with model info."""
    logging.info("PashuBazaar Trends API started - Biology First Model loaded")

# Shutdown event
@app.on_event("shutdown")
async def shutdown_db_client():
    """Close database connection on shutdown."""
    client.close()
