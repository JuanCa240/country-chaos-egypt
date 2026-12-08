"""Carga de variables de entorno y parametros basicos de la API."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

# Ruta al archivo .env en la raiz del repositorio.
_PROJECT_ROOT = Path(__file__).resolve().parents[3]
_ENV_FILE = _PROJECT_ROOT / ".env"
load_dotenv(dotenv_path=_ENV_FILE, override=False)


@dataclass(frozen=True)
class BackendSettings:
    """Agrupa los valores de configuracion del servidor y servicios."""

    app_name: str
    app_version: str
    host: str
    port: int
    cors_origins: tuple[str, ...]
    neo4j_uri: str
    neo4j_user: str
    neo4j_password: str


def _parse_cors_origins(raw: str | None) -> tuple[str, ...]:
    """Convierte una lista separada por comas en tupla de origenes permitidos."""
    if not raw or not raw.strip():
        return ("*",)
    return tuple(origen.strip() for origen in raw.split(",") if origen.strip())


@lru_cache(maxsize=1)
def get_settings() -> BackendSettings:
    """Construye y cachea la configuracion activa del backend."""
    load_dotenv(dotenv_path=_ENV_FILE, override=False)

    port_raw = os.getenv("BACKEND_PORT", "8000")
    try:
        port = int(port_raw)
    except ValueError:
        port = 8000

    return BackendSettings(
        app_name="Country Chaos: Egypt API",
        app_version="1.0.0",
        host=os.getenv("BACKEND_HOST", "0.0.0.0"),
        port=port,
        cors_origins=_parse_cors_origins(os.getenv("BACKEND_CORS_ORIGINS")),
        neo4j_uri=os.getenv("NEO4J_URI", "bolt://localhost:7687"),
        neo4j_user=os.getenv("NEO4J_USER", "neo4j"),
        neo4j_password=os.getenv("NEO4J_PASSWORD", ""),
    )
