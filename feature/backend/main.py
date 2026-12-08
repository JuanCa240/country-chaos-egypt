"""Punto de entrada de la aplicacion FastAPI para Country Chaos: Egypt."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from feature.backend.config.settings import get_settings
from feature.backend.routes import ALL_ROUTERS
from feature.backend.services.exceptions import (
    ConflictError,
    NotFoundError,
    ServiceUnavailableError,
    ValidationDomainError,
)


def create_app() -> FastAPI:
    """Construye y configura la instancia principal de FastAPI."""
    settings = get_settings()

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="API REST y motor de simulacion para Country Chaos: Egypt.",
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
        """Retorna el nombre, estado y ruta de documentacion de la API."""
        return {
            "app": settings.app_name,
            "version": settings.app_version,
            "docs": "/docs",
            "health": "/api/health",
        }

    # Montaje de todos los grupos de rutas del backend.
    for router in ALL_ROUTERS:
        application.include_router(router)

    return application


# Instancia usada por Uvicorn (feature.backend.main:app).
app = create_app()
