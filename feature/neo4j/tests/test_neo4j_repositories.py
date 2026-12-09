"""Pruebas de integracion del modulo Neo4j contra la instancia real en Docker."""

from __future__ import annotations

import json
import unittest

from feature.backend.engine.graph_port import LocalGraphProvider
from feature.neo4j.connection import check_connection, close_driver, managed_session
from feature.neo4j.repositories import Neo4jGraphProvider
from feature.neo4j.seed import seed_database


class TestNeo4jModule(unittest.TestCase):
    """Valida conexion, seed idempotente, catalogo, arbol de mutaciones y aislamiento por partida."""

    PARTIDA_A = 900001
    PARTIDA_B = 900002

    @classmethod
    def setUpClass(cls) -> None:
        if not check_connection():
            raise unittest.SkipTest("Neo4j no esta disponible en bolt://localhost:7687")
        seed_database()
        cls.provider = Neo4jGraphProvider()
        cls.local_ref = LocalGraphProvider()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.provider.limpiar_estado_partida(cls.PARTIDA_A)
        cls.provider.limpiar_estado_partida(cls.PARTIDA_B)
        close_driver()

    def setUp(self) -> None:
        self.provider.limpiar_estado_partida(self.PARTIDA_A)
        self.provider.limpiar_estado_partida(self.PARTIDA_B)

    def tearDown(self) -> None:
        self.provider.limpiar_estado_partida(self.PARTIDA_A)
        self.provider.limpiar_estado_partida(self.PARTIDA_B)

    def test_conexion_y_seed_idempotente(self) -> None:
        self.assertTrue(check_connection())
        resumen_1 = seed_database()
        resumen_2 = seed_database()
        self.assertEqual(resumen_1, resumen_2)

        with managed_session() as session:
            counts = session.run(
                """
                MATCH (a:Agente) WITH count(a) AS agentes
                MATCH (c:Ciudad) WITH agentes, count(c) AS ciudades
                MATCH (m:Mutacion) WITH agentes, ciudades, count(m) AS mutaciones
                MATCH ()-[r:CONECTADA_CON]->()
                RETURN agentes, ciudades, mutaciones, count(r) AS rutas
                """
            ).single()
            self.assertIsNotNone(counts)
            self.assertEqual(counts["agentes"], 4)
            self.assertEqual(counts["ciudades"], 15)
            self.assertEqual(counts["mutaciones"], 60)
            self.assertEqual(counts["rutas"], 35)

    def test_paridad_catalogo_con_local_graph_provider(self) -> None:
        # Agentes
        agentes_neo = self.provider.listar_agentes()
        agentes_ref = self.local_ref.listar_agentes()
        self.assertEqual(agentes_neo, agentes_ref)
        self.assertIsNotNone(json.dumps(agentes_neo))

        # Ciudades
        ciudades_neo = self.provider.listar_ciudades()
        ciudades_ref = self.local_ref.listar_ciudades()
        self.assertEqual(ciudades_neo, ciudades_ref)

        # Busqueda por ID y por nombre (case-insensitive)
        self.assertEqual(self.provider.obtener_ciudad("egy_004")["nombre"], "El Cairo")
        self.assertEqual(self.provider.obtener_ciudad("el cairo")["id"], "EGY_004")
        self.assertIsNone(self.provider.obtener_ciudad("EGY_999"))
        self.assertIsNone(self.provider.obtener_agente("INEXISTENTE"))

        # Rutas base (mismos IDs, origen, destino, tipo, flujo y estado)
        rutas_neo = sorted(self.provider.listar_rutas(), key=lambda r: r["id_ruta"])
        rutas_ref = sorted(self.local_ref.listar_rutas(), key=lambda r: r["id_ruta"])
        self.assertEqual(rutas_neo, rutas_ref)
        tipos_ruta = {r["tipo"] for r in rutas_neo}
        self.assertEqual(tipos_ruta, {"CARRETERA", "FLUVIAL", "AEREO", "MARITIMO"})

        # Mutaciones por cada uno de los 4 agentes (15 cada uno: 5 INF, 5 RES, 5 LET)
        for agente in ("VIRUS", "BACTERIA", "HONGO", "PARASITO"):
            muts_neo = self.provider.listar_mutaciones(agente)
            muts_ref = self.local_ref.listar_mutaciones(agente)
            self.assertEqual(len(muts_neo), 15)
            by_id_neo = {m["id"]: m for m in muts_neo}
            by_id_ref = {m["id"]: m for m in muts_ref}
            self.assertEqual(by_id_neo, by_id_ref)

    def test_arbol_mutaciones_disponibles_y_exclusiones_en_grafo(self) -> None:
        self.provider.inicializar_estado_partida(self.PARTIDA_A, "VIRUS")

        # Al iniciar, solo las 3 raices sin prerrequisitos estan disponibles
        disponibles_0 = {m["id"] for m in self.provider.obtener_mutaciones_disponibles(self.PARTIDA_A)}
        self.assertEqual(disponibles_0, {"VIR_INF_01", "VIR_RES_01", "VIR_LET_01"})

        # Comprar VIR_INF_01 desbloquea VIR_INF_02 y VIR_INF_03
        reg = self.provider.registrar_mutacion_adquirida(self.PARTIDA_A, "VIR_INF_01", dia=2)
        self.assertEqual(reg, {"id_mutacion": "VIR_INF_01", "dia": 2})

        disponibles_1 = {m["id"] for m in self.provider.obtener_mutaciones_disponibles(self.PARTIDA_A)}
        self.assertIn("VIR_INF_02", disponibles_1)
        self.assertIn("VIR_INF_03", disponibles_1)
        self.assertNotIn("VIR_INF_01", disponibles_1)

        # Comprar rama hasta VIR_INF_04 (excluye VIR_LET_03) y prerrequisitos de VIR_LET_03
        self.provider.registrar_mutacion_adquirida(self.PARTIDA_A, "VIR_INF_02", dia=4)
        self.provider.registrar_mutacion_adquirida(self.PARTIDA_A, "VIR_INF_04", dia=6)
        self.provider.registrar_mutacion_adquirida(self.PARTIDA_A, "VIR_LET_01", dia=7)
        self.provider.registrar_mutacion_adquirida(self.PARTIDA_A, "VIR_LET_02", dia=8)

        disponibles_2 = {m["id"] for m in self.provider.obtener_mutaciones_disponibles(self.PARTIDA_A)}
        self.assertNotIn("VIR_LET_03", disponibles_2)
        self.assertIn("VIR_LET_04", disponibles_2)

        # Verificar historial ordenado y evolucion completa
        adquiridas = self.provider.obtener_mutaciones_adquiridas(self.PARTIDA_A)
        self.assertEqual(
            [item["id_mutacion"] for item in adquiridas],
            ["VIR_INF_01", "VIR_INF_02", "VIR_INF_04", "VIR_LET_01", "VIR_LET_02"],
        )
        evolucion = self.provider.obtener_evolucion_enfermedad(self.PARTIDA_A)
        self.assertIsNotNone(evolucion)
        self.assertEqual(evolucion["tipo_agente"], "VIRUS")
        self.assertEqual(len(evolucion["mutaciones"]), 5)
        self.assertEqual(evolucion["mutaciones"][0]["orden"], 1)
        self.assertEqual(evolucion["mutaciones"][4]["orden"], 5)

    def test_aislamiento_entre_partidas_rutas_y_contagios(self) -> None:
        self.provider.inicializar_estado_partida(self.PARTIDA_A, "VIRUS")
        self.provider.inicializar_estado_partida(self.PARTIDA_B, "PARASITO")

        # Modificar ruta y registrar mutacion/contagio SOLO en partida A
        ruta_act = self.provider.actualizar_ruta_partida(
            self.PARTIDA_A, "RUT_AER_01", flujo=0.3, estado="RESTRINGIDA"
        )
        self.assertEqual(ruta_act["flujo"], 0.3)
        self.assertEqual(ruta_act["estado"], "RESTRINGIDA")

        self.provider.registrar_mutacion_adquirida(self.PARTIDA_A, "VIR_INF_01", dia=3)
        self.provider.registrar_contagio_ciudad(self.PARTIDA_A, "EGY_004", "EGY_002", dia=3)
        # Intentar duplicar destino EGY_002 debe ser ignorado
        self.provider.registrar_contagio_ciudad(self.PARTIDA_A, "EGY_003", "EGY_002", dia=5)

        self.assertEqual(
            self.provider.obtener_cadena_contagio(self.PARTIDA_A),
            [{"origen": "EGY_004", "destino": "EGY_002", "dia": 3}],
        )

        # Verificar que partida B y el mapa base siguen intactos
        rutas_b = {r["id_ruta"]: r for r in self.provider.listar_rutas(self.PARTIDA_B)}
        self.assertEqual(rutas_b["RUT_AER_01"]["estado"], "ABIERTA")
        self.assertEqual(rutas_b["RUT_AER_01"]["flujo"], 0.85)
        self.assertEqual(self.provider.obtener_mutaciones_adquiridas(self.PARTIDA_B), [])
        self.assertEqual(self.provider.obtener_cadena_contagio(self.PARTIDA_B), [])

        rutas_base = {r["id_ruta"]: r for r in self.provider.listar_rutas()}
        self.assertEqual(rutas_base["RUT_AER_01"]["estado"], "ABIERTA")

        # Limpiar partida A no afecta a partida B
        self.provider.limpiar_estado_partida(self.PARTIDA_A)
        self.assertEqual(self.provider.obtener_mutaciones_adquiridas(self.PARTIDA_A), [])
        self.assertEqual(self.provider.obtener_cadena_contagio(self.PARTIDA_A), [])
        self.assertIsNotNone(self.provider.obtener_evolucion_enfermedad(self.PARTIDA_B))

    def test_manejo_errores_y_registros_inexistentes(self) -> None:
        self.provider.inicializar_estado_partida(self.PARTIDA_A, "HONGO")

        with self.assertRaises(ValueError):
            self.provider.inicializar_estado_partida(self.PARTIDA_A, "AGENTE_FALSO")

        with self.assertRaises(ValueError):
            self.provider.actualizar_ruta_partida(self.PARTIDA_A, "RUT_INEXISTENTE", 0.5, "RESTRINGIDA")

        with self.assertRaises(ValueError):
            self.provider.registrar_mutacion_adquirida(999999, "HON_INF_01", dia=1)

        with self.assertRaises(ValueError):
            self.provider.registrar_mutacion_adquirida(self.PARTIDA_A, "MUT_INEXISTENTE", dia=1)

        self.assertIsNone(self.provider.obtener_evolucion_enfermedad(999999))


if __name__ == "__main__":
    unittest.main()
