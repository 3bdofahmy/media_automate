from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
import pandas as pd
import io
import json
from typing import Optional
from datetime import datetime
import os

# Always resolve static files relative to this script
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

# Load .env file manually if it exists
if os.path.exists(".env"):
    with open(".env", "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, val = line.split("=", 1)
                key = key.strip()
                val = val.strip().strip("'\"")
                os.environ[key] = val

try:
    from pyngrok import ngrok
    NGROK_AVAILABLE = True
except ImportError:
    NGROK_AVAILABLE = False

app = FastAPI(title="neop digital API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Column normalization maps ──────────────────────────────────────────────────
META_MAP = {
    "campaign name": "campaign_name",
    "campaign delivery": "status",
    "amount spent (sar)": "spend",
    "amount spent (usd)": "spend",
    "amount spent": "spend",
    "impressions": "impressions",
    "reach": "reach",
    "results": "results",
    "cost per results": "cost_per_result",
    "ad set budget": "budget",
    "ad set budget type": "budget_type",
    "ends": "end_date",
    "result indicator": "goal",
    "reporting starts": "date_start",
    "reporting ends": "date_end",
}

GOOGLE_MAP = {
    "campaign": "campaign_name",
    "campaign name": "campaign_name",
    "status": "status",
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

def detect_platform(df: pd.DataFrame) -> str:
    cols = [c.lower() for c in df.columns]
    col_str = " ".join(cols)
    if "amount spent" in col_str or "ad set budget" in col_str or "reporting starts" in col_str:
        return "meta"
    if "avg. cpc" in col_str or "impr." in col_str or "quality score" in col_str:
        return "google"
    if "video views" in col_str and "tiktok" in col_str:
        return "tiktok"
    return "meta"

def normalize_df(df: pd.DataFrame, platform: str) -> pd.DataFrame:
    col_map = PLATFORM_MAPS.get(platform, META_MAP)
    rename = {}
    for col in df.columns:
        key = col.lower().strip()
        if key in col_map:
            rename[col] = col_map[key]
    df = df.rename(columns=rename)
    df["platform"] = platform.capitalize()

    # Ensure numeric columns
    for col in ["spend", "impressions", "reach", "results", "cost_per_result", "clicks", "ctr", "cpc"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # Derived metrics
    if "impressions" in df.columns and "reach" in df.columns:
        df["frequency"] = (df["impressions"] / df["reach"].replace(0, float("nan"))).round(2)

    if "spend" in df.columns and "impressions" in df.columns:
        df["cpm"] = ((df["spend"] / df["impressions"].replace(0, float("nan"))) * 1000).round(2)

    if "spend" in df.columns and "results" in df.columns:
        mask = df["results"].notna() & (df["results"] > 0)
        df["cpp"] = float("nan")
        df.loc[mask, "cpp"] = (df.loc[mask, "spend"] / df.loc[mask, "results"]).round(2)

    return df

def compute_summary(df: pd.DataFrame) -> dict:
    summary = {}
    if "spend" in df.columns:
        summary["total_spend"] = round(df["spend"].sum(), 2)
    if "impressions" in df.columns:
        summary["total_impressions"] = int(df["impressions"].sum())
    if "reach" in df.columns:
        summary["total_reach"] = int(df["reach"].sum())
    if "results" in df.columns:
        summary["total_results"] = int(df["results"].dropna().sum())
    if "spend" in df.columns and "results" in df.columns:
        total_results = df["results"].dropna().sum()
        if total_results > 0:
            summary["avg_cpp"] = round(df["spend"].sum() / total_results, 2)
    if "impressions" in df.columns and "reach" in df.columns:
        total_reach = df["reach"].sum()
        if total_reach > 0:
            summary["avg_frequency"] = round(df["impressions"].sum() / total_reach, 2)
    if "spend" in df.columns and "impressions" in df.columns:
        total_imp = df["impressions"].sum()
        if total_imp > 0:
            summary["avg_cpm"] = round((df["spend"].sum() / total_imp) * 1000, 2)
    summary["total_campaigns"] = len(df)
    return summary

def compute_insights(df: pd.DataFrame) -> list:
    insights = []

    if "cpp" in df.columns and "campaign_name" in df.columns:
        best = df.dropna(subset=["cpp"]).nsmallest(1, "cpp")
        if not best.empty:
            row = best.iloc[0]
            insights.append({
                "type": "success",
                "icon": "🏆",
                "title": "Best Performer",
                "body": f"{row['campaign_name'][:40]} — {row['cpp']:.0f} SAR per result"
            })
        worst = df.dropna(subset=["cpp"]).nlargest(1, "cpp")
        if not worst.empty:
            row = worst.iloc[0]
            insights.append({
                "type": "danger",
                "icon": "⚠️",
                "title": "Highest Cost",
                "body": f"{row['campaign_name'][:40]} — {row['cpp']:.0f} SAR per result, consider pausing"
            })

    if "spend" in df.columns and "results" in df.columns:
        zero_conv = df[(df["results"].fillna(0) == 0) & (df["spend"] > 0)]
        if not zero_conv.empty:
            total_wasted = zero_conv["spend"].sum()
            insights.append({
                "type": "warning",
                "icon": "💸",
                "title": "Budget with Zero Results",
                "body": f"{len(zero_conv)} campaign(s) spent {total_wasted:.0f} SAR with no conversions — check pixel setup"
            })

    if "frequency" in df.columns:
        high_freq = df[df["frequency"] > 3.5]
        if not high_freq.empty:
            insights.append({
                "type": "warning",
                "icon": "🔁",
                "title": "Ad Fatigue Risk",
                "body": f"{len(high_freq)} campaign(s) have frequency above 3.5 — audience may be exhausted"
            })

    if "cpm" in df.columns:
        low_cpm = df[df["cpm"] < 5]
        if not low_cpm.empty:
            insights.append({
                "type": "success",
                "icon": "📺",
                "title": "Excellent Awareness Value",
                "body": f"{len(low_cpm)} campaign(s) achieving CPM under 5 SAR — great for brand reach"
            })

    return insights

# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/")
def root():
    return FileResponse(os.path.join(BASE_DIR, "index.html"))

@app.get("/logo-dark.svg")
def logo_dark():
    return FileResponse(os.path.join(BASE_DIR, "logo-dark.svg"))

@app.get("/logo-light.svg")
def logo_light():
    return FileResponse(os.path.join(BASE_DIR, "logo-light.svg"))

@app.post("/upload")
async def upload_csv(
    file: UploadFile = File(...),
    platform: Optional[str] = None
):
    filename_lower = file.filename.lower()
    if not (filename_lower.endswith(".csv") or filename_lower.endswith(".xlsx") or filename_lower.endswith(".xls")):
        raise HTTPException(status_code=400, detail="Only CSV and Excel (.xlsx/.xls) files are supported")

    content = await file.read()

    # Save original file to data/ directory
    safe_name = os.path.basename(file.filename)
    save_path = os.path.join(DATA_DIR, safe_name)
    with open(save_path, "wb") as fp:
        fp.write(content)

    try:
        if filename_lower.endswith(".csv"):
            df = pd.read_csv(io.BytesIO(content))
        else:
            # Excel: use the first sheet by default
            xl = pd.ExcelFile(io.BytesIO(content), engine="openpyxl")
            df = xl.parse(xl.sheet_names[0])
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not parse file: {str(e)}")

    detected_platform = platform or detect_platform(df)
    df = normalize_df(df, detected_platform)

    summary = compute_summary(df)
    insights = compute_insights(df)

    # Build campaigns list
    campaigns = []
    for _, row in df.iterrows():
        camp = {}
        for col in ["campaign_name", "status", "platform", "spend", "impressions",
                    "reach", "results", "cost_per_result", "cpp", "cpm",
                    "frequency", "budget", "budget_type", "end_date", "goal",
                    "clicks", "ctr", "cpc"]:
            if col in df.columns:
                val = row.get(col)
                camp[col] = None if pd.isna(val) else val
        campaigns.append(camp)

    # Chart data
    chart_data = {
        "spend_by_campaign": [],
        "impressions_by_campaign": [],
        "cpp_comparison": [],
        "cpm_comparison": [],
        "spend_distribution": [],
        "platform_breakdown": [],
    }

    if "campaign_name" in df.columns and "spend" in df.columns:
        chart_data["spend_by_campaign"] = [
            {"name": str(r["campaign_name"])[:20], "value": round(float(r["spend"]), 2)}
            for _, r in df.iterrows() if pd.notna(r.get("spend"))
        ]
        chart_data["spend_distribution"] = chart_data["spend_by_campaign"]

    if "campaign_name" in df.columns and "impressions" in df.columns:
        chart_data["impressions_by_campaign"] = [
            {"name": str(r["campaign_name"])[:20], "impressions": int(r["impressions"]), "reach": int(r.get("reach", 0) or 0)}
            for _, r in df.iterrows() if pd.notna(r.get("impressions"))
        ]

    if "campaign_name" in df.columns and "cpp" in df.columns:
        chart_data["cpp_comparison"] = [
            {"name": str(r["campaign_name"])[:20], "value": round(float(r["cpp"]), 2)}
            for _, r in df.iterrows() if pd.notna(r.get("cpp"))
        ]

    if "campaign_name" in df.columns and "cpm" in df.columns:
        chart_data["cpm_comparison"] = [
            {"name": str(r["campaign_name"])[:20], "value": round(float(r["cpm"]), 2)}
            for _, r in df.iterrows() if pd.notna(r.get("cpm"))
        ]

    if "platform" in df.columns and "spend" in df.columns:
        plat_group = df.groupby("platform")["spend"].sum().reset_index()
        chart_data["platform_breakdown"] = [
            {"name": str(r["platform"]), "value": round(float(r["spend"]), 2)}
            for _, r in plat_group.iterrows()
        ]

    return {
        "filename": file.filename,
        "platform": detected_platform,
        "rows": len(df),
        "columns": list(df.columns),
        "summary": summary,
        "insights": insights,
        "campaigns": campaigns,
        "chart_data": chart_data,
    }

@app.post("/upload/multi")
async def upload_multi(files: list[UploadFile] = File(...)):
    all_dfs = []
    results = []
    for f in files:
        content = await f.read()
        fname_lower = f.filename.lower()

        # Save original file to data/ directory
        safe_name = os.path.basename(f.filename)
        save_path = os.path.join(DATA_DIR, safe_name)
        with open(save_path, "wb") as fp:
            fp.write(content)

        try:
            if fname_lower.endswith(".csv"):
                df = pd.read_csv(io.BytesIO(content))
            elif fname_lower.endswith(".xlsx") or fname_lower.endswith(".xls"):
                xl = pd.ExcelFile(io.BytesIO(content), engine="openpyxl")
                df = xl.parse(xl.sheet_names[0])
            else:
                results.append({"filename": f.filename, "status": "error", "detail": "Unsupported file format"})
                continue
            plat = detect_platform(df)
            df = normalize_df(df, plat)
            all_dfs.append(df)
            results.append({"filename": f.filename, "platform": plat, "rows": len(df), "status": "ok"})
        except Exception as e:
            results.append({"filename": f.filename, "status": "error", "detail": str(e)})

    if not all_dfs:
        raise HTTPException(status_code=400, detail="No valid CSV files provided")

    combined = pd.concat(all_dfs, ignore_index=True)
    summary = compute_summary(combined)
    insights = compute_insights(combined)

    campaigns = []
    for _, row in combined.iterrows():
        camp = {}
        for col in ["campaign_name", "status", "platform", "spend", "impressions",
                    "reach", "results", "cpp", "cpm", "frequency", "budget"]:
            if col in combined.columns:
                val = row.get(col)
                camp[col] = None if pd.isna(val) else val
        campaigns.append(camp)

    return {
        "files": results,
        "total_rows": len(combined),
        "summary": summary,
        "insights": insights,
        "campaigns": campaigns,
    }

if __name__ == "__main__":
    import uvicorn
    import sys
    import socket

    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding="utf-8")
            sys.stderr.reconfigure(encoding="utf-8")
        except Exception:
            pass

    host = "0.0.0.0"
    port = 8000

    # Get local IP
    try:
        hostname = socket.gethostname()
        local_ip = socket.gethostbyname(hostname)
    except Exception:
        local_ip = "127.0.0.1"

    # ── NGROK Setup ────────────────────────────────────
    ngrok_token = os.getenv("NGROK_AUTH_TOKEN") or os.getenv("ngrok_auth_token")
    ngrok_domain = os.getenv("NGROK_DOMAIN") or os.getenv("ngrok_domain")
    use_ngrok = (os.getenv("USE_NGROK") or os.getenv("use_ngrok") or "false").lower() == "true"

    if ngrok_domain:
        ngrok_domain = ngrok_domain.replace("https://", "").replace("http://", "").strip()

    print("\n" + "=" * 70)
    print("🚀 NEOP DIGITAL API STARTING")
    print("=" * 70)

    print(f"📍 Localhost:      http://localhost:{port}")
    print(f"📍 Local IP:       http://{local_ip}:{port}")
    print(f"📚 Swagger Docs:   http://localhost:{port}/docs")
    print(f"📚 ReDoc:          http://localhost:{port}/redoc")

    if use_ngrok and NGROK_AVAILABLE:
        try:
            if ngrok_token:
                ngrok.set_auth_token(ngrok_token)

            print("\n🔗 Starting ngrok tunnel...")

            if ngrok_domain:
                tunnel = ngrok.connect(port, domain=ngrok_domain)
            else:
                tunnel = ngrok.connect(port)

            public_url = tunnel.public_url

            print("\n" + "=" * 70)
            print("🌐 NGROK TUNNEL ACTIVE")
            print("=" * 70)
            print(f"🔗 Public URL:     {public_url}")
            print(f"📚 Public Docs:    {public_url}/docs")
            print(f"📚 Public ReDoc:   {public_url}/redoc")
            print("=" * 70)

        except Exception as e:
            print(f"\n❌ NGROK ERROR: {e}")

    elif use_ngrok and not NGROK_AVAILABLE:
        print("\n⚠️ pyngrok is not installed")
        print("Run: pip install pyngrok")

    else:
        print("\n✓ Running locally only")

    print("\n" + "=" * 70)
    print("Server starting...")
    print("=" * 70 + "\n")

    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        reload=True
    )