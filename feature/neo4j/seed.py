"""Carga inicial (seed) idempotente del catalogo de Country Chaos: Egypt en Neo4j."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from neo4j import Session

from feature.neo4j.connection import close_driver, managed_session

_MODULE_DIR = Path(__file__).resolve().parent
_DATA_FILE = _MODULE_DIR / "data" / "egypt_catalog.json"
_CONSTRAINTS_FILE = _MODULE_DIR / "queries" / "constraints.cypher"
_SEED_FILE = _MODULE_DIR / "queries" / "seed.cypher"


def _parse_cypher_statements(script_path: Path) -> list[str]:
    """Lee un archivo .cypher, remueve comentarios de linea y separa sentencias por ';'."""
    raw_text = script_path.read_text(encoding="utf-8")
    lines = [
        line
        for line in raw_text.splitlines()
        if not line.strip().startswith("//")
    ]
    cleaned = "\n".join(lines)
    return [stmt.strip() for stmt in cleaned.split(";") if stmt.strip()]


def load_catalog_data(data_path: Path | None = None) -> dict[str, Any]:
    """Carga el archivo JSON del catalogo de Egipto (agentes, ciudades, rutas y mutaciones)."""
    path = data_path or _DATA_FILE
    return json.loads(path.read_text(encoding="utf-8"))


def apply_constraints(session: Session | None = None) -> int:
    """Aplica todas las restricciones de unicidad e indices en Neo4j."""
    statements = _parse_cypher_statements(_CONSTRAINTS_FILE)
    with managed_session(session) as active_session:
        for statement in statements:
            active_session.run(statement).consume()
    return len(statements)


def seed_database(
    session: Session | None = None,
    *,
    data_path: Path | None = None,
) -> dict[str, int]:
    """Aplica restricciones y carga de forma idempotente el catalogo completo en Neo4j."""
    catalog = load_catalog_data(data_path)
    agentes: list[dict[str, Any]] = list(catalog["agentes"])
    ciudades: list[dict[str, Any]] = list(catalog["ciudades"])
    rutas: list[dict[str, Any]] = list(catalog["rutas"])

    mutaciones: list[dict[str, Any]] = []
    for tipo_agente, lista_muts in catalog["mutaciones_por_agente"].items():
        for mut in lista_muts:
            mutaciones.append({**mut, "tipo_agente": tipo_agente})

    params = {
        "agentes": agentes,
        "ciudades": ciudades,
        "rutas": rutas,
        "mutaciones": mutaciones,
    }

    seed_statements = _parse_cypher_statements(_SEED_FILE)

    with managed_session(session) as active_session:
        apply_constraints(active_session)
        for statement in seed_statements:
            active_session.run(statement, params).consume()

    return {
        "agentes": len(agentes),
        "ciudades": len(ciudades),
        "rutas": len(rutas),
        "mutaciones": len(mutaciones),
    }


def main() -> None:
    """Punto de entrada CLI: python -m feature.neo4j.seed"""
    try:
        resumen = seed_database()
        print(
            "Seed de Neo4j completado correctamente: "
            f"{resumen['agentes']} agentes, "
            f"{resumen['ciudades']} ciudades, "
            f"{resumen['rutas']} rutas, "
            f"{resumen['mutaciones']} mutaciones."
        )
    finally:
        close_driver()


if __name__ == "__main__":
    main()
