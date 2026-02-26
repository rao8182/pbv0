"""
PashuBazaar Hinglish Explanation Engine
Generates biology-focused explanations for cattle price trends.
"""
from typing import List, Dict


class BiologyFirstExplainer:
    """Generates explanations that highlight BIOLOGY factors."""

    def generate_explanation(self, trajectory: List[Dict], initial_input: Dict) -> str:
        prices = [t['price'] for t in trajectory]
        min_idx = prices.index(min(prices))
        max_idx = prices.index(max(prices))
        best_buy = trajectory[min_idx]
        best_sell = trajectory[max_idx]

        parts = []
        parts.append(self._explain_current_state(trajectory[0], initial_input))
        parts.append(self._explain_peak_price_logic())
        parts.append(self._explain_lifecycle_impact(trajectory))
        parts.append(self._explain_recommendation(best_buy, best_sell, trajectory))
        return "\n\n".join(parts)

    def _explain_current_state(self, first: Dict, initial: Dict) -> str:
        stage = first['lactation_stage']
        days = first.get('days_since_calving', 0)
        lactation_factor = first.get('lactation_value_factor', 1.0)

        if 'Peak' in stage or days < 30:
            state_desc = "**PEAK VALUE** period mein hai (0-30 days fresh calved)"
            value_note = "Buyer ko poora lactation cycle milega - yahi sabse zyada value hai"
        elif days < 60:
            state_desc = "30-60 Days period mein hai"
            value_note = f"Lactation value: {int(lactation_factor*100)}% of peak (-5% from fresh)"
        elif days < 90:
            state_desc = "60-90 Days period mein hai"
            value_note = f"Lactation value: {int(lactation_factor*100)}% of peak (-10% from fresh)"
        else:
            months = days // 30
            state_desc = f"90+ Days ({months} months) lactation mein hai"
            value_note = f"Lactation value: {int(lactation_factor*100)}% - declining smoothly"

        pregnancy = ""
        if first['pregnancy_status'] == 'Pregnant':
            pregnancy = f" **Pregnant bhi hai** ({first['months_pregnant']} months), jo Rs 15,000 tak ka premium add karta hai."

        return f"**Current Status**: Aapki {initial.get('breed', 'buffalo')} {state_desc}. {value_note}.{pregnancy}"

    def _explain_peak_price_logic(self) -> str:
        return """**IMPORTANT INSIGHT**: Peak price occurs at 0-30 days fresh calved (BOTH 0-15 and 15-30 are PEAK).

Why? Because buyer gets:
- Full 10-12 months of milk production ahead
- New calf included (Rs 8-15K value)
- Maximum return on investment

Price drops smoothly: -5% at 30-60 days, -10% at 60-90 days, -15% at 90+ days.
Season also affects: Q2 (Apr-Jun) highest, Q3 (Jul-Sep) lowest."""

    def _explain_lifecycle_impact(self, trajectory: List[Dict]) -> str:
        events = []
        for i, t in enumerate(trajectory):
            if i == 0:
                continue
            prev = trajectory[i-1]
            if t.get('days_since_calving', 100) < 30 and prev.get('days_since_calving', 0) > 200:
                events.append(f"**Month {t['month_number']} ({t['calendar_month']})**: NEW CALVING! Price jumps to PEAK (fresh calved)")
            if t['pregnancy_status'] == 'Pregnant' and prev['pregnancy_status'] != 'Pregnant':
                events.append(f"**Month {t['month_number']} ({t['calendar_month']})**: Buffalo pregnant -> Rs 15,000 premium added")
            if t['is_dry_period'] and not prev['is_dry_period']:
                events.append(f"**Month {t['month_number']} ({t['calendar_month']})**: DRY PERIOD -> Lowest value (no milk)")

        if events:
            return "**Key Lifecycle Events**:\n" + "\n".join(events[:4])
        return ""

    def _explain_recommendation(self, best_buy: Dict, best_sell: Dict, trajectory: List[Dict]) -> str:
        prices = [t['price'] for t in trajectory]
        profit = max(prices) - min(prices)
        return_pct = round((profit / min(prices)) * 100, 1)

        sell_reason = ""
        if 'Peak' in best_sell['lactation_stage'] or best_sell.get('days_since_calving', 100) < 45:
            sell_reason = "**kyunki fresh calved hai (PEAK value)**"
        elif best_sell['pregnancy_status'] == 'Pregnant':
            sell_reason = "kyunki pregnant hai (premium)"

        buy_reason = ""
        if best_buy['is_dry_period']:
            buy_reason = "**kyunki dry period hai (LOWEST value)**"
        elif best_buy.get('days_since_calving', 0) > 200:
            buy_reason = "kyunki late lactation hai"

        return f"""**Recommendation**:
- **SELL at**: {best_sell['calendar_month']} @ Rs {best_sell['price']:,} {sell_reason}
- **BUY at**: {best_buy['calendar_month']} @ Rs {best_buy['price']:,} {buy_reason}
- **Potential Profit**: Rs {profit:,} ({return_pct}% return)

**Remember**: Fresh calved (15-30 days) = PEAK price in ANY byaat."""
