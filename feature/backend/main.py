"""Punto de entrada de la aplicacion FastAPI para Country Chaos: Egypt."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from feature.backend.config.settings import get_settings
from feature.backend.routes import ALL_ROUTERS
from feature.backend.services.exceptions import (
    ConflictError,
    NotFoundError,
    ServiceUnavailableError,
    ValidationDomainError,
)
from feature.neo4j.connection import check_connection as check_neo4j_connection, managed_session
from feature.neo4j.seed import seed_database


def _asegurar_catalogo_neo4j() -> None:
    """Verifica si el catalogo base existe en Neo4j y lo carga si esta vacio."""
    if not check_neo4j_connection():
        return
    try:
        with managed_session() as session:
            rec = session.run("MATCH (c:Ciudad) RETURN count(c) AS total").single()
            if rec is None or int(rec["total"]) == 0:
                seed_database(session=session)
    except Exception:
        pass


@asynccontextmanager
async def _lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Ejecuta la preparacion inicial del grafo al arrancar la aplicacion."""
    _asegurar_catalogo_neo4j()
    yield


def create_app() -> FastAPI:
    """Construye y configura la instancia principal de FastAPI."""
    settings = get_settings()

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="API REST y motor de simulacion para Country Chaos: Egypt.",
        lifespan=_lifespan,
    )

    # Configuracion de CORS para consumo desde el frontend.
    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Cache-Hit", "X-Cache-Source", "X-Cache-Elapsed-Ms"],
    )

    # Traduccion de excepciones de dominio a codigos HTTP consistentes.
    @application.exception_handler(NotFoundError)
    async def handle_not_found(_: Request, exc: NotFoundError) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": exc.message, "code": exc.code})

    @application.exception_handler(ValidationDomainError)
    async def handle_validation(_: Request, exc: ValidationDomainError) -> JSONResponse:
        return JSONResponse(status_code=400, content={"detail": exc.message, "code": exc.code})

    @application.exception_handler(ConflictError)
    async def handle_conflict(_: Request, exc: ConflictError) -> JSONResponse:
        return JSONResponse(status_code=409, content={"detail": exc.message, "code": exc.code})

    @application.exception_handler(ServiceUnavailableError)
    async def handle_unavailable(_: Request, exc: ServiceUnavailableError) -> JSONResponse:
        return JSONResponse(status_code=503, content={"detail": exc.message, "code": exc.code})

    @application.get("/", tags=["Sistema"], summary="Informacion general de la API")
    def root() -> dict[str, str]:
        """Retorna el nombre, estado y rutas principales de la aplicacion."""
        return {
            "app": settings.app_name,
            "version": settings.app_version,
            "docs": "/docs",
            "health": "/api/health",
            "web": "/web/",
        }

    # Montaje de todos los grupos de rutas de la API.
    for router in ALL_ROUTERS:
        application.include_router(router)

    # Servicio de archivos estaticos del frontend bajo /web.
    frontend_dir = Path(__file__).resolve().parents[2] / "frontend"
    if frontend_dir.is_dir():
        application.mount("/web", StaticFiles(directory=str(frontend_dir), html=True), name="frontend")

    return application


# Instancia usada por Uvicorn (feature.backend.main:app).
app = create_app()
