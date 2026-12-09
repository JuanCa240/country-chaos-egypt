"""Neo4j connection and session management using the official neo4j Python driver."""

from __future__ import annotations

import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from neo4j import Driver, GraphDatabase, Session

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_ENV_FILE = _PROJECT_ROOT / ".env"
load_dotenv(dotenv_path=_ENV_FILE, override=False)

_driver_instance: Driver | None = None
_driver_signature: tuple[str, str, str] | None = None


def get_neo4j_config() -> dict[str, Any]:
    """Load Neo4j connection parameters from environment variables."""
    load_dotenv(dotenv_path=_ENV_FILE, override=False)

    uri = os.getenv("NEO4J_URI", "bolt://localhost:7687").strip()
    user = os.getenv("NEO4J_USER", "neo4j").strip()
    password = os.getenv("NEO4J_PASSWORD", "").strip()
    database = os.getenv("NEO4J_DATABASE", "neo4j").strip() or "neo4j"

    if not uri:
        raise ValueError("NEO4J_URI no puede estar vacio.")
    if not user:
        raise ValueError("NEO4J_USER no puede estar vacio.")

    return {
        "uri": uri,
        "user": user,
        "password": password,
        "database": database,
    }


def get_driver() -> Driver:
    """Return a shared Neo4j Driver instance, recreating it if config changed."""
    global _driver_instance, _driver_signature

    config = get_neo4j_config()
    signature = (config["uri"], config["user"], config["password"])

    if _driver_instance is not None and _driver_signature == signature:
        return _driver_instance

    if _driver_instance is not None:
        _driver_instance.close()

    _driver_instance = GraphDatabase.driver(
        config["uri"],
        auth=(config["user"], config["password"]),
        connection_timeout=5.0,
    )
    _driver_signature = signature
    return _driver_instance


def close_driver() -> None:
    """Close and reset the shared Neo4j Driver instance."""
    global _driver_instance, _driver_signature

    if _driver_instance is not None:
        _driver_instance.close()
        _driver_instance = None
        _driver_signature = None


@contextmanager
def managed_session(
    session: Session | None = None,
    *,
    database: str | None = None,
) -> Iterator[Session]:
    """Reuse an external session or open a short-lived Neo4j session."""
    if session is not None:
        yield session
        return

    config = get_neo4j_config()
    target_db = database or config["database"]
    driver = get_driver()
    with driver.session(database=target_db) as new_session:
        yield new_session


def check_connection() -> bool:
    """Verify that Neo4j is reachable with the configured credentials."""
    try:
        driver = get_driver()
        driver.verify_connectivity()
        with managed_session() as session:
            record = session.run("RETURN 1 AS ok").single()
            return bool(record and record["ok"] == 1)
    except Exception:
        return False
