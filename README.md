# AdsPulse MVP

Ads analytics platform for Meta, Google, TikTok CSV exports.
Styled after neop.sa — dark luxury editorial aesthetic.

## Project Structure

```
adspulse/
├── backend/
│   ├── main.py           ← FastAPI backend
│   └── requirements.txt
└── frontend/
    └── index.html        ← Full frontend (single file)
```

## Setup

### 1. Backend (FastAPI)

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

API runs at: http://localhost:8000
Docs at:     http://localhost:8000/docs

### 2. Frontend

Just open frontend/index.html in your browser.
Or serve it:

```bash
cd frontend
python3 -m http.server 3000
# Open http://localhost:3000
```

## API Endpoints

| Method | Endpoint       | Description                        |
|--------|----------------|------------------------------------|
| GET    | /              | Health check                       |
| POST   | /upload        | Upload single CSV file             |
| POST   | /upload/multi  | Upload multiple CSV files at once  |

## How It Works

1. Upload any Meta / Google / TikTok CSV export
2. Backend auto-detects the platform
3. Normalizes all column names to a standard format
4. Calculates derived metrics (CPM, CPP, Frequency)
5. Returns summary, insights, charts data, and full table
6. Frontend renders everything with live filters, sorting, export

## Supported CSV Formats

- Meta Ads Manager export (SAR or USD)
- Google Ads campaign report
- TikTok Ads export
- Multiple files at once (combined report)

## Adding More Platforms

In `main.py`, add a new map in `PLATFORM_MAPS`:

```python
SNAPCHAT_MAP = {
    "campaign name": "campaign_name",
    "amount spent": "spend",
    ...
}
PLATFORM_MAPS["snapchat"] = SNAPCHAT_MAP
```

Then update `detect_platform()` to recognize Snapchat column signatures.
