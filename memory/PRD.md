# PashuBazaar Trends - Product Requirements Document

## Original Problem Statement
Build a "PashuBazaar Trends" application — a production-grade lifecycle price prediction engine for a cattle marketplace. The app predicts 15-month price trajectories based on biological lifecycle (lactation, pregnancy, parity) and market seasonality.

## Core Requirements
1. **15-Month Price Trend**: Configurable start date, month-year labels
2. **Input Form**: Multi-step (Pashu Type, Breed, Byaat, Calf Status, Lactation Stage, Milk Capacity, Pregnancy Status)
3. **Lifecycle Trend Graph**: Price vs age across productive life
4. **Full Biological Lifecycle Graph**: Birth to old age (0-120 months)
5. **ROI Intelligence Layer**: Capital ROI, Cashflow ROI, Risk-Adjusted ROI
6. **Actual Investment Mode**: User inputs purchase date + price for live tracking
7. **Monthly Trend Visualization**: Granular month-by-month breakdown with ROI metrics relative to purchase date
8. **Pricing Logic**: Deterministic, rule-based, biology-first engine
9. **AI Expert Ki Salah**: Hinglish explanations with actionable insights
10. **UI/UX**: Clean, modern, Hinglish for user-facing text

## Architecture
- **Frontend**: React + Recharts + Shadcn/UI
- **Backend**: FastAPI (Python)
- **Database**: None (stateless)
- **Core Logic**: Rule-based pricing engine

### Backend Modules (Refactored Feb 2026)
```
/app/backend/
├── biology_first_model.py  → Thin facade re-exporting all modules
├── constants.py            → Enums, mappings, shared constants
├── pricing_model.py        → BiologyFirstPricingModel (core price formula)
├── cattle_state.py         → CattleState dataclass + create_initial_state
├── trajectory_engine.py    → TrajectorySimulator (month-by-month simulation)
├── roi_engine.py           → ROICalculator (3-layer ROI intelligence)
├── lifecycle_engine.py     → FullLifecycleEngine (birth-to-old-age)
├── explainer.py            → BiologyFirstExplainer (Hinglish explanations)
└── server.py               → FastAPI endpoints
```

### Frontend Components
```
/app/frontend/src/components/
├── CattleForm.js
├── PriceTrendDashboard.jsx
├── FullLifecycleGraph.js
├── ROIIntelligenceLayer.jsx
├── ActualInvestmentROI.jsx
├── MonthlyTrendVisualization.jsx
└── ui/ (Shadcn components)
```

## What's Been Implemented
- [x] Multi-step cattle input form
- [x] 15-month price trajectory with dynamic start date (purchase date)
- [x] Full lifecycle graph (birth to old age)
- [x] 3-Layer ROI Intelligence (Capital, Cashflow, Risk-Adjusted)
- [x] Actual Investment Mode (user purchase date + price)
- [x] Monthly breakdown table with: Trade Gain, Milk Revenue, Maintenance Cost, Cumulative Milk Profit, Cumulative Profit, Risk-Adj ROI %
- [x] Purchase month partial-day calculations (remaining days in month)
- [x] Purchase price reference line on chart (purple dashed)
- [x] Purchase month shows user's actual purchase price in table + chart
- [x] Editable operating assumptions (milk price, feed cost, vet cost, peak milk)
- [x] Hinglish AI explanations
- [x] Backend module refactoring into 7 focused files

## Backlog
### P1
- [ ] Support for other cattle breeds (HF Cow, Jersey Cow, Sahiwal)

### P2
- [ ] Export report as PDF
- [ ] User accounts to save searches
- [ ] WhatsApp sharing for farmers
- [ ] Regional price variations

## Key API Endpoints
- `POST /api/predict-trend` — 15-month trajectory (supports purchase_date param)
- `POST /api/actual-investment-roi` — Live investment ROI
- `POST /api/full-lifecycle` — Full lifecycle data
- `POST /api/cattle-options` — Form dropdown options
