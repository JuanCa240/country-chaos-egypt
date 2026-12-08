"""Módulo de persistencia en PostgreSQL."""

from feature.persistence.postgres.connection import (
    check_connection,
    get_connection,
    get_postgres_config,
    managed_connection,
    transaction,
)
from feature.persistence.postgres.repositories.ranking_repository import (
    obtener_historial_ranking,
    obtener_ranking_partida_por_id,
)

__all__ = [
    "check_connection",
    "get_connection",
    "get_postgres_config",
    "managed_connection",
    "transaction",
    "obtener_historial_ranking",
    "obtener_ranking_partida_por_id",
]
