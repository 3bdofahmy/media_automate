"""Application configuration: paths and environment loading.

PROJECT_ROOT points at the repository root (the parent of this ``app`` package),
so static files (index.html, app.js, styles.css, logos) and the ``data`` upload
directory resolve correctly no matter which working directory the server is
started from.
"""
import os

# Repo root = parent of the ``app`` package directory.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
os.makedirs(DATA_DIR, exist_ok=True)


def load_env() -> None:
    """Load ``PROJECT_ROOT/.env`` into ``os.environ`` (simple KEY=VALUE parser).

    Uses an absolute path so it works regardless of the current working
    directory. Existing environment variables are overwritten by .env values,
    matching the original behaviour.
    """
    env_path = os.path.join(PROJECT_ROOT, ".env")
    if not os.path.exists(env_path):
        return
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, val = line.split("=", 1)
                os.environ[key.strip()] = val.strip().strip("'\"")
