"""View layer: turn a CampaignReport into clean, JSON-safe response payloads.

FastAPI's default encoder will happily emit literal ``NaN``/``Infinity`` tokens,
which are invalid JSON and break the frontend's ``JSON.parse``. ``json_safe``
recursively sanitizes the payload (non-finite floats -> None, numpy scalars ->
Python scalars, timestamps -> ISO strings) so every response is valid JSON.
"""
from __future__ import annotations

import math
from datetime import date, datetime

import numpy as np
import pandas as pd

# Per-row columns returned for a single-file upload.
CAMPAIGN_COLS = [
    "campaign_name", "status", "platform", "spend", "impressions", "reach",
    "results", "cost_per_result", "cpp", "cpm", "frequency", "ctr", "cpc",
    "conversion_rate", "clicks", "budget", "budget_type", "end_date", "goal",
]

# Slimmer set for the combined multi-upload table.
MULTI_CAMPAIGN_COLS = [
    "campaign_name", "status", "platform", "spend", "impressions", "reach",
    "results", "clicks", "cpp", "cpm", "frequency", "ctr", "cpc", "budget",
]


def json_safe(obj):
    """Recursively convert a structure into something json-serializable & valid."""
    if obj is None:
        return None
    if isinstance(obj, dict):
        return {str(k): json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [json_safe(v) for v in obj]
    if isinstance(obj, np.ndarray):
        return [json_safe(v) for v in obj.tolist()]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        obj = float(obj)
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, float):
        return obj if math.isfinite(obj) else None
    if isinstance(obj, (pd.Timestamp, datetime, date)):
        return obj.isoformat()
    if pd.isna(obj) if not isinstance(obj, (list, dict, tuple)) else False:
        return None
    return obj


def build_campaigns(df: pd.DataFrame, cols=CAMPAIGN_COLS) -> list:
    campaigns = []
    for _, row in df.iterrows():
        camp = {}
        for col in cols:
            if col in df.columns:
                val = row.get(col)
                camp[col] = None if pd.isna(val) else val
        campaigns.append(camp)
    return campaigns


def _named_values(df: pd.DataFrame, value_col: str, rounder=2) -> list:
    if "campaign_name" not in df.columns or value_col not in df.columns:
        return []
    out = []
    for _, r in df.iterrows():
        v = r.get(value_col)
        if pd.notna(v):
            out.append({"name": str(r["campaign_name"])[:20], "value": round(float(v), rounder)})
    return out


def build_chart_data(df: pd.DataFrame) -> dict:
    chart = {
        "spend_by_campaign": _named_values(df, "spend"),
        "results_by_campaign": _named_values(df, "results", 0),
        "cpa_comparison": _named_values(df, "cpp"),
        "cpp_comparison": _named_values(df, "cpp"),  # alias kept for existing UI
        "cpm_comparison": _named_values(df, "cpm"),
        "impressions_by_campaign": [],
        "platform_breakdown": [],
        "spend_distribution": [],
    }
    chart["spend_distribution"] = chart["spend_by_campaign"]

    if "campaign_name" in df.columns and "impressions" in df.columns:
        chart["impressions_by_campaign"] = [
            {
                "name": str(r["campaign_name"])[:20],
                "impressions": int(r["impressions"]),
                "reach": int(r.get("reach", 0) or 0),
            }
            for _, r in df.iterrows() if pd.notna(r.get("impressions"))
        ]

    if "platform" in df.columns and "spend" in df.columns:
        grp = df.groupby("platform")["spend"].sum().reset_index()
        chart["platform_breakdown"] = [
            {"name": str(r["platform"]), "value": round(float(r["spend"]), 2)}
            for _, r in grp.iterrows()
        ]

    return chart


def single_upload_response(report, filename: str) -> dict:
    df = report.df
    payload = {
        "filename": filename,
        "platform": report.platform,
        "rows": int(len(df)),
        "columns": list(df.columns),
        "summary": report.summary(),
        "insights": report.insights(),
        "campaigns": build_campaigns(df),
        "chart_data": build_chart_data(df),
    }
    return json_safe(payload)


def multi_upload_response(report, file_results: list) -> dict:
    df = report.df
    payload = {
        "files": file_results,
        "platform": report.platform,
        "total_rows": int(len(df)),
        "summary": report.summary(),
        "insights": report.insights(),
        "campaigns": build_campaigns(df, MULTI_CAMPAIGN_COLS),
        "chart_data": build_chart_data(df),
    }
    return json_safe(payload)
