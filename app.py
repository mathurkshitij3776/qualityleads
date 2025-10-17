# app.py
"""
Acquisition Momentum Score — Streamlit Prototype
Run: streamlit run app.py
"""

import streamlit as st
import pandas as pd
from scoring import compute_ams_df, compute_subscores
from utils import CSVHandler
from credit_optimizer import select_best_for_credits
from visualizer import plot_top_ams_bar

st.set_page_config(page_title="Acquisition Momentum Score (AMS) Prototype", layout="wide")

st.title("Acquisition Momentum Score (AMS) — Prototype")
st.markdown(
    """
    This prototype converts scraped lead lists into *actionable acquisition / outreach triage* using momentum signals.
    Upload your CSV or use the sample dataset. The AMS is explainable — click a row to see the sub-score breakdown.
    """
)

# Sidebar controls
st.sidebar.header("Controls")
upload = st.sidebar.file_uploader("Upload leads CSV", type=["csv"])
use_sample = st.sidebar.checkbox("Use sample data", value=True if not upload else False)
mode = st.sidebar.selectbox("Mode", ["Acquisition (M&A)", "Sales / Outreach"],
                            help="Choose a weighting mode. Acquisition mode prioritizes momentum and stability.")
min_score = st.sidebar.slider("Minimum AMS to show", 0, 100, 25)
top_n = st.sidebar.number_input("Top N to display", min_value=5, max_value=50, value=10)
enrich_credits = st.sidebar.number_input("Available enrichment credits", min_value=0, max_value=100, value=10)

# Load data
if upload:
    df, msg = CSVHandler.load_and_validate(upload)
    if df is None:
        st.error(msg)
        st.stop()
else:
    # load sample file
    df, msg = CSVHandler.load_sample('data/sample_leads.csv')
    if df is None:
        st.error("Could not load sample dataset.")
        st.stop()

# Compute AMS
mode_key = "acquisition" if mode.startswith("Acquisition") else "sales"
scored = compute_ams_df(df.copy(), mode=mode_key)

# Filter & display
filtered = scored[scored['AMS'] >= min_score].sort_values('AMS', ascending=False)
st.markdown(f"**Showing** {len(filtered)} leads (AMS >= {min_score}) — mode: **{mode}**")

# Layout: left table, right details + visual
left_col, right_col = st.columns([3, 2])

with left_col:
    st.subheader("Ranked Leads")
    display_cols = ['AMS', 'company_name', 'domain', 'employees', 'employees_6mo_ago',
                    'job_postings_90d', 'news_mentions_90d', 'news_sentiment_90d',
                    'linkedin_followers', 'estimated_revenue']
    st.dataframe(filtered[display_cols].reset_index(drop=True).style.format({
        'AMS': '{:.1f}',
        'estimated_revenue': '${:,.0f}'
    }), height=500)

    # Select rows for enrichment / export
    st.markdown("### Bulk actions")
    selected_names = st.multiselect("Select companies to export or choose via optimizer:", filtered['company_name'].tolist())
    if st.button("Export selected to CSV"):
        out = filtered[filtered['company_name'].isin(selected_names)]
        csv = out.to_csv(index=False).encode('utf-8')
        st.download_button("Download CSV", csv, file_name="selected_leads.csv", mime="text/csv")

    st.markdown("**Credit Optimizer** (suggests which leads to spend enrichment credits on)")
    if st.button("Suggest best leads for my credits"):
        chosen = select_best_for_credits(filtered, credits=enrich_credits)
        st.write(f"Top {len(chosen)} leads selected for {enrich_credits} credits:")
        st.table(chosen[['company_name', 'AMS', 'estimated_revenue', 'expected_value']].head(20).reset_index(drop=True))

with right_col:
    st.subheader("Top AMS Chart")
    fig = plot_top_ams_bar(scored, top_n=top_n)
    if fig:
        st.pyplot(fig)

    st.markdown("### Selected company details")
    sel = st.selectbox("Pick a company to inspect", options=filtered['company_name'].tolist()[:50] if len(filtered) else [])
    if sel:
        row = filtered[filtered['company_name'] == sel].iloc[0]
        subs = compute_subscores(row)
        st.metric("AMS", f"{row['AMS']:.2f}")
        st.write("#### Subscore breakdown (explainable):")
        st.json(subs)

        st.markdown("#### Notes & next actions")
        st.write("- Use `Suggest best leads for my credits` to select which leads to enrich.\n"
                 "- In production: connect NewsAPI, job-board feeds, and licensed enrichment APIs (Clearbit, Hunter)")

st.markdown("---")
st.markdown("**Prototype notes:** This is a demo. Sample signals are mocked in `data/sample_leads.csv`. See README.md for production integration guidance.")
