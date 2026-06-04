# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

AdsPulse / "neop digital" — an ads-analytics tool that ingests Meta / Google / TikTok
campaign exports (CSV or Excel), normalizes them to a unified schema, computes KPIs and
insights, and renders a dark-themed dashboard. FastAPI serves both the JSON API **and** the
static frontend (so the dashboard and API share one origin). No database; uploads are saved
to `data/` and processed in-memory with pandas.

## Architecture (MVC)

The backend is an MVC package under [app/](app/); [main.py](main.py) is just the entrypoint.

- **Models** — [app/models/report.py](app/models/report.py) `CampaignReport` holds all business
  logic (pure pandas, no HTTP): `parse_file` (CSV/Excel, drops empty rows), `detect_platform`,
  `normalize` (rename via maps + derive KPIs), `summary`, `insights`, and `combined` (multi-upload).
  Column→canonical maps live in [app/models/platform_maps.py](app/models/platform_maps.py).
- **Views** — [app/views/report_view.py](app/views/report_view.py) turns a `CampaignReport` into
  response dicts (`build_campaigns`, `build_chart_data`, `single_upload_response`,
  `multi_upload_response`). `json_safe()` recursively sanitizes the payload (NaN/inf→null,
  numpy scalars→python, timestamps→ISO) — **always route new responses through it**, because
  FastAPI's default encoder emits invalid `NaN`/`Infinity` JSON that breaks the frontend.
- **Controllers** — [app/controllers/upload_controller.py](app/controllers/upload_controller.py)
  (`POST /upload`, `POST /upload/multi`) and
  [app/controllers/static_controller.py](app/controllers/static_controller.py)
  (`GET /`, `/app.js`, `/styles.css`, `/logo-*.svg`).
- **Wiring** — [app/app.py](app/app.py) `create_app()` builds the FastAPI app (CORS + routers) and
  exposes module-level `app`. [app/config.py](app/config.py) defines `PROJECT_ROOT`/`DATA_DIR`
  and `load_env()` (reads `.env` by absolute path).

The response contract — `summary` / `insights` / `campaigns` / `chart_data` — is what the
frontend renders against. Changing field names in the model/view means updating `app.js` too.

### The data pipeline
`parse_file` → `detect_platform` → `normalize` (rename to canonical schema, coerce numerics,
derive `frequency`, `cpm`, `cpp`/CPA, and — only when a `clicks` column exists — `ctr`, `cpc`,
`conversion_rate`; every metric is divide-by-zero-guarded and inf is replaced with NaN) →
`summary` + `insights` → view builds `campaigns` + `chart_data` → `json_safe`.

**Real-data note:** Meta exports have no `clicks` column, so CTR/CPC/Conversion-Rate come back
`null` for them by design — the UI shows `—`. Adding a platform = add a `*_MAP`, register it in
`PLATFORM_MAPS`, and extend `detect_platform`.

## Frontend

Three files at repo root, served by FastAPI: [index.html](index.html) (markup only, links
`/styles.css` + `/app.js`, Chart.js via CDN), [app.js](app.js) (state, upload, render KPIs/
charts/insights/table, export, demo-data fallback), [styles.css](styles.css) (neop dark
editorial theme — Playfair/Familjen fonts, accent `#ED1F4A`, SAR currency). `app.js` talks to
the API at `window.location.origin`, so it only works when served by FastAPI, not as `file://`.
On a failed fetch it falls back to `getDemoData()` — a rendered dashboard does not prove the
backend responded.

## Running & dependencies

Use the project venv at `.venv` (Python 3.12). The old `automate/` venv is **broken** (its
`pyvenv.cfg` points to a path from another machine) — ignore it; use `.venv`.

```powershell
.\.venv\Scripts\python -m uvicorn main:app --reload --port 8000   # local only
.\.venv\Scripts\python main.py                                     # + ngrok tunnel (reads .env)
```
`python main.py` runs the `__main__` block (ngrok + uvicorn reload); `uvicorn main:app` skips
it (no ngrok). Open http://localhost:8000. `requirements.txt` is complete (incl. `openpyxl` for
Excel, `pyngrok` for the tunnel).

There is no automated test suite. To verify quickly, use a `fastapi.testclient.TestClient`
against `app.app:app` and POST the sample files in `data/`.

## Notes
- `.env` is committed (with a live ngrok token) and there is no `.gitignore` — recommend rotating
  the token and adding `.gitignore` separately.
- [README.md](README.md) still describes an older `backend/`+`frontend/` folder layout that no
  longer matches the actual flat + `app/` structure.
