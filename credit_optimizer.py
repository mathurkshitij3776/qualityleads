# credit_optimizer.py
"""
Simple optimizer that selects which leads to enrich given limited credits.
The basic heuristic: prioritize highest expected_value per credit, selecting until credits exhausted.
This is intentionally simple and explainable for the prototype.
"""

import pandas as pd

DEFAULT_ENRICH_COST = 1  # 1 credit per lead (per SaaSquatch claims)

def select_best_for_credits(df: pd.DataFrame, credits: int = 10, cost_per_lead: int = DEFAULT_ENRICH_COST):
    if credits <= 0 or df is None or df.empty:
        return pd.DataFrame()
    # Ensure expected_value exists
    df = df.copy()
    if 'expected_value' not in df.columns:
        # fallback: use AMS * revenue proxy
        df['expected_value'] = df['AMS'] / 100.0 * df.get('estimated_revenue', 0).fillna(0)
    # value per cost
    df['value_per_credit'] = df['expected_value'] / cost_per_lead
    df = df.sort_values('value_per_credit', ascending=False)
    max_pick = min(len(df), credits // cost_per_lead)
    selected = df.head(max_pick).copy()
    selected['selected_for_enrich'] = True
    return selected
