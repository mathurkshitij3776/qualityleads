# utils.py
"""
CSV handling utilities and small helpers
"""

import pandas as pd
from typing import Tuple, Optional

class CSVHandler:
    NAME_COLUMNS = [
        'company_name', 'company', 'name', 'business_name', 'organization'
    ]
    DOMAIN_COLUMNS = [
        'domain', 'website', 'url', 'site'
    ]

    @staticmethod
    def clean_cols(df: pd.DataFrame) -> pd.DataFrame:
        df.columns = df.columns.str.strip().str.lower().str.replace(' ', '_')
        return df

    @staticmethod
    def detect_and_standardize(df: pd.DataFrame) -> Tuple[Optional[pd.DataFrame], str]:
        df = CSVHandler.clean_cols(df)
        name_col = None
        domain_col = None
        for c in df.columns:
            if c in CSVHandler.NAME_COLUMNS and not name_col:
                name_col = c
            if c in CSVHandler.DOMAIN_COLUMNS and not domain_col:
                domain_col = c
        # If 2 columns exactly, assume first is name, second domain
        if (not name_col or not domain_col) and len(df.columns) == 2:
            name_col = df.columns[0]
            domain_col = df.columns[1]
        if not name_col or not domain_col:
            return None, f"Unable to detect company name and domain columns. Found: {list(df.columns)}"
        df = df.rename(columns={name_col: 'company_name', domain_col: 'domain'})
        df['company_name'] = df['company_name'].astype(str).str.strip()
        df['domain'] = df['domain'].astype(str).str.strip()
        # Fill missing optional fields (to make scoring safe)
        optional_cols = ['employees', 'employees_6mo_ago', 'job_postings_90d',
                         'news_mentions_90d', 'news_sentiment_90d', 'linkedin_followers',
                         'estimated_revenue', 'last_enriched_at']
        for c in optional_cols:
            if c not in df.columns:
                df[c] = 0 if c != 'last_enriched_at' else pd.NaT
        return df, "OK"

    @staticmethod
    def load_and_validate(uploaded_file) -> Tuple[Optional[pd.DataFrame], str]:
        try:
            df = pd.read_csv(uploaded_file, skipinitialspace=True, encoding='utf-8')
            if df.empty:
                return None, "CSV is empty"
            df2, msg = CSVHandler.detect_and_standardize(df)
            if df2 is None:
                return None, msg
            return df2, "Loaded and standardized"
        except Exception as e:
            return None, f"Error loading CSV: {str(e)}"

    @staticmethod
    def load_sample(path='data/sample_leads.csv') -> Tuple[Optional[pd.DataFrame], str]:
        try:
            df = pd.read_csv(path, parse_dates=['last_enriched_at'])
            df2, msg = CSVHandler.detect_and_standardize(df)
            if df2 is None:
                return None, msg
            return df2, "Sample loaded"
        except Exception as e:
            return None, f"Error loading sample dataset: {str(e)}"
