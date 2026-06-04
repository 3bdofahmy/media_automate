"""Entrypoint for the neop digital analytics API.

The FastAPI ``app`` lives in ``app.app`` (MVC package). This module re-exports it
so both ``uvicorn main:app`` and ``python main.py`` work, and contains the local
dev runner with optional ngrok tunnelling.
"""
from app.app import app  # noqa: F401  (re-exported for `uvicorn main:app`)

if __name__ == "__main__":
    import os
    import socket
    import sys

    import uvicorn

    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding="utf-8")
            sys.stderr.reconfigure(encoding="utf-8")
        except Exception:
            pass

    try:
        from pyngrok import ngrok
        NGROK_AVAILABLE = True
    except ImportError:
        NGROK_AVAILABLE = False

    host = "0.0.0.0"
    port = 8000

    try:
        local_ip = socket.gethostbyname(socket.gethostname())
    except Exception:
        local_ip = "127.0.0.1"

    # ── ngrok config (env loaded by app.config.load_env on import) ──────────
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
            tunnel = ngrok.connect(port, domain=ngrok_domain) if ngrok_domain else ngrok.connect(port)
            print("\n" + "=" * 70)
            print("🌐 NGROK TUNNEL ACTIVE")
            print("=" * 70)
            print(f"🔗 Public URL:     {tunnel.public_url}")
            print(f"📚 Public Docs:    {tunnel.public_url}/docs")
            print("=" * 70)
        except Exception as e:
            print(f"\n❌ NGROK ERROR: {e}")
    elif use_ngrok and not NGROK_AVAILABLE:
        print("\n⚠️ pyngrok is not installed — run: pip install pyngrok")
    else:
        print("\n✓ Running locally only")

    print("\n" + "=" * 70)
    print("Server starting...")
    print("=" * 70 + "\n")

    uvicorn.run("main:app", host=host, port=port, reload=True)
