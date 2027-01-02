"""FastAPI entry point for the P1 StepWhere text chain."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.datastructures import MutableHeaders

from server import storage
from server.guard import RequestGuardMiddleware
from server.routes import router


SECURITY_HEADERS = {
    "x-content-type-options": "nosniff",
    "referrer-policy": "no-referrer",
    "content-security-policy": (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline'; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data: blob:; "
        "font-src 'self' data:; "
        "connect-src 'self' http: https:; "
        "object-src 'none'; "
        "base-uri 'self'; "
        "form-action 'self'; "
        "frame-ancestors 'none'"
    ),
}


class SecurityHeadersMiddleware:
    """Apply baseline browser hardening headers to every HTTP response."""

    def __init__(self, app: Any) -> None:
        self.app = app

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_headers(message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                for name, value in SECURITY_HEADERS.items():
                    headers[name] = value
            await send(message)

        await self.app(scope, receive, send_with_headers)


def _cors_origins() -> list[str]:
    configured = os.environ.get("STEPWHERE_CORS_ORIGINS")
    if configured is None:
        return [
            "http://127.0.0.1:5173",
            "http://localhost:5173",
        ]
    if configured.strip() == "*":
        return ["*"]
    return [origin.strip() for origin in configured.split(",") if origin.strip()]


def create_app() -> FastAPI:
    application = FastAPI(
        title="StepWhere API",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    # Starlette wraps in reverse registration order, so CORS is outermost and
    # 429 responses produced by the guard still receive CORS headers.
    application.add_middleware(RequestGuardMiddleware)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=_cors_origins(),
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "OPTIONS"],
        allow_headers=["Content-Type"],
    )
    # Added last so it is outermost: error, rate-limit and static responses all
    # receive the same browser hardening headers.
    application.add_middleware(SecurityHeadersMiddleware)
    application.include_router(router)

    @application.get("/health")
    def health() -> dict[str, bool]:
        return {"ok": True}

    storage.init_db()
    storage.seed_cases()
    storage.seed_practice_cases()

    static_dir = os.environ.get("STEPWHERE_STATIC_DIR", "").strip()
    if static_dir:
        static_path = Path(static_dir).expanduser()
        if static_path.is_dir():
            application.mount(
                "/",
                StaticFiles(directory=str(static_path), html=True),
                name="stepwhere-static",
            )
    return application


app = create_app()
