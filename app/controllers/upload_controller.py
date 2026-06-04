"""Controller: file-upload endpoints.

Thin HTTP layer — validates input, persists the raw upload, delegates parsing
and KPI work to the CampaignReport model, and formatting to the view.
"""
import os
from typing import Optional

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.config import DATA_DIR
from app.models.report import CampaignReport
from app.views import report_view

router = APIRouter()

ALLOWED_EXT = (".csv", ".xlsx", ".xls")


def _save_upload(content: bytes, filename: str) -> None:
    """Persist the original upload to the data directory (by basename)."""
    safe_name = os.path.basename(filename or "upload")
    with open(os.path.join(DATA_DIR, safe_name), "wb") as fp:
        fp.write(content)


@router.post("/upload")
async def upload_csv(file: UploadFile = File(...), platform: Optional[str] = None):
    if not (file.filename or "").lower().endswith(ALLOWED_EXT):
        raise HTTPException(status_code=400, detail="Only CSV and Excel (.xlsx/.xls) files are supported")

    content = await file.read()
    _save_upload(content, file.filename)

    try:
        report = CampaignReport.from_upload(content, file.filename, platform)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:  # malformed CSV/Excel, etc.
        raise HTTPException(status_code=400, detail=f"Could not parse file: {str(e)}")

    return report_view.single_upload_response(report, file.filename)


@router.post("/upload/multi")
async def upload_multi(files: list[UploadFile] = File(...)):
    reports: list[CampaignReport] = []
    results: list[dict] = []

    for f in files:
        content = await f.read()
        _save_upload(content, f.filename)
        try:
            report = CampaignReport.from_upload(content, f.filename)
            reports.append(report)
            results.append({
                "filename": f.filename, "platform": report.platform,
                "rows": int(len(report.df)), "status": "ok",
            })
        except ValueError:
            results.append({"filename": f.filename, "status": "error", "detail": "Unsupported file format"})
        except Exception as e:
            results.append({"filename": f.filename, "status": "error", "detail": str(e)})

    if not reports:
        raise HTTPException(status_code=400, detail="No valid CSV/Excel files provided")

    combined = CampaignReport.combined(reports)
    return report_view.multi_upload_response(combined, results)
