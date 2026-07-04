"""Application FastAPI Grue — démo localhost, sans auth (choix du brief)."""

from __future__ import annotations

import logging
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .api.routes import router
from .config import get_settings
from .db import get_conn
from .errors import GrueError

logger = logging.getLogger("grue")


def create_app() -> FastAPI:
    logging.basicConfig(
        level=logging.INFO,
        format='{"ts": "%(asctime)s", "level": "%(levelname)s", "logger": "%(name)s", "msg": "%(message)s"}',
    )
    settings = get_settings()
    app = FastAPI(
        title="Grue — backend",
        description="Copilote de déclaration préalable (démo) : géodonnées, moteur de règles, agents, plans SVG, PDF.",
        version="0.1.0",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000", "http://localhost:5173", "http://127.0.0.1:3000", "http://127.0.0.1:5173"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(GrueError)
    async def grue_error_handler(request: Request, exc: GrueError) -> JSONResponse:
        logger.warning("erreur %s sur %s : %s", exc.code, request.url.path, exc.error_fr)
        return JSONResponse(status_code=exc.status_code, content=exc.payload())

    @app.exception_handler(Exception)
    async def unexpected_error_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("erreur inattendue sur %s", request.url.path)
        return JSONResponse(
            status_code=500,
            content={
                "code": "erreur_interne",
                "error_fr": "Une erreur interne est survenue.",
                "action_fr": "Réessayez ; si l'erreur persiste, consultez les journaux du serveur.",
            },
        )

    @app.middleware("http")
    async def access_log(request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        logger.info(
            "%s %s -> %s (%.0f ms)",
            request.method,
            request.url.path,
            response.status_code,
            (time.perf_counter() - start) * 1000,
        )
        return response

    app.include_router(router)
    get_conn()  # initialise la base au démarrage
    if settings.demo_offline:
        logger.info("DEMO_OFFLINE=1 : cache seul, tout miss échoue bruyamment")
    if not settings.agents_enabled:
        logger.warning(
            "ANTHROPIC_API_KEY absent : agents indisponibles (GRUE_AGENT_FALLBACK=%s)",
            settings.agent_fallback or "aucun",
        )
    return app


app = create_app()
