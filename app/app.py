"""Application factory: wires middleware and controllers together."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import load_env
from app.controllers import static_controller, upload_controller

# Load .env before anything reads os.environ (ngrok settings, etc.).
load_env()


def create_app() -> FastAPI:
    app = FastAPI(title="neop digital API", version="2.0.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(static_controller.router)
    app.include_router(upload_controller.router)
    return app


app = create_app()
