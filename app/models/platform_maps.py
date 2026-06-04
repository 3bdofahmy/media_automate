"""Column-normalization maps per ad platform.

Each map translates a vendor's lower-cased, stripped column header into the
project's unified schema. Add a new platform by defining a ``*_MAP`` here,
registering it in ``PLATFORM_MAPS``, and extending ``CampaignReport.detect_platform``.
"""

# ── Meta / Facebook / Instagram ─────────────────────────────────────────────
META_MAP = {
    "campaign name": "campaign_name",
    # Ad-set level exports use these instead of campaign-level headers:
    "ad set name": "campaign_name",
    "campaign delivery": "status",
    "ad set delivery": "status",
    "amount spent (sar)": "spend",
    "amount spent (usd)": "spend",
    "amount spent": "spend",
    "impressions": "impressions",
    "reach": "reach",
    "results": "results",
    "clicks": "clicks",
    "clicks (all)": "clicks",
    "link clicks": "clicks",
    "cost per results": "cost_per_result",
    "ad set budget": "budget",
    "ad set budget type": "budget_type",
    "ends": "end_date",
    "result indicator": "goal",
    "reporting starts": "date_start",
    "reporting ends": "date_end",
}

# ── Google Ads ──────────────────────────────────────────────────────────────
GOOGLE_MAP = {
    "campaign": "campaign_name",
    "campaign name": "campaign_name",
    "status": "status",
    "campaign status": "status",
    "cost": "spend",
    "impr.": "impressions",
    "impressions": "impressions",
    "clicks": "clicks",
    "ctr": "ctr",
    "avg. cpc": "cpc",
    "conversions": "results",
    "cost / conv.": "cost_per_result",
    "budget": "budget",
}

# ── TikTok Ads ──────────────────────────────────────────────────────────────
TIKTOK_MAP = {
    "campaign name": "campaign_name",
    "status": "status",
    "spend": "spend",
    "impressions": "impressions",
    "reach": "reach",
    "clicks": "clicks",
    "ctr": "ctr",
    "cpc": "cpc",
    "conversions": "results",
    "cost per conversion": "cost_per_result",
    "budget": "budget",
}

PLATFORM_MAPS = {
    "meta": META_MAP,
    "facebook": META_MAP,
    "instagram": META_MAP,
    "google": GOOGLE_MAP,
    "tiktok": TIKTOK_MAP,
}
