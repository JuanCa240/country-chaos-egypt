"""Pruebas end-to-end de la API FastAPI, motor de simulacion, PostgreSQL y Redis."""

from __future__ import annotations

import http.client
import json
import socket
import threading
import time
import unittest
from typing import Any

import uvicorn

from feature.backend.main import app
from feature.persistence.postgres.repositories.enfermedades_repository import eliminar_enfermedad
from feature.persistence.postgres.repositories.jugadores_repository import (
    eliminar_jugador,
    obtener_jugador_por_nombre,
)
from feature.persistence.redis.services.game_cache_service import invalidar_ranking


def _puerto_libre() -> int:
    """Reserva temporalmente un puerto TCP libre en localhost."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


class TestBackendAPI(unittest.TestCase):
    """Valida endpoints HTTP, contratos JSON, motor de turnos y cache Redis."""

    server: uvicorn.Server
    thread: threading.Thread
    port: int
    partidas_creadas: list[tuple[int, int]]
    jugadores_creados: set[str]

    @classmethod
    def setUpClass(cls) -> None:
        """Levanta un servidor Uvicorn temporal para ejecutar peticiones HTTP reales."""
        cls.partidas_creadas = []
        cls.jugadores_creados = set()

        cls.port = _puerto_libre()
        config = uvicorn.Config(app, host="127.0.0.1", port=cls.port, log_level="warning")
        cls.server = uvicorn.Server(config)
        cls.server.install_signal_handlers = lambda: None  # type: ignore[method-assign]
        cls.thread = threading.Thread(target=cls.server.run, daemon=True)
        cls.thread.start()

        # Espera breve hasta que el servidor responda en la raiz.
        for _ in range(50):
            try:
                status, _, _ = cls._request("GET", "/")
                if status == 200:
                    break
            except Exception:
                time.sleep(0.1)

    @classmethod
    def tearDownClass(cls) -> None:
        """Detiene el servidor temporal y limpia los registros creados en pruebas."""
        for id_partida, id_enfermedad in reversed(cls.partidas_creadas):
            try:
                cls._request("DELETE", f"/api/partidas/{id_partida}")
            except Exception:
                pass
            try:
                eliminar_enfermedad(id_enfermedad)
            except Exception:
                pass

        for nombre_jugador in cls.jugadores_creados:
            try:
                jugador = obtener_jugador_por_nombre(nombre_jugador)
                if jugador is not None:
                    eliminar_jugador(int(jugador["id_jugador"]))
            except Exception:
                pass

        invalidar_ranking()
        cls.server.should_exit = True
        cls.thread.join(timeout=5)

    @classmethod
    def _request(
        cls,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
    ) -> tuple[int, dict[str, str], Any]:
        """Ejecuta una solicitud HTTP directa a 127.0.0.1 y decodifica JSON."""
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {"Content-Type": "application/json"} if data is not None else {}
        conn = http.client.HTTPConnection("127.0.0.1", cls.port, timeout=15)
        try:
            conn.request(method, path, body=data, headers=headers)
            resp = conn.getresponse()
            raw = resp.read().decode("utf-8")
            resp_headers = {k.lower(): v for k, v in resp.getheaders()}
            content_type = resp_headers.get("content-type", "")
            body = json.loads(raw) if raw and "application/json" in content_type else raw
            return resp.status, resp_headers, body
        finally:
            conn.close()

    def test_01_sistema_salud_y_documentacion(self) -> None:
        """Verifica raiz, Swagger UI, salud de bases de datos y estadisticas de cache."""
        status_root, _, root_body = self._request("GET", "/")
        self.assertEqual(status_root, 200)
        self.assertEqual(root_body["docs"], "/docs")

        status_docs, _, docs_body = self._request("GET", "/docs")
        self.assertEqual(status_docs, 200)
        self.assertIn("Swagger UI", docs_body)

        status_health, _, health = self._request("GET", "/api/health")
        self.assertEqual(status_health, 200)
        self.assertTrue(health["services"]["postgres"]["ok"])
        self.assertTrue(health["services"]["redis"]["ok"])
        self.assertTrue(health["services"]["neo4j"]["ok"])

        status_web, _, web_html = self._request("GET", "/web/")
        self.assertEqual(status_web, 200)
        self.assertIn("Country Chaos: Egypt", web_html)

        status_stats, _, stats = self._request("GET", "/api/cache/stats")
        self.assertEqual(status_stats, 200)
        self.assertIn("hit_ratio", stats)

    def test_02_catalogos_agentes_ciudades_rutas_y_mutaciones(self) -> None:
        """Comprueba los catalogos de los 4 agentes, 15 ciudades, 4 tipos de ruta y 15 mutaciones."""
        status_ag, _, agentes = self._request("GET", "/api/catalogo/agentes")
        self.assertEqual(status_ag, 200)
        self.assertEqual({a["tipo_agente"] for a in agentes}, {"VIRUS", "BACTERIA", "HONGO", "PARASITO"})

        status_ci, _, ciudades = self._request("GET", "/api/catalogo/ciudades")
        self.assertEqual(status_ci, 200)
        self.assertEqual(len(ciudades), 15)
        self.assertEqual(ciudades[0]["id"], "EGY_001")

        status_ru, _, rutas = self._request("GET", "/api/catalogo/rutas")
        self.assertEqual(status_ru, 200)
        self.assertEqual({r["tipo"] for r in rutas}, {"CARRETERA", "FLUVIAL", "AEREO", "MARITIMO"})

        for agente in ("VIRUS", "BACTERIA", "HONGO", "PARASITO"):
            status_mut, _, muts = self._request("GET", f"/api/catalogo/mutaciones/{agente}")
            self.assertEqual(status_mut, 200)
            self.assertEqual(len(muts), 15)
            categorias = [m["categoria"] for m in muts]
            self.assertEqual(categorias.count("INFECCION"), 5)
            self.assertEqual(categorias.count("RESISTENCIA"), 5)
            self.assertEqual(categorias.count("LETALIDAD"), 5)

        status_err, _, _ = self._request("GET", "/api/catalogo/mutaciones/INEXISTENTE")
        self.assertEqual(status_err, 400)

    def test_03_ciclo_completo_partida_simulacion_mutacion_y_ranking(self) -> None:
        """Prueba creacion, avance de dias, compra de mutacion, cache Redis, ranking y cierre."""
        jugador_test = "TestBackendJugador_01"
        self.jugadores_creados.add(jugador_test)

        # 1. Crear nueva partida.
        status_create, _, estado = self._request(
            "POST",
            "/api/partidas",
            {
                "nombre_jugador": jugador_test,
                "nombre_enfermedad": "SIMON-ALPHA",
                "tipo_agente": "VIRUS",
                "ciudad_paciente_cero": "EGY_004",
            },
        )
        self.assertEqual(status_create, 201)
        id_partida = int(estado["partida"]["id_partida"])
        id_enfermedad = int(estado["partida"]["id_enfermedad"])
        self.partidas_creadas.append((id_partida, id_enfermedad))

        self.assertEqual(estado["partida"]["dia_actual"], 0)
        self.assertEqual(estado["indicadores"]["infectados"], 10)
        self.assertEqual(len(estado["ciudades"]), 15)
        self.assertGreaterEqual(len(estado["noticias"]), 1)

        # 2. Avanzar 18 dias para generar contagios, puntos y respuesta autonoma.
        status_adv, _, estado_avanzado = self._request(
            "POST",
            f"/api/partidas/{id_partida}/avanzar-dia",
            {"dias": 18},
        )
        self.assertEqual(status_adv, 200)
        self.assertGreater(estado_avanzado["partida"]["dia_actual"], 0)
        self.assertGreater(
            estado_avanzado["indicadores"]["infectados"] + estado_avanzado["indicadores"]["muertos"],
            10,
        )

        # 3. Validar intento de compra de mutacion bloqueada (debe dar 409).
        status_bloq, _, _ = self._request(
            "POST",
            f"/api/partidas/{id_partida}/mutaciones",
            {"id_mutacion": "VIR_INF_05"},
        )
        self.assertEqual(status_bloq, 409)

        # 4. Avanzar si aun faltan puntos para comprar VIR_INF_01 (costo 12).
        intentos = 0
        while (
            estado_avanzado["partida"]["estado_partida"] == "EN_CURSO"
            and estado_avanzado["indicadores"]["puntos"] < 12
            and intentos < 5
        ):
            _, _, estado_avanzado = self._request(
                "POST",
                f"/api/partidas/{id_partida}/avanzar-dia",
                {"dias": 10},
            )
            intentos += 1

        if estado_avanzado["partida"]["estado_partida"] == "EN_CURSO" and estado_avanzado["indicadores"]["puntos"] >= 12:
            # Verifica cache HIT sobre mutaciones en Neo4j antes de comprar.
            status_m1, _, _ = self._request("GET", f"/api/partidas/{id_partida}/mutaciones")
            self.assertEqual(status_m1, 200)
            status_m2, headers_m2, _ = self._request("GET", f"/api/partidas/{id_partida}/mutaciones")
            self.assertEqual(status_m2, 200)
            self.assertEqual(headers_m2.get("x-cache-hit"), "true")

            puntos_antes = int(estado_avanzado["indicadores"]["puntos"])
            status_buy, _, compra = self._request(
                "POST",
                f"/api/partidas/{id_partida}/mutaciones",
                {"id_mutacion": "VIR_INF_01"},
            )
            self.assertEqual(status_buy, 200)
            self.assertEqual(compra["puntos_restantes"], puntos_antes - 12)
            self.assertEqual(compra["mutacion"]["estado"], "ADQUIRIDA")

            # Verifica invalidacion del cache de mutaciones y consulta de evolucion en Neo4j.
            status_m3, headers_m3, muts_tras_compra = self._request(
                "GET",
                f"/api/partidas/{id_partida}/mutaciones",
            )
            self.assertEqual(status_m3, 200)
            self.assertEqual(headers_m3.get("x-cache-hit"), "false")
            mut_comprada = next(m for m in muts_tras_compra if m["id"] == "VIR_INF_01")
            self.assertEqual(mut_comprada["estado"], "ADQUIRIDA")

            status_ev, _, evolucion = self._request("GET", f"/api/partidas/{id_partida}/evolucion")
            self.assertEqual(status_ev, 200)
            self.assertEqual(evolucion["tipo_agente"], "VIRUS")
            self.assertEqual(len(evolucion["mutaciones"]), 1)
            self.assertEqual(evolucion["mutaciones"][0]["id_mutacion"], "VIR_INF_01")

            # Compra duplicada debe rechazarse con 409.
            status_dup, _, _ = self._request(
                "POST",
                f"/api/partidas/{id_partida}/mutaciones",
                {"id_mutacion": "VIR_INF_01"},
            )
            self.assertEqual(status_dup, 409)

        # 5. Comprobar cache HIT en noticias y ranking.
        invalidar_ranking()
        status_r1, headers_r1, ranking_1 = self._request("GET", "/api/ranking?tipo_agente=VIRUS")
        self.assertEqual(status_r1, 200)
        self.assertEqual(headers_r1.get("x-cache-hit"), "false")

        fila_propia = next((r for r in ranking_1 if r["id_partida"] == id_partida), None)
        self.assertIsNotNone(fila_propia)
        assert fila_propia is not None
        self.assertEqual(
            set(fila_propia.keys()),
            {
                "id_partida",
                "nombre_jugador",
                "nombre_enfermedad",
                "tipo_agente",
                "estado_partida",
                "dia_actual",
                "puntos_totales",
            },
        )

        status_r2, headers_r2, _ = self._request("GET", "/api/ranking?tipo_agente=VIRUS")
        self.assertEqual(status_r2, 200)
        self.assertEqual(headers_r2.get("x-cache-hit"), "true")

        # 6. Historial y resumen final.
        status_hist, _, historial = self._request("GET", f"/api/partidas/{id_partida}/historial")
        self.assertEqual(status_hist, 200)
        self.assertGreaterEqual(len(historial["historial_global"]), 2)
        self.assertEqual(len(historial["ciudades_dia"]), 15)

        if estado_avanzado["partida"]["estado_partida"] == "EN_CURSO":
            status_fin, _, resumen = self._request(
                "POST",
                f"/api/partidas/{id_partida}/finalizar",
                {"estado_final": "VICTORIA"},
            )
            self.assertEqual(status_fin, 200)
            self.assertEqual(resumen["estado_partida"], "VICTORIA")

        # 7. Partida finalizada no debe permitir avanzar mas dias (409).
        status_closed, _, _ = self._request(
            "POST",
            f"/api/partidas/{id_partida}/avanzar-dia",
            {"dias": 1},
        )
        self.assertEqual(status_closed, 409)

    def test_04_simulacion_cuatro_agentes_y_errores_404_400(self) -> None:
        """Verifica que los 4 tipos de agentes crean y simulan turnos correctamente."""
        jugador_test = "TestBackendJugador_CuatroAgentes"
        self.jugadores_creados.add(jugador_test)

        for agente, ciudad in (
            ("VIRUS", "EGY_004"),
            ("BACTERIA", "EGY_002"),
            ("HONGO", "EGY_011"),
            ("PARASITO", "EGY_012"),
        ):
            status_c, _, estado = self._request(
                "POST",
                "/api/partidas",
                {
                    "nombre_jugador": jugador_test,
                    "nombre_enfermedad": f"TEST-{agente}",
                    "tipo_agente": agente,
                    "ciudad_paciente_cero": ciudad,
                },
            )
            self.assertEqual(status_c, 201)
            id_p = int(estado["partida"]["id_partida"])
            id_e = int(estado["partida"]["id_enfermedad"])
            self.partidas_creadas.append((id_p, id_e))

            status_a, _, avanzado = self._request(
                "POST",
                f"/api/partidas/{id_p}/avanzar-dia",
                {"dias": 5},
            )
            self.assertEqual(status_a, 200)
            self.assertEqual(avanzado["partida"]["dia_actual"], 5)

        # Recursos inexistentes y parametros invalidos.
        status_404, _, _ = self._request("GET", "/api/partidas/99999999/estado")
        self.assertEqual(status_404, 404)

        status_400, _, _ = self._request("GET", "/api/ranking?tipo_agente=ALIEN")
        self.assertEqual(status_400, 400)


if __name__ == "__main__":
    unittest.main(verbosity=2)
