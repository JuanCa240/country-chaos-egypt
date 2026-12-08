"""Registro central de routers HTTP del backend."""

from feature.backend.routes.catalogo_routes import router as catalogo_router
from feature.backend.routes.health_routes import router as health_router
from feature.backend.routes.partidas_routes import router as partidas_router
from feature.backend.routes.ranking_routes import router as ranking_router

ALL_ROUTERS = (
    health_router,
    catalogo_router,
    ranking_router,
    partidas_router,
)

__all__ = [
    "ALL_ROUTERS",
    "health_router",
    "catalogo_router",
    "ranking_router",
    "partidas_router",
]
