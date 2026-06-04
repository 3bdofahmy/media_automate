"""Domain model: a parsed, normalized set of ad campaigns.

``CampaignReport`` owns all of the business logic — file parsing, platform
detection, column normalization, KPI derivation, summary aggregation and the
insights engine. It is pure pandas and has no knowledge of HTTP or JSON
serialization (that lives in the view layer).
"""
from __future__ import annotations

import io

import numpy as np
import pandas as pd

from app.models.platform_maps import META_MAP, PLATFORM_MAPS


class CampaignReport:
    # Columns coerced to numeric during normalization (when present).
    NUMERIC_COLS = [
        "spend", "impressions", "reach", "clicks", "results",
        "cost_per_result", "ctr", "cpc", "cpm",
    ]

    def __init__(self, df: pd.DataFrame, platform: str):
        # df is expected to be already normalized (see from_upload / combined).
        self.df = df
        self.platform = platform

    # ── Construction ────────────────────────────────────────────────────────
    @classmethod
    def from_upload(cls, content: bytes, filename: str,
                    platform: str | None = None) -> "CampaignReport":
        """Build a report from raw uploaded bytes."""
        df = cls.parse_file(content, filename)
        detected = platform or cls.detect_platform(df)
        normalized = cls.normalize(df, detected)
        return cls(normalized, detected)

    @classmethod
    def combined(cls, reports: list["CampaignReport"]) -> "CampaignReport":
        """Concatenate several already-normalized reports (multi-upload)."""
        combined_df = pd.concat([r.df for r in reports], ignore_index=True)
        return cls(combined_df, "multi")

    @staticmethod
    def parse_file(content: bytes, filename: str) -> pd.DataFrame:
        """Read CSV or Excel bytes into a DataFrame, dropping fully-empty rows.

        Raises ValueError for unsupported extensions so the controller can map
        it to a clean 400 response.
        """
        name = (filename or "").lower()
        if name.endswith(".csv"):
            df = pd.read_csv(io.BytesIO(content))
        elif name.endswith(".xlsx") or name.endswith(".xls"):
            xl = pd.ExcelFile(io.BytesIO(content), engine="openpyxl")
            df = xl.parse(xl.sheet_names[0])
        else:
            raise ValueError("Only CSV and Excel (.xlsx/.xls) files are supported")
        # Vendor exports often carry trailing all-blank rows; drop them so they
        # don't become phantom campaigns.
        return df.dropna(how="all")

    # ── Platform detection & normalization ──────────────────────────────────
    @staticmethod
    def detect_platform(df: pd.DataFrame) -> str:
        cols = [str(c).lower() for c in df.columns]
        col_str = " ".join(cols)
        if "amount spent" in col_str or "ad set budget" in col_str or "reporting starts" in col_str:
            return "meta"
        if "avg. cpc" in col_str or "impr." in col_str or "quality score" in col_str:
            return "google"
        if "video views" in col_str and "tiktok" in col_str:
            return "tiktok"
        return "meta"

    @classmethod
    def normalize(cls, df: pd.DataFrame, platform: str) -> pd.DataFrame:
        """Rename to the unified schema, coerce numerics, derive KPIs.

        Every derived metric is guarded by column presence and divide-by-zero,
        so missing columns never crash and never produce inf. Any non-finite
        values are replaced with NaN at the end for clean JSON downstream.
        """
        col_map = PLATFORM_MAPS.get(platform, META_MAP)
        rename = {}
        for col in df.columns:
            key = str(col).lower().strip()
            if key in col_map:
                rename[col] = col_map[key]
        df = df.rename(columns=rename)
        df["platform"] = platform.capitalize()

        for col in cls.NUMERIC_COLS:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")

        has = df.columns.__contains__

        # Frequency = impressions / reach
        if has("impressions") and has("reach"):
            df["frequency"] = (df["impressions"] / df["reach"].replace(0, np.nan)).round(2)

        # CPM = spend / impressions * 1000
        if has("spend") and has("impressions"):
            df["cpm"] = ((df["spend"] / df["impressions"].replace(0, np.nan)) * 1000).round(2)

        # CPP / CPA = spend / results (only where results > 0)
        if has("spend") and has("results"):
            mask = df["results"].notna() & (df["results"] > 0)
            df["cpp"] = np.nan
            df.loc[mask, "cpp"] = (df.loc[mask, "spend"] / df.loc[mask, "results"]).round(2)

        # CTR = clicks / impressions * 100 (recompute only if not supplied)
        if has("clicks") and has("impressions"):
            df["ctr"] = ((df["clicks"] / df["impressions"].replace(0, np.nan)) * 100).round(2)

        # CPC = spend / clicks
        if has("clicks") and has("spend"):
            df["cpc"] = (df["spend"] / df["clicks"].replace(0, np.nan)).round(2)

        # Conversion rate = results / clicks * 100
        if has("clicks") and has("results"):
            df["conversion_rate"] = ((df["results"] / df["clicks"].replace(0, np.nan)) * 100).round(2)

        # Guarantee no inf leaks into the JSON response.
        return df.replace([np.inf, -np.inf], np.nan)

    # ── Aggregates ──────────────────────────────────────────────────────────
    def summary(self) -> dict:
        """Totals + averages. Averages are computed from aggregate totals
        (weighted), with zero-guards, and omitted when their source is absent.
        """
        df = self.df
        s: dict = {"total_campaigns": int(len(df))}

        if "spend" in df.columns:
            s["total_spend"] = round(float(df["spend"].sum()), 2)
        if "impressions" in df.columns:
            s["total_impressions"] = int(df["impressions"].sum())
        if "reach" in df.columns:
            s["total_reach"] = int(df["reach"].sum())
        if "clicks" in df.columns:
            s["total_clicks"] = int(df["clicks"].dropna().sum())
        if "results" in df.columns:
            s["total_results"] = int(df["results"].dropna().sum())

        total_spend = df["spend"].sum() if "spend" in df.columns else 0
        total_imp = df["impressions"].sum() if "impressions" in df.columns else 0
        total_reach = df["reach"].sum() if "reach" in df.columns else 0
        total_clicks = df["clicks"].dropna().sum() if "clicks" in df.columns else 0
        total_results = df["results"].dropna().sum() if "results" in df.columns else 0

        if total_results > 0:
            s["avg_cpa"] = round(total_spend / total_results, 2)
            s["avg_cpp"] = s["avg_cpa"]  # alias kept for existing UI
        if total_imp > 0:
            s["avg_cpm"] = round((total_spend / total_imp) * 1000, 2)
        if total_reach > 0:
            s["avg_frequency"] = round(total_imp / total_reach, 2)
        if total_clicks > 0:
            s["avg_ctr"] = round((total_clicks / total_imp) * 100, 2) if total_imp > 0 else None
            s["avg_cpc"] = round(total_spend / total_clicks, 2)
            if total_results > 0:
                s["avg_conversion_rate"] = round((total_results / total_clicks) * 100, 2)

        return s

    def insights(self) -> list:
        """Rule-based recommendations, shaped {type, icon, title, body}."""
        df = self.df
        insights: list = []

        if "cpp" in df.columns and "campaign_name" in df.columns:
            ranked = df.dropna(subset=["cpp"])
            best = ranked.nsmallest(1, "cpp")
            if not best.empty:
                row = best.iloc[0]
                insights.append({
                    "type": "success", "icon": "🏆", "title": "Best Performer",
                    "body": f"{str(row['campaign_name'])[:40]} — {row['cpp']:.0f} SAR per result",
                })
            worst = ranked.nlargest(1, "cpp")
            if not worst.empty:
                row = worst.iloc[0]
                insights.append({
                    "type": "danger", "icon": "⚠️", "title": "Highest Cost",
                    "body": f"{str(row['campaign_name'])[:40]} — {row['cpp']:.0f} SAR per result, consider pausing",
                })

        if "spend" in df.columns and "results" in df.columns:
            zero_conv = df[(df["results"].fillna(0) == 0) & (df["spend"] > 0)]
            if not zero_conv.empty:
                total_wasted = zero_conv["spend"].sum()
                insights.append({
                    "type": "warning", "icon": "💸", "title": "Budget with Zero Results",
                    "body": f"{len(zero_conv)} campaign(s) spent {total_wasted:.0f} SAR with no "
                            "conversions — check pixel setup",
                })

        if "frequency" in df.columns:
            high_freq = df[df["frequency"] > 3.5]
            if not high_freq.empty:
                insights.append({
                    "type": "warning", "icon": "🔁", "title": "Ad Fatigue Risk",
                    "body": f"{len(high_freq)} campaign(s) have frequency above 3.5 — "
                            "audience may be exhausted",
                })

        if "cpm" in df.columns:
            low_cpm = df[df["cpm"] < 5]
            if not low_cpm.empty:
                insights.append({
                    "type": "success", "icon": "📺", "title": "Excellent Awareness Value",
                    "body": f"{len(low_cpm)} campaign(s) achieving CPM under 5 SAR — "
                            "great for brand reach",
                })

        return insights
