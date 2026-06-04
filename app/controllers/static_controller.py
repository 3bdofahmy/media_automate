"""Controller: static asset serving.

The FastAPI app doubles as the static server for the single-page frontend, so
the dashboard works at the same origin as the API (the frontend talks to
``window.location.origin``).
"""
import os

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.config import PROJECT_ROOT

router = APIRouter()


def _file(name: str, media_type: str) -> FileResponse:
    path = os.path.join(PROJECT_ROOT, name)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail=f"{name} not found")
    return FileResponse(path, media_type=media_type)


@router.get("/", include_in_schema=False)
def root():
    return _file("index.html", "text/html")


@router.get("/app.js", include_in_schema=False)
def app_js():
    return _file("app.js", "application/javascript")


@router.get("/styles.css", include_in_schema=False)
def styles_css():
    return _file("styles.css", "text/css")


@router.get("/logo-dark.svg", include_in_schema=False)
def logo_dark():
    return _file("logo-dark.svg", "image/svg+xml")


@router.get("/logo-light.svg", include_in_schema=False)
def logo_light():
    return _file("logo-light.svg", "image/svg+xml")
