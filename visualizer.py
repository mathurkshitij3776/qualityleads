# visualizer.py
"""
Simple plotting helpers using matplotlib
"""

import matplotlib.pyplot as plt
import pandas as pd

def plot_top_ams_bar(df: pd.DataFrame, top_n: int = 10):
    if df is None or df.empty:
        return None
    df_sorted = df.sort_values('AMS', ascending=False).head(top_n)
    fig, ax = plt.subplots(figsize=(8, max(4, top_n * 0.4)))
    ax.barh(df_sorted['company_name'][::-1], df_sorted['AMS'][::-1])
    ax.set_xlabel("AMS (0-100)")
    ax.set_title(f"Top {top_n} Acquisition Momentum Score (AMS)")
    plt.tight_layout()
    return fig
