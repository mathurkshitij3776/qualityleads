# scoring.py
"""
Scoring logic for Acquisition Momentum Score (AMS)
Provides compute_ams_df(df, mode='acquisition'|'sales') and compute_subscores(row)
"""

import math
import pandas as pd
from datetime import datetime

# Configurable weights for two modes
WEIGHTS = {
    'acquisition': {
        'growth': 30,    # employee growth velocity
        'jobs': 20,      # job postings velocity
        'news': 20,      # news mentions momentum
        'sentiment': 5,  # news sentiment
        'linkedin': 10,  # digital traction
        'freshness_penalty': -10,  # penalty for stale data
        'revenue': 15    # revenue / size
    },
    'sales': {
        'growth': 20,
        'jobs': 15,
        'news': 10,
        'sentiment': 5,
        'linkedin': 20,
        'freshness_penalty': -10,
        'revenue': 20
    }
}

def norm_clip(x, denom, cap=1.0):
    if denom <= 0:
        return 0.0
    return min(max(x / denom, 0.0), cap)

def score_employee_growth(emp_now, emp_prev, max_weight):
    # relative growth capped at 100% (1.0)
    if emp_prev <= 0:
        g = emp_now / max(1.0, emp_now)
    else:
        g = max(0.0, (emp_now - emp_prev) / emp_prev)
    return min(g, 1.0) * max_weight

def score_jobs(job_postings_90d, max_weight):
    # Use log scaling to reduce effect of outliers
    val = math.log1p(job_postings_90d) / math.log1p(20)  # 20 postings -> ~1.0
    return min(val, 1.0) * max_weight

def score_news(news_mentions_90d, news_sentiment_90d, mentions_weight, sentiment_weight):
    mscore = min(news_mentions_90d / 20.0, 1.0) * mentions_weight
    sscore = ((news_sentiment_90d + 1.0) / 2.0) * sentiment_weight  # map -1..1 -> 0..1
    return mscore, sscore

def score_linkedin(followers, max_weight):
    val = min(followers / 10000.0, 1.0)
    return val * max_weight

def freshness_penalty(last_enriched_at, max_penalty):
    try:
        days = (datetime.utcnow() - pd.to_datetime(last_enriched_at)).days
    except Exception:
        return 0.0
    # penalty scales linearly up to 365 days -> full penalty
    p = -min(days / 365.0, 1.0) * abs(max_penalty)
    return p

def revenue_score(estimated_revenue, max_weight):
    # Normalize revenue: 0..1 for 0..1M
    val = min(estimated_revenue / 1_000_000.0, 1.0)
    return val * max_weight

def compute_subscores(row, mode='acquisition'):
    w = WEIGHTS.get(mode, WEIGHTS['acquisition'])
    subs = {}
    subs['growth'] = score_employee_growth(row.get('employees', 0), row.get('employees_6mo_ago', 0), w['growth'])
    subs['jobs'] = score_jobs(row.get('job_postings_90d', 0), w['jobs'])
    mscore, sscore = score_news(row.get('news_mentions_90d', 0), row.get('news_sentiment_90d', 0), w['news'], w['sentiment'])
    subs['news_mentions'] = mscore
    subs['news_sentiment'] = sscore
    subs['linkedin'] = score_linkedin(row.get('linkedin_followers', 0), w['linkedin'])
    subs['freshness'] = freshness_penalty(row.get('last_enriched_at', None), w['freshness_penalty'])
    subs['revenue'] = revenue_score(row.get('estimated_revenue', 0), w['revenue'])
    # sum
    total = sum(subs.values())
    # clamp to 0..100
    total = max(0.0, min(100.0, total))
    subs['total'] = round(total, 2)
    return subs

def compute_ams_row(row, mode='acquisition'):
    subs = compute_subscores(row, mode=mode)
    return subs['total']

def compute_ams_df(df: pd.DataFrame, mode='acquisition'):
    df = df.copy()
    df['AMS'] = df.apply(lambda r: compute_ams_row(r, mode=mode), axis=1)
    # For convenience, the expected_value is a simple proxy: AMS% * estimated_revenue
    df['expected_value'] = df['AMS'] / 100.0 * df.get('estimated_revenue', 0).fillna(0)
    df = df.sort_values('AMS', ascending=False)
    return df
