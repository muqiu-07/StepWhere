"""FastAPI entry point for the P1 StepWhere text chain."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from server import storage
from server.routes import router


def create_app() -> FastAPI:
    application = FastAPI(
        title="StepWhere API",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://127.0.0.1:5173",
            "http://localhost:5173",
        ],
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "OPTIONS"],
        allow_headers=["Content-Type"],
    )
    application.include_router(router)

    @application.get("/health")
    def health() -> dict[str, bool]:
        return {"ok": True}

    storage.init_db()
    storage.seed_cases()
    return application


app = create_app()
