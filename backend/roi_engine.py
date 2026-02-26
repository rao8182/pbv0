"""
PashuBazaar ROI Engine
3-Layer ROI Intelligence: Capital ROI, Cashflow ROI, Risk-Adjusted ROI.
"""
from typing import List, Dict, Optional
from pricing_model import BiologyFirstPricingModel


class ROICalculator:
    """Calculates 3-Layer ROI Intelligence for cattle investments."""

    def __init__(self, pricing_model: BiologyFirstPricingModel = None):
        self.pricing_model = pricing_model or BiologyFirstPricingModel()

    def calculate_roi_intelligence(
        self,
        trajectory: List[Dict],
        initial_state=None,
        operating_params: Dict = None
    ) -> Dict:
        """
        Calculate 3-Layer ROI Intelligence:
        1. Capital ROI - Price appreciation only
        2. Cashflow ROI - Milk income minus operating costs
        3. Risk-Adjusted ROI - Realistic outcome modeling
        """
        if not trajectory or len(trajectory) < 2:
            return {}

        params = operating_params or {}
        milk_price_per_liter = params.get('milk_price_per_liter', 55)
        feed_cost_per_day = params.get('feed_cost_per_day', 250)
        vet_maintenance_monthly = params.get('vet_maintenance_monthly', 1500)

        milk_capacity_map = {
            '6-8L': 7, '8-10L': 9, '10-12L': 11, '12-14L': 13, '14+L': 15
        }
        milk_capacity_name = trajectory[0].get('milk_capacity', '10-12L')
        peak_daily_milk = milk_capacity_map.get(milk_capacity_name, 11)

        # Find all peaks in trajectory
        peaks = []
        for i, month in enumerate(trajectory):
            if month.get('lactation_stage', '').startswith('0-15') or \
               month.get('lactation_stage', '').startswith('15-30') or \
               'Peak' in month.get('lactation_stage', ''):
                peaks.append({
                    'index': i,
                    'month': month['calendar_month'],
                    'month_year': month.get('month_year', month['calendar_month']),
                    'price': month['price'],
                    'month_number': month['month_number']
                })

        roi_data = []
        high_roi_windows = []
        low_roi_zones = []

        for i, month in enumerate(trajectory):
            current_price = month['price']
            days_since_calving = month.get('days_since_calving', 0)
            is_dry = month.get('is_dry_period', False)
            is_pregnant = month.get('pregnancy_status') == 'Pregnant'
            months_pregnant = month.get('months_pregnant', 0)
            byaat_str = month.get('byaat', '1st')
            byaat_num = int(byaat_str[0]) if byaat_str[0].isdigit() else 1

            # ========== 1. CAPITAL ROI ==========
            future_peak = None
            for peak in peaks:
                if peak['index'] > i and peak['index'] <= i + 15:
                    if future_peak is None or peak['price'] > future_peak['price']:
                        future_peak = peak

            if future_peak:
                expected_sell_price = future_peak['price']
                months_to_peak = future_peak['index'] - i
            else:
                remaining = trajectory[i+1:] if i < len(trajectory) - 1 else []
                if remaining:
                    max_future = max(remaining, key=lambda x: x['price'])
                    expected_sell_price = max_future['price']
                    months_to_peak = trajectory.index(max_future) - i
                    future_peak = {
                        'price': max_future['price'],
                        'month_year': max_future.get('month_year', max_future['calendar_month']),
                        'month_number': max_future['month_number']
                    }
                else:
                    if is_dry or is_pregnant:
                        months_to_peak = 3
                        peak_multiplier = 1.25 if byaat_num <= 3 else 1.15
                        expected_sell_price = current_price * peak_multiplier
                    elif days_since_calving < 60:
                        months_to_peak = 1
                        expected_sell_price = current_price * 1.02
                    else:
                        months_until_dry = max(0, (270 - days_since_calving) // 30)
                        months_dry = 2
                        months_to_peak = months_until_dry + months_dry + 1
                        months_to_peak = max(months_to_peak, 3)
                        peak_multiplier = 1.20 if byaat_num <= 3 else 1.10
                        expected_sell_price = current_price * peak_multiplier

                    future_peak = {
                        'price': expected_sell_price,
                        'month_year': f"~{months_to_peak}mo ahead",
                        'month_number': month['month_number'] + months_to_peak
                    }

            capital_gain = expected_sell_price - current_price
            capital_roi_percent = (capital_gain / current_price) * 100 if current_price > 0 else 0
            annualized_capital_roi = (capital_roi_percent / max(months_to_peak, 1)) * 12 if months_to_peak > 0 else 0

            # ========== 2. CASHFLOW ROI ==========
            total_milk_revenue = 0
            total_operating_cost = 0
            lactating_days = 0
            dry_days = 0

            for proj_month in range(int(months_to_peak)):
                proj_days_since_calving = days_since_calving + (proj_month * 30)
                if proj_days_since_calving >= 300 and is_pregnant:
                    dry_days += 30
                else:
                    lactating_days += 30
                    if proj_days_since_calving < 30:
                        milk_factor = 1.0
                    elif proj_days_since_calving < 60:
                        milk_factor = 0.95
                    elif proj_days_since_calving < 90:
                        milk_factor = 0.90
                    elif proj_days_since_calving < 180:
                        milk_factor = 0.80
                    elif proj_days_since_calving < 270:
                        milk_factor = 0.65
                    else:
                        milk_factor = 0.50
                    monthly_milk = peak_daily_milk * milk_factor * 30
                    total_milk_revenue += monthly_milk * milk_price_per_liter
                total_operating_cost += feed_cost_per_day * 30 + vet_maintenance_monthly

            net_cashflow = total_milk_revenue - total_operating_cost
            cashflow_roi_percent = (net_cashflow / current_price) * 100 if current_price > 0 else 0

            if lactating_days > 0:
                avg_daily_milk = total_milk_revenue / milk_price_per_liter / lactating_days
                breakeven_milk_price = total_operating_cost / (avg_daily_milk * lactating_days) if avg_daily_milk > 0 else 0
            else:
                breakeven_milk_price = 0

            # ========== 3. RISK-ADJUSTED ROI ==========
            combined_roi = capital_roi_percent + cashflow_roi_percent
            risk_factors = {}

            conception_risk = 0.70 if byaat_num >= 5 else (0.85 if byaat_num >= 4 else 0.92)
            risk_factors['conception'] = conception_risk

            milk_volatility_factor = 0.92
            risk_factors['milk_volatility'] = milk_volatility_factor

            calendar_month = month.get('calendar_month', 'Jan')
            q3_months = ['Jul', 'Aug', 'Sep']
            q2_months = ['Apr', 'May', 'Jun']
            if calendar_month in q3_months:
                seasonality_risk = 0.92
            elif calendar_month in q2_months:
                seasonality_risk = 1.0
            else:
                seasonality_risk = 0.96
            risk_factors['seasonality'] = seasonality_risk

            aging_factor = 0.85 if byaat_num >= 5 else (0.92 if byaat_num >= 4 else 1.0)
            risk_factors['aging'] = aging_factor

            health_buffer = 0.95
            risk_factors['health'] = health_buffer

            risk_probability_score = (
                conception_risk * milk_volatility_factor *
                seasonality_risk * aging_factor * health_buffer
            )
            risk_probability_score = max(0.75, min(0.95, risk_probability_score))
            risk_adjusted_roi = combined_roi * risk_probability_score

            if risk_probability_score >= 0.90:
                risk_level = 'Low'
            elif risk_probability_score >= 0.82:
                risk_level = 'Medium'
            else:
                risk_level = 'High'

            # Strategy classification
            if capital_roi_percent > 30 and cashflow_roi_percent < 10:
                strategy_type = 'Short-Term Flip'
                strategy_desc = 'High Capital ROI, Low Cashflow'
            elif cashflow_roi_percent > 15 and capital_roi_percent < 20:
                strategy_type = 'Milk Yield Strategy'
                strategy_desc = 'High Cashflow ROI, Moderate Capital ROI'
            elif capital_roi_percent > 20 and cashflow_roi_percent > 10:
                strategy_type = 'Balanced Strategy'
                strategy_desc = 'Good balance of appreciation + milk income'
            elif risk_adjusted_roi < 10:
                strategy_type = 'High Risk / Low Reward'
                strategy_desc = 'Low returns with significant risk'
            else:
                strategy_type = 'Moderate Opportunity'
                strategy_desc = 'Average returns expected'

            # ROI zone
            if risk_adjusted_roi > 40:
                roi_zone = 'high'
                roi_color = '#10B981'
            elif risk_adjusted_roi > 20:
                roi_zone = 'moderate'
                roi_color = '#84CC16'
            elif risk_adjusted_roi > 5:
                roi_zone = 'low'
                roi_color = '#EAB308'
            else:
                roi_zone = 'very_low'
                roi_color = '#EF4444'

            stage = month.get('lactation_stage', '')
            bio_factors = []
            if is_dry:
                bio_factors.append('Dry period - value at floor')
            if is_pregnant and months_pregnant >= 7:
                bio_factors.append('Late pregnancy - calving soon')
            if '90+' in stage or 'Late' in stage:
                bio_factors.append('Late lactation - declining value')
            if 'Peak' in stage or '0-15' in stage or '15-30' in stage:
                bio_factors.append('Fresh calved - at peak value')

            roi_entry = {
                'month_number': month['month_number'],
                'calendar_month': month['calendar_month'],
                'month_year': month.get('month_year', month['calendar_month']),
                'current_price': current_price,
                'future_peak_price': expected_sell_price,
                'future_peak_month': future_peak.get('month_year', '') if future_peak else '',
                'months_to_peak': months_to_peak,
                'capital_roi': {
                    'expected_sell_price': expected_sell_price,
                    'holding_period_months': months_to_peak,
                    'capital_gain': capital_gain,
                    'capital_roi_percent': round(capital_roi_percent, 1),
                    'annualized_capital_roi': round(annualized_capital_roi, 1)
                },
                'cashflow_roi': {
                    'total_milk_revenue': round(total_milk_revenue),
                    'total_operating_cost': round(total_operating_cost),
                    'net_cashflow': round(net_cashflow),
                    'cashflow_roi_percent': round(cashflow_roi_percent, 1),
                    'lactating_days': lactating_days,
                    'dry_days': dry_days,
                    'breakeven_milk_price': round(breakeven_milk_price, 1)
                },
                'risk_adjusted': {
                    'combined_roi': round(combined_roi, 1),
                    'risk_probability_score': round(risk_probability_score, 2),
                    'risk_adjusted_roi': round(risk_adjusted_roi, 1),
                    'risk_factors': {
                        'conception_risk': round(conception_risk, 2),
                        'milk_volatility': round(milk_volatility_factor, 2),
                        'seasonality_risk': round(seasonality_risk, 2),
                        'aging_factor': round(aging_factor, 2),
                        'health_buffer': round(health_buffer, 2)
                    }
                },
                'strategy': {
                    'type': strategy_type,
                    'description': strategy_desc
                },
                'roi_percent': round(risk_adjusted_roi, 1),
                'roi_zone': roi_zone,
                'roi_color': roi_color,
                'risk_level': risk_level,
                'lactation_stage': stage,
                'is_dry_period': is_dry,
                'is_pregnant': is_pregnant,
                'biological_factors': bio_factors,
                'annualized_roi': round(annualized_capital_roi, 1)
            }

            roi_data.append(roi_entry)

            if roi_zone in ['high', 'moderate'] and risk_adjusted_roi > 30:
                if not high_roi_windows or high_roi_windows[-1]['end_index'] < i - 1:
                    high_roi_windows.append({
                        'start_index': i, 'end_index': i,
                        'start_month': month.get('month_year', month['calendar_month']),
                        'end_month': month.get('month_year', month['calendar_month']),
                        'avg_roi': risk_adjusted_roi,
                        'roi_range': [risk_adjusted_roi, risk_adjusted_roi],
                        'strategy_type': strategy_type
                    })
                else:
                    window = high_roi_windows[-1]
                    window['end_index'] = i
                    window['end_month'] = month.get('month_year', month['calendar_month'])
                    window['roi_range'][1] = risk_adjusted_roi
                    window['avg_roi'] = (window['avg_roi'] + risk_adjusted_roi) / 2

            if roi_zone == 'very_low' and 'Peak' in stage:
                low_roi_zones.append({
                    'month_number': month['month_number'],
                    'month_year': month.get('month_year', month['calendar_month']),
                    'reason': 'Peak priced - minimal upside'
                })

        best_entry = max(roi_data, key=lambda x: x['roi_percent']) if roi_data else None
        best_sell = max(trajectory, key=lambda x: x['price'])

        max_capital_roi = max(r['capital_roi']['capital_roi_percent'] for r in roi_data) if roi_data else 0
        max_cashflow_roi = max(r['cashflow_roi']['cashflow_roi_percent'] for r in roi_data) if roi_data else 0
        max_risk_adj_roi = max(r['risk_adjusted']['risk_adjusted_roi'] for r in roi_data) if roi_data else 0
        avg_risk_adj_roi = sum(r['risk_adjusted']['risk_adjusted_roi'] for r in roi_data) / len(roi_data) if roi_data else 0
        avg_risk_score = sum(r['risk_adjusted']['risk_probability_score'] for r in roi_data) / len(roi_data) if roi_data else 0.85

        if avg_risk_score >= 0.90:
            overall_risk = 'Low'
        elif avg_risk_score >= 0.82:
            overall_risk = 'Medium'
        else:
            overall_risk = 'High'

        return {
            'roi_data': roi_data,
            'high_roi_windows': high_roi_windows,
            'low_roi_zones': low_roi_zones,
            'summary': {
                'best_entry_month': best_entry.get('month_year', '') if best_entry else '',
                'best_entry_roi': best_entry.get('roi_percent', 0) if best_entry else 0,
                'best_sell_month': best_sell.get('month_year', best_sell.get('calendar_month', '')),
                'best_sell_price': best_sell.get('price', 0),
                'capital_roi': round(max_capital_roi, 1),
                'cashflow_roi': round(max_cashflow_roi, 1),
                'combined_roi': round(max_capital_roi + max_cashflow_roi, 1),
                'risk_adjusted_roi': round(max_risk_adj_roi, 1),
                'max_potential_return': round(max_risk_adj_roi, 1),
                'avg_roi_potential': round(avg_risk_adj_roi, 1),
                'high_roi_window': f"{high_roi_windows[0]['start_month']}--{high_roi_windows[0]['end_month']}" if high_roi_windows else 'N/A',
                'high_roi_range': f"{int(high_roi_windows[0]['roi_range'][0])}--{int(high_roi_windows[0]['roi_range'][1])}%" if high_roi_windows else 'N/A',
                'overall_risk': overall_risk,
                'avg_risk_score': round(avg_risk_score, 2)
            },
            'operating_params': {
                'milk_price_per_liter': milk_price_per_liter,
                'feed_cost_per_day': feed_cost_per_day,
                'vet_maintenance_monthly': vet_maintenance_monthly,
                'peak_daily_milk': peak_daily_milk
            }
        }

    def simulate_holding_strategy(
        self,
        trajectory: List[Dict],
        buy_month: int,
        sell_month: int,
        operating_params: Dict = None
    ) -> Dict:
        """Simulate a buy-hold-sell strategy with 3-Layer ROI analysis."""
        if buy_month < 1 or sell_month < 1 or buy_month >= sell_month:
            return {'error': 'Invalid month selection'}
        if buy_month > len(trajectory) or sell_month > len(trajectory):
            return {'error': 'Month out of range'}

        buy_data = trajectory[buy_month - 1]
        sell_data = trajectory[sell_month - 1]
        buy_price = buy_data['price']
        sell_price = sell_data['price']
        holding_months = sell_month - buy_month

        params = operating_params or {}
        milk_price_per_liter = params.get('milk_price_per_liter', 55)
        feed_cost_per_day = params.get('feed_cost_per_day', 250)
        vet_maintenance_monthly = params.get('vet_maintenance_monthly', 1500)

        milk_capacity_map = {'6-8L': 7, '8-10L': 9, '10-12L': 11, '12-14L': 13, '14+L': 15}
        milk_capacity_name = buy_data.get('milk_capacity', '10-12L')
        peak_daily_milk = milk_capacity_map.get(milk_capacity_name, 11)

        # Capital ROI
        capital_gain = sell_price - buy_price
        capital_roi_percent = (capital_gain / buy_price) * 100 if buy_price > 0 else 0
        annualized_capital_roi = (capital_roi_percent / holding_months) * 12 if holding_months > 0 else 0

        # Cashflow ROI
        total_milk_revenue = 0
        total_operating_cost = 0
        lactating_days = 0
        dry_days = 0
        start_days_since_calving = buy_data.get('days_since_calving', 0)
        is_pregnant = buy_data.get('pregnancy_status') == 'Pregnant'

        for month_offset in range(holding_months):
            proj_days_since_calving = start_days_since_calving + (month_offset * 30)
            if proj_days_since_calving >= 300 and is_pregnant:
                dry_days += 30
            else:
                lactating_days += 30
                if proj_days_since_calving < 30:
                    milk_factor = 1.0
                elif proj_days_since_calving < 60:
                    milk_factor = 0.95
                elif proj_days_since_calving < 90:
                    milk_factor = 0.90
                elif proj_days_since_calving < 180:
                    milk_factor = 0.80
                elif proj_days_since_calving < 270:
                    milk_factor = 0.65
                else:
                    milk_factor = 0.50
                monthly_milk = peak_daily_milk * milk_factor * 30
                total_milk_revenue += monthly_milk * milk_price_per_liter
            total_operating_cost += feed_cost_per_day * 30 + vet_maintenance_monthly

        net_cashflow = total_milk_revenue - total_operating_cost
        cashflow_roi_percent = (net_cashflow / buy_price) * 100 if buy_price > 0 else 0

        avg_daily_milk = total_milk_revenue / milk_price_per_liter / lactating_days if lactating_days > 0 else 0
        breakeven_milk_price = total_operating_cost / (avg_daily_milk * lactating_days) if avg_daily_milk > 0 and lactating_days > 0 else 0

        # Risk-Adjusted ROI
        combined_roi = capital_roi_percent + cashflow_roi_percent
        byaat_str = buy_data.get('byaat', '1st')
        byaat_num = int(byaat_str[0]) if byaat_str[0].isdigit() else 1

        conception_risk = 0.70 if byaat_num >= 5 else (0.85 if byaat_num >= 4 else 0.92)
        milk_volatility = 0.92
        aging_factor = 0.85 if byaat_num >= 5 else (0.92 if byaat_num >= 4 else 1.0)
        health_buffer = 0.95
        calendar_month = buy_data.get('calendar_month', 'Jan')
        seasonality_risk = 0.92 if calendar_month in ['Jul', 'Aug', 'Sep'] else (1.0 if calendar_month in ['Apr', 'May', 'Jun'] else 0.96)

        risk_probability_score = conception_risk * milk_volatility * seasonality_risk * aging_factor * health_buffer
        risk_probability_score = max(0.75, min(0.95, risk_probability_score))
        risk_adjusted_roi = combined_roi * risk_probability_score

        if risk_probability_score >= 0.90:
            risk_level = 'Low'
        elif risk_probability_score >= 0.82:
            risk_level = 'Medium'
        else:
            risk_level = 'High'

        # Strategy
        if risk_adjusted_roi > 40:
            strategy_rating = 'Excellent'
            recommendation = 'Strong buy opportunity with good risk-adjusted returns'
        elif risk_adjusted_roi > 25:
            strategy_rating = 'Good'
            recommendation = 'Solid investment window with manageable risk'
        elif risk_adjusted_roi > 10:
            strategy_rating = 'Fair'
            recommendation = 'Moderate returns - consider holding longer'
        elif risk_adjusted_roi > 0:
            strategy_rating = 'Poor'
            recommendation = 'Low risk-adjusted returns - explore alternatives'
        else:
            strategy_rating = 'Loss'
            recommendation = 'Negative ROI expected - avoid this window'

        if capital_roi_percent > 30 and cashflow_roi_percent < 10:
            strategy_type = 'Short-Term Flip'
        elif cashflow_roi_percent > 15 and capital_roi_percent < 20:
            strategy_type = 'Milk Yield Strategy'
        elif capital_roi_percent > 20 and cashflow_roi_percent > 10:
            strategy_type = 'Balanced Strategy'
        else:
            strategy_type = 'Moderate Opportunity'

        return {
            'buy_month': buy_data.get('month_year', buy_data['calendar_month']),
            'buy_price': buy_price,
            'buy_stage': buy_data.get('lactation_stage', ''),
            'sell_month': sell_data.get('month_year', sell_data['calendar_month']),
            'sell_price': sell_price,
            'sell_stage': sell_data.get('lactation_stage', ''),
            'holding_period_months': holding_months,
            'capital_roi': {
                'capital_gain': capital_gain,
                'capital_roi_percent': round(capital_roi_percent, 1),
                'annualized_capital_roi': round(annualized_capital_roi, 1)
            },
            'cashflow_roi': {
                'total_milk_revenue': round(total_milk_revenue),
                'total_operating_cost': round(total_operating_cost),
                'net_cashflow': round(net_cashflow),
                'cashflow_roi_percent': round(cashflow_roi_percent, 1),
                'lactating_days': lactating_days,
                'dry_days': dry_days,
                'breakeven_milk_price': round(breakeven_milk_price, 1)
            },
            'risk_adjusted': {
                'combined_roi': round(combined_roi, 1),
                'risk_probability_score': round(risk_probability_score, 2),
                'risk_adjusted_roi': round(risk_adjusted_roi, 1),
                'risk_level': risk_level
            },
            'strategy': {
                'type': strategy_type,
                'rating': strategy_rating,
                'recommendation': recommendation
            },
            'absolute_return': capital_gain,
            'roi_percent': round(risk_adjusted_roi, 1),
            'annualized_roi': round(annualized_capital_roi, 1),
            'strategy_rating': strategy_rating,
            'recommendation': recommendation
        }

    def generate_roi_ai_explanation(self, roi_intelligence: Dict, trajectory: List[Dict]) -> str:
        """Generate Hinglish AI explanation with 3-Layer ROI analysis."""
        summary = roi_intelligence.get('summary', {})
        high_windows = roi_intelligence.get('high_roi_windows', [])
        low_zones = roi_intelligence.get('low_roi_zones', [])
        operating_params = roi_intelligence.get('operating_params', {})
        roi_data = roi_intelligence.get('roi_data', [])

        best_entry = summary.get('best_entry_month', '')
        best_sell = summary.get('best_sell_month', '')
        capital_roi = summary.get('capital_roi', 0)
        cashflow_roi = summary.get('cashflow_roi', 0)
        combined_roi = summary.get('combined_roi', 0)
        risk_adjusted_roi = summary.get('risk_adjusted_roi', 0)
        overall_risk = summary.get('overall_risk', 'Medium')
        milk_price = operating_params.get('milk_price_per_liter', 55)
        feed_cost = operating_params.get('feed_cost_per_day', 250)

        entry_strategy = ""
        for r in roi_data:
            if r.get('month_year') == best_entry:
                entry_strategy = r.get('strategy', {}).get('type', '')
                break

        explanation = f"""**3-Layer ROI Intelligence Analysis**

**ROI Breakdown:**
| Capital ROI:        {capital_roi:.0f}%       |
| Cashflow ROI:       {cashflow_roi:.0f}%       |
| Combined ROI:       {combined_roi:.0f}%       |
| Risk-Adjusted ROI:  {risk_adjusted_roi:.0f}%       |
| Risk Level:         {overall_risk}        |

**1. Capital ROI (Price Appreciation)**
Yeh sirf resale value ka ROI hai - milk income nahi.
- Best entry: {best_entry} -> Sell at: {best_sell}
- Capital appreciation potential: {capital_roi:.0f}%
- Fresh calved hone pe price peak hoti hai, dry period mein lowest.

**2. Cashflow ROI (Milk Income - Operating Cost)**
Daily milk se kitna paisa banega:
- Milk price assumption: Rs {milk_price}/L
- Feed cost: Rs {feed_cost}/day
- Net cashflow ROI adds ~{cashflow_roi:.0f}% to total return
- Late lactation mein milk kam hoti hai -> cashflow drops

**3. Risk-Adjusted ROI (Realistic Returns)**
Real world mein yeh factors affect karte hain:
- Conception risk (older animals = higher risk)
- Milk yield volatility (+/-10-15%)
- Seasonal demand fluctuations
- Health uncertainties

After risk adjustment: **{risk_adjusted_roi:.0f}%** expected return
"""

        if high_windows:
            explanation += "\n**High ROI Entry Windows:**\n"
            for window in high_windows[:2]:
                explanation += f"- {window['start_month']} -- {window['end_month']}: {int(window['roi_range'][0])}--{int(window['roi_range'][1])}% ROI | Strategy: {window.get('strategy_type', 'N/A')}\n"

        if low_zones:
            explanation += "\n**Low ROI Warning Zones:**\n"
            for zone in low_zones[:2]:
                explanation += f"- {zone['month_year']}: {zone['reason']}\n"

        explanation += f"""
**Strategy Recommendation: {entry_strategy or 'Balanced Approach'}**

**Smart Investment Strategy:**

1. **Short-Term Flip (3-6 months):**
   - Buy in late lactation/dry period
   - Sell after fresh calving
   - Focus: Capital ROI (30-50%)

2. **Milk Yield Strategy (6-12 months):**
   - Buy fresh calved animal
   - Earn through milk + moderate appreciation
   - Focus: Cashflow ROI (15-25%)

3. **Balanced Strategy (12+ months):**
   - Buy pregnant animal
   - Hold through calving + peak lactation
   - Maximize both Capital + Cashflow

**Risk Warning:**
- 5th+ byaat animals have higher conception and health risks
- Q3 (Jul-Sep) has lower market demand
- Late pregnancy animals have higher delivery risks

**Pro Tip:**
Entry timing > Animal quality for ROI!
Late lactation mein buy karo, fresh calved mein sell karo = Maximum profit.
"""
        return explanation
