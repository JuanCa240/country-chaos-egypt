"""Pruebas de aceptación para el repositorio de historial y ranking en PostgreSQL.

Ejecución desde la raíz del proyecto:
    python -m feature.persistence.tests.test_ranking_repository
"""

from __future__ import annotations

import json
import unittest
from uuid import uuid4

from feature.persistence.postgres.repositories import (
    actualizar_estado_diario_partida,
    eliminar_enfermedad,
    eliminar_jugador,
    eliminar_partida,
    iniciar_nueva_partida,
    obtener_historial_ranking,
    obtener_ranking_partida_por_id,
    registrar_historial_ciudades_lote,
)

LLAVES_ESPERADAS = {
    "id_partida",
    "nombre_jugador",
    "nombre_enfermedad",
    "tipo_agente",
    "estado_partida",
    "dia_actual",
    "puntos_totales",
}


class TestRankingRepository(unittest.TestCase):
    """Valida la consulta relacional de historial y ranking contra PostgreSQL local."""

    def setUp(self) -> None:
        self.tag = uuid4().hex[:8]
        self.creadas: list[dict[str, int]] = []

        # 1) PARASITO - DERROTA - 500 puntos_totales en varios días/ciudades, saldo disponible = 40
        p1 = self._crear_escenario(
            jugador=f"rk_j1_{self.tag}",
            enfermedad=f"EGYPT-X-{self.tag}",
            tipo_agente="PARASITO",
            ciudad="EGY_001",
            dia_actual=65,
            saldo_puntos=40,
            estado_partida="DERROTA",
            historial_por_dia={
                1: [
                    {"ciudad_nombre": "EGY_001", "sanos": 900_000, "infectados": 90_000, "muertos": 10_000, "puntos_ganados": 120},
                    {"ciudad_nombre": "EGY_002", "sanos": 500_000, "infectados": 10_000, "muertos": 5_000, "puntos_ganados": 80},
                ],
                10: [
                    {"ciudad_nombre": "EGY_001", "sanos": 700_000, "infectados": 200_000, "muertos": 100_000, "puntos_ganados": 180},
                    {"ciudad_nombre": "EGY_003", "sanos": 300_000, "infectados": 50_000, "muertos": 20_000, "puntos_ganados": 120},
                ],
            },
        )
        self.p_parasito_derrota_500 = p1

        # 2) VIRUS - VICTORIA - 300 puntos_totales en 35 días (desempate por estado y días)
        p2 = self._crear_escenario(
            jugador=f"rk_j2_{self.tag}",
            enfermedad=f"NILUS-V-{self.tag}",
            tipo_agente="VIRUS",
            ciudad="EGY_001",
            dia_actual=35,
            saldo_puntos=15,
            estado_partida="VICTORIA",
            historial_por_dia={
                1: [{"ciudad_nombre": "EGY_001", "sanos": 800_000, "infectados": 150_000, "muertos": 50_000, "puntos_ganados": 100}],
                2: [{"ciudad_nombre": "EGY_002", "sanos": 400_000, "infectados": 100_000, "muertos": 80_000, "puntos_ganados": 200}],
            },
        )
        self.p_virus_victoria_300_d35 = p2

        # 3) BACTERIA - VICTORIA - 300 puntos_totales en 50 días (empata en puntos y VICTORIA, pierde por más días)
        p3 = self._crear_escenario(
            jugador=f"rk_j3_{self.tag}",
            enfermedad=f"LUXOR-B-{self.tag}",
            tipo_agente="BACTERIA",
            ciudad="EGY_004",
            dia_actual=50,
            saldo_puntos=999,  # Saldo alto a propósito para comprobar que NO se usa partidas.puntos
            estado_partida="VICTORIA",
            historial_por_dia={
                5: [{"ciudad_nombre": "EGY_004", "sanos": 100_000, "infectados": 50_000, "muertos": 50_000, "puntos_ganados": 300}],
            },
        )
        self.p_bacteria_victoria_300_d50 = p3

        # 4) HONGO - DERROTA - 300 puntos_totales en 20 días (empata en puntos, pero DERROTA va debajo de VICTORIA)
        p4 = self._crear_escenario(
            jugador=f"rk_j4_{self.tag}",
            enfermedad=f"SAHARA-H-{self.tag}",
            tipo_agente="HONGO",
            ciudad="EGY_005",
            dia_actual=20,
            saldo_puntos=5,
            estado_partida="DERROTA",
            historial_por_dia={
                3: [{"ciudad_nombre": "EGY_005", "sanos": 200_000, "infectados": 10_000, "muertos": 10_000, "puntos_ganados": 300}],
            },
        )
        self.p_hongo_derrota_300_d20 = p4

        # 5) VIRUS - EN_CURSO - SIN historial_diario_ciudad (debe retornar puntos_totales = 0 aunque saldo = 75)
        p5 = self._crear_escenario(
            jugador=f"rk_j5_{self.tag}",
            enfermedad=f"GIZA-0-{self.tag}",
            tipo_agente="VIRUS",
            ciudad="EGY_002",
            dia_actual=0,
            saldo_puntos=75,
            estado_partida="EN_CURSO",
            historial_por_dia={},
        )
        self.p_virus_sin_historial = p5

        self.ids_prueba = {item["id_partida"] for item in self.creadas}

    def tearDown(self) -> None:
        # Limpiar todos los registros creados para dejar la base intacta
        for item in reversed(self.creadas):
            eliminar_partida(item["id_partida"], eliminar_dependencias=True)
            eliminar_enfermedad(item["id_enfermedad"])
            eliminar_jugador(item["id_jugador"])

    def _crear_escenario(
        self,
        jugador: str,
        enfermedad: str,
        tipo_agente: str,
        ciudad: str,
        dia_actual: int,
        saldo_puntos: int,
        estado_partida: str,
        historial_por_dia: dict[int, list[dict[str, object]]],
    ) -> int:
        res = iniciar_nueva_partida(
            nombre_jugador=jugador,
            nombre_enfermedad=enfermedad,
            tipo_agente=tipo_agente,
            ciudad_paciente_cero=ciudad,
            estado_inicial="EN_CURSO",
            puntos_iniciales=saldo_puntos,
        )
        id_partida = res["partida"]["id_partida"]
        self.creadas.append(
            {
                "id_partida": id_partida,
                "id_jugador": res["jugador"]["id_jugador"],
                "id_enfermedad": res["enfermedad"]["id_enfermedad"],
            }
        )

        actualizar_estado_diario_partida(
            id_partida=id_partida,
            dia_actual=dia_actual,
            puntos=saldo_puntos,
            nivel_alerta="ALERTA",
            progreso_cura=100 if estado_partida == "DERROTA" else 40,
            estado_partida=estado_partida,
        )

        for dia, registros in historial_por_dia.items():
            registrar_historial_ciudades_lote(id_partida=id_partida, dia=dia, registros=registros)

        return id_partida

    def _filtrar_prueba(self, filas: list[dict[str, object]]) -> list[dict[str, object]]:
        return [f for f in filas if f["id_partida"] in self.ids_prueba]

    def test_01_una_fila_por_partida_suma_multidia_y_contrato_json(self) -> None:
        filas = self._filtrar_prueba(obtener_historial_ranking())
        self.assertEqual(len(filas), 5, "Debe devolver exactamente una fila por cada partida de prueba.")

        # Verificar llaves exactas y serialización JSON limpia
        for fila in filas:
            self.assertEqual(set(fila.keys()), LLAVES_ESPERADAS)
            self.assertIsInstance(fila["puntos_totales"], int)
            self.assertTrue(json.dumps(fila))

        por_id = {f["id_partida"]: f for f in filas}

        # Suma de 4 registros en 2 días y 3 ciudades = 120 + 80 + 180 + 120 = 500 (no saldo 40)
        p1 = por_id[self.p_parasito_derrota_500]
        self.assertEqual(p1["nombre_jugador"], f"rk_j1_{self.tag}")
        self.assertEqual(p1["nombre_enfermedad"], f"EGYPT-X-{self.tag}")
        self.assertEqual(p1["tipo_agente"], "PARASITO")
        self.assertEqual(p1["estado_partida"], "DERROTA")
        self.assertEqual(p1["dia_actual"], 65)
        self.assertEqual(p1["puntos_totales"], 500)

        # No confundir con partidas.puntos (saldo = 999 vs acumulado = 300)
        p3 = por_id[self.p_bacteria_victoria_300_d50]
        self.assertEqual(p3["puntos_totales"], 300)

    def test_02_cero_puntos_cuando_no_hay_historial(self) -> None:
        fila = obtener_ranking_partida_por_id(self.p_virus_sin_historial)
        self.assertIsNotNone(fila)
        assert fila is not None
        self.assertEqual(set(fila.keys()), LLAVES_ESPERADAS)
        self.assertEqual(fila["puntos_totales"], 0)
        self.assertEqual(fila["estado_partida"], "EN_CURSO")
        self.assertEqual(fila["dia_actual"], 0)

        self.assertIsNone(obtener_ranking_partida_por_id(-1))

    def test_03_orden_ranking_y_desempates(self) -> None:
        filas = self._filtrar_prueba(obtener_historial_ranking())
        orden_ids = [f["id_partida"] for f in filas]
        esperado = [
            self.p_parasito_derrota_500,     # 500 pts
            self.p_virus_victoria_300_d35,   # 300 pts, VICTORIA, 35 días
            self.p_bacteria_victoria_300_d50,  # 300 pts, VICTORIA, 50 días
            self.p_hongo_derrota_300_d20,    # 300 pts, DERROTA, 20 días
            self.p_virus_sin_historial,      # 0 pts
        ]
        self.assertEqual(orden_ids, esperado)

    def test_04_filtros_por_agente_y_estado(self) -> None:
        # Filtro "Todos" equivalente a sin filtro
        todos = self._filtrar_prueba(obtener_historial_ranking(tipo_agente="Todos"))
        self.assertEqual(len(todos), 5)

        # Filtro por cada agente
        solo_virus = self._filtrar_prueba(obtener_historial_ranking(tipo_agente="VIRUS"))
        self.assertEqual(
            [f["id_partida"] for f in solo_virus],
            [self.p_virus_victoria_300_d35, self.p_virus_sin_historial],
        )

        solo_bacteria = self._filtrar_prueba(obtener_historial_ranking(tipo_agente="bacteria"))
        self.assertEqual([f["id_partida"] for f in solo_bacteria], [self.p_bacteria_victoria_300_d50])

        solo_hongo = self._filtrar_prueba(obtener_historial_ranking(tipo_agente="HONGO"))
        self.assertEqual([f["id_partida"] for f in solo_hongo], [self.p_hongo_derrota_300_d20])

        solo_parasito = self._filtrar_prueba(obtener_historial_ranking(tipo_agente="PARASITO"))
        self.assertEqual([f["id_partida"] for f in solo_parasito], [self.p_parasito_derrota_500])

        # Filtro por estado individual
        solo_victorias = self._filtrar_prueba(obtener_historial_ranking(estado_partida="VICTORIA"))
        self.assertEqual(
            [f["id_partida"] for f in solo_victorias],
            [self.p_virus_victoria_300_d35, self.p_bacteria_victoria_300_d50],
        )

        # Filtro por múltiples estados (partidas finalizadas)
        finalizadas = self._filtrar_prueba(
            obtener_historial_ranking(estado_partida=["VICTORIA", "DERROTA"])
        )
        self.assertEqual(
            [f["id_partida"] for f in finalizadas],
            [
                self.p_parasito_derrota_500,
                self.p_virus_victoria_300_d35,
                self.p_bacteria_victoria_300_d50,
                self.p_hongo_derrota_300_d20,
            ],
        )

        # Filtro combinado agente + estado
        virus_victoria = self._filtrar_prueba(
            obtener_historial_ranking(tipo_agente="VIRUS", estado_partida="VICTORIA")
        )
        self.assertEqual([f["id_partida"] for f in virus_victoria], [self.p_virus_victoria_300_d35])

        # Validación de entradas inválidas
        with self.assertRaises(ValueError):
            obtener_historial_ranking(tipo_agente="PRION")
        with self.assertRaises(ValueError):
            obtener_historial_ranking(estado_partida="PAUSADA")


if __name__ == "__main__":
    unittest.main(verbosity=2)
