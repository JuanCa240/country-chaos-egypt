"""Pruebas de integración CRUD y transacciones para los 6 repositorios de PostgreSQL.

Ejecución desde la raíz del proyecto:
    python -m feature.persistence.tests.test_postgres_repositories
"""

from __future__ import annotations

import json
import unittest
from uuid import uuid4

from fastapi.encoders import jsonable_encoder
from psycopg.errors import UniqueViolation

from feature.persistence.postgres.connection import check_connection, get_connection, transaction
from feature.persistence.postgres.repositories import (
    actualizar_enfermedad,
    actualizar_estado_diario_partida,
    actualizar_historial_ciudad,
    actualizar_historial_global,
    actualizar_jugador,
    actualizar_noticia,
    actualizar_puntos_partida,
    crear_enfermedad,
    crear_jugador,
    crear_noticia,
    crear_noticias_lote,
    crear_partida,
    eliminar_enfermedad,
    eliminar_historial_ciudad,
    eliminar_historial_global,
    eliminar_jugador,
    eliminar_noticia,
    eliminar_partida,
    finalizar_partida,
    iniciar_nueva_partida,
    listar_enfermedades,
    listar_historial_ciudades_por_dia,
    listar_historial_global_por_partida,
    listar_historial_por_ciudad,
    listar_jugadores,
    listar_noticias_por_partida,
    listar_partidas,
    obtener_enfermedad_por_id,
    obtener_historial_ciudad_en_dia,
    obtener_historial_ciudad_por_id,
    obtener_historial_global_por_dia,
    obtener_historial_global_por_id,
    obtener_jugador_por_id,
    obtener_jugador_por_nombre,
    obtener_noticia_por_id,
    obtener_o_crear_jugador,
    obtener_partida_detalle,
    obtener_partida_por_id,
    obtener_totales_nacionales_por_dia,
    registrar_avance_dia,
    registrar_historial_ciudad,
    registrar_historial_ciudades_lote,
    registrar_historial_global,
)


def _sufijo() -> str:
    return uuid4().hex[:8]


class TestPostgresRepositories(unittest.TestCase):
    """Valida conexión, CRUD, restricciones e integridad transaccional en PostgreSQL local."""

    def test_01_conexion_y_seis_tablas(self) -> None:
        self.assertTrue(check_connection(), "No se pudo conectar a PostgreSQL local.")

        esperadas = {
            "enfermedades",
            "historial_diario_ciudad",
            "historial_diario_global",
            "jugadores",
            "noticia_pais",
            "partidas",
        }
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT table_name
                    FROM information_schema.tables
                    WHERE table_schema = 'public'
                    """
                )
                existentes = {row["table_name"] for row in cur.fetchall()}

        self.assertTrue(
            esperadas.issubset(existentes),
            f"Faltan tablas en PostgreSQL. Esperadas: {sorted(esperadas)}, encontradas: {sorted(existentes)}",
        )

    def test_02_crud_jugadores(self) -> None:
        tag = _sufijo()
        nombre_inicial = f"test_jugador_{tag}"
        nombre_actualizado = f"test_jugador_edit_{tag}"
        id_jugador: int | None = None

        try:
            creado = crear_jugador(nombre_inicial)
            id_jugador = creado["id_jugador"]
            self.assertIsInstance(id_jugador, int)
            self.assertEqual(creado["nombre"], nombre_inicial)

            por_id = obtener_jugador_por_id(id_jugador)
            self.assertEqual(por_id, creado)

            por_nombre = obtener_jugador_por_nombre(nombre_inicial)
            self.assertEqual(por_nombre, creado)

            reutilizado = obtener_o_crear_jugador(nombre_inicial)
            self.assertEqual(reutilizado["id_jugador"], id_jugador)

            with self.assertRaises(UniqueViolation):
                crear_jugador(nombre_inicial)

            listado = listar_jugadores(limit=1000)
            self.assertTrue(any(j["id_jugador"] == id_jugador for j in listado))

            actualizado = actualizar_jugador(id_jugador, nombre_actualizado)
            self.assertIsNotNone(actualizado)
            assert actualizado is not None
            self.assertEqual(actualizado["nombre"], nombre_actualizado)

            self.assertTrue(eliminar_jugador(id_jugador))
            self.assertIsNone(obtener_jugador_por_id(id_jugador))
            id_jugador = None
        finally:
            if id_jugador is not None:
                eliminar_jugador(id_jugador)

    def test_03_crud_enfermedades(self) -> None:
        tag = _sufijo()
        id_enfermedad: int | None = None

        try:
            creada = crear_enfermedad(
                nombre=f"EGYPT-V-{tag}",
                tipo_agente="virus",
                ciudad_paciente_cero="EGY_001",
            )
            id_enfermedad = creada["id_enfermedad"]
            self.assertIsInstance(id_enfermedad, int)
            self.assertEqual(creada["tipo_agente"], "VIRUS")
            self.assertEqual(creada["ciudad_paciente_cero"], "EGY_001")

            obtenida = obtener_enfermedad_por_id(id_enfermedad)
            self.assertEqual(obtenida, creada)

            virus_list = listar_enfermedades(tipo_agente="VIRUS", limit=1000)
            self.assertTrue(any(e["id_enfermedad"] == id_enfermedad for e in virus_list))

            actualizada = actualizar_enfermedad(
                id_enfermedad,
                nombre=f"EGYPT-B-{tag}",
                tipo_agente="BACTERIA",
                ciudad_paciente_cero="EGY_002",
            )
            self.assertIsNotNone(actualizada)
            assert actualizada is not None
            self.assertEqual(actualizada["tipo_agente"], "BACTERIA")
            self.assertEqual(actualizada["ciudad_paciente_cero"], "EGY_002")

            with self.assertRaises(ValueError):
                crear_enfermedad(f"Bad-{tag}", "PRION", "EGY_001")

            self.assertTrue(eliminar_enfermedad(id_enfermedad))
            self.assertIsNone(obtener_enfermedad_por_id(id_enfermedad))
            id_enfermedad = None
        finally:
            if id_enfermedad is not None:
                eliminar_enfermedad(id_enfermedad)

    def test_04_crud_partidas_y_reglas_estado(self) -> None:
        tag = _sufijo()
        id_jugador: int | None = None
        id_enfermedad: int | None = None
        id_partida: int | None = None

        try:
            jugador = crear_jugador(f"test_p_jug_{tag}")
            id_jugador = jugador["id_jugador"]
            enfermedad = crear_enfermedad(f"EGYPT-H-{tag}", "HONGO", "EGY_003")
            id_enfermedad = enfermedad["id_enfermedad"]

            partida = crear_partida(id_jugador=id_jugador, id_enfermedad=id_enfermedad)
            id_partida = partida["id_partida"]
            self.assertEqual(partida["estado_partida"], "ESPERANDO")
            self.assertIsNone(partida["fecha_fin"])
            self.assertEqual(partida["dia_actual"], 0)
            self.assertEqual(partida["puntos"], 0)

            # Enfermedad exclusiva por partida (UNIQUE id_enfermedad)
            with self.assertRaises(UniqueViolation):
                crear_partida(id_jugador=id_jugador, id_enfermedad=id_enfermedad)

            en_curso = actualizar_estado_diario_partida(
                id_partida=id_partida,
                dia_actual=5,
                puntos=35,
                nivel_alerta="VIGILANCIA",
                progreso_cura=12,
                estado_partida="EN_CURSO",
            )
            self.assertIsNotNone(en_curso)
            assert en_curso is not None
            self.assertEqual(en_curso["estado_partida"], "EN_CURSO")
            self.assertIsNone(en_curso["fecha_fin"])
            self.assertEqual(en_curso["dia_actual"], 5)

            con_gasto = actualizar_puntos_partida(id_partida, 20)
            assert con_gasto is not None
            self.assertEqual(con_gasto["puntos"], 20)

            detalle = obtener_partida_detalle(id_partida)
            self.assertIsNotNone(detalle)
            assert detalle is not None
            self.assertEqual(detalle["nombre_jugador"], jugador["nombre"])
            self.assertEqual(detalle["ciudad_paciente_cero"], "EGY_003")

            finalizada = finalizar_partida(id_partida, "VICTORIA")
            assert finalizada is not None
            self.assertEqual(finalizada["estado_partida"], "VICTORIA")
            self.assertIsNotNone(finalizada["fecha_fin"])
            self.assertGreaterEqual(finalizada["fecha_fin"], finalizada["fecha_inicio"])

            # Verificar compatibilidad JSON para FastAPI
            payload_json = json.dumps(jsonable_encoder(finalizada))
            self.assertIn('"estado_partida": "VICTORIA"', payload_json)

            partidas_jugador = listar_partidas(id_jugador=id_jugador, estado_partida="VICTORIA")
            self.assertEqual(len(partidas_jugador), 1)
            self.assertEqual(partidas_jugador[0]["id_partida"], id_partida)

            self.assertTrue(eliminar_partida(id_partida))
            self.assertIsNone(obtener_partida_por_id(id_partida))
            id_partida = None
        finally:
            if id_partida is not None:
                eliminar_partida(id_partida, eliminar_dependencias=True)
            if id_enfermedad is not None:
                eliminar_enfermedad(id_enfermedad)
            if id_jugador is not None:
                eliminar_jugador(id_jugador)

    def test_05_crud_historial_diario_ciudad(self) -> None:
        tag = _sufijo()
        creado = iniciar_nueva_partida(
            nombre_jugador=f"test_hc_jug_{tag}",
            nombre_enfermedad=f"EGYPT-P-{tag}",
            tipo_agente="PARASITO",
            ciudad_paciente_cero="EGY_001",
        )
        id_partida = creado["partida"]["id_partida"]
        id_jugador = creado["jugador"]["id_jugador"]
        id_enfermedad = creado["enfermedad"]["id_enfermedad"]

        try:
            fila_d0 = registrar_historial_ciudad(
                id_partida=id_partida,
                ciudad_nombre="EGY_001",
                dia=0,
                sanos=9_999_999,
                infectados=1,
                muertos=0,
                puntos_ganados=0,
            )
            id_fila = fila_d0["id_historial_diario_ciudad"]
            self.assertEqual(obtener_historial_ciudad_por_id(id_fila), fila_d0)
            self.assertEqual(obtener_historial_ciudad_en_dia(id_partida, 0, "EGY_001"), fila_d0)

            with self.assertRaises(UniqueViolation):
                registrar_historial_ciudad(
                    id_partida=id_partida,
                    ciudad_nombre="EGY_001",
                    dia=0,
                    sanos=10,
                    infectados=1,
                    muertos=0,
                    puntos_ganados=0,
                )

            lote_d1 = registrar_historial_ciudades_lote(
                id_partida=id_partida,
                dia=1,
                registros=[
                    {
                        "ciudad_nombre": "EGY_001",
                        "sanos": 9_990_000,
                        "infectados": 9_900,
                        "muertos": 100,
                        "puntos_ganados": 15,
                    },
                    {
                        "id_ciudad": "EGY_002",
                        "sanos": 4_999_500,
                        "infectados": 500,
                        "muertos": 0,
                        "puntos_ganados": 5,
                    },
                ],
            )
            self.assertEqual(len(lote_d1), 2)

            por_dia = listar_historial_ciudades_por_dia(id_partida, 1)
            self.assertEqual([r["ciudad_nombre"] for r in por_dia], ["EGY_001", "EGY_002"])

            por_ciudad = listar_historial_por_ciudad(id_partida, "EGY_001")
            self.assertEqual([r["dia"] for r in por_ciudad], [0, 1])

            totales = obtener_totales_nacionales_por_dia(id_partida, 1)
            self.assertEqual(totales["ciudades_registradas"], 2)
            self.assertEqual(totales["sanos"], 14_989_500)
            self.assertEqual(totales["infectados"], 10_400)
            self.assertEqual(totales["muertos"], 100)
            self.assertEqual(totales["poblacion_total"], 15_000_000)
            self.assertEqual(totales["puntos_ganados"], 20)
            self.assertIsInstance(totales["sanos"], int)

            actualizado = actualizar_historial_ciudad(
                id_fila, sanos=9_999_990, infectados=10, muertos=0, puntos_ganados=2
            )
            assert actualizado is not None
            self.assertEqual(actualizado["infectados"], 10)
            self.assertEqual(actualizado["puntos_ganados"], 2)

            self.assertTrue(eliminar_historial_ciudad(id_fila))
            self.assertIsNone(obtener_historial_ciudad_por_id(id_fila))
        finally:
            eliminar_partida(id_partida, eliminar_dependencias=True)
            eliminar_enfermedad(id_enfermedad)
            eliminar_jugador(id_jugador)

    def test_06_crud_historial_diario_global(self) -> None:
        tag = _sufijo()
        creado = iniciar_nueva_partida(
            nombre_jugador=f"test_hg_jug_{tag}",
            nombre_enfermedad=f"EGYPT-G-{tag}",
            tipo_agente="VIRUS",
            ciudad_paciente_cero="EGY_001",
        )
        id_partida = creado["partida"]["id_partida"]
        id_jugador = creado["jugador"]["id_jugador"]
        id_enfermedad = creado["enfermedad"]["id_enfermedad"]

        try:
            g0 = registrar_historial_global(id_partida, dia=0, progreso_cura=0, nivel_alerta="NORMAL")
            id_g0 = g0["id_partida_diario_global"]
            self.assertEqual(obtener_historial_global_por_id(id_g0), g0)
            self.assertEqual(obtener_historial_global_por_dia(id_partida, 0), g0)

            with self.assertRaises(UniqueViolation):
                registrar_historial_global(id_partida, dia=0, progreso_cura=1, nivel_alerta="NORMAL")

            registrar_historial_global(id_partida, dia=1, progreso_cura=10, nivel_alerta="VIGILANCIA")
            serie = listar_historial_global_por_partida(id_partida)
            self.assertEqual([r["dia"] for r in serie], [0, 1])

            actualizado = actualizar_historial_global(id_g0, progreso_cura=5, nivel_alerta="VIGILANCIA")
            assert actualizado is not None
            self.assertEqual(actualizado["progreso_cura"], 5)
            self.assertEqual(actualizado["nivel_alerta"], "VIGILANCIA")

            self.assertTrue(eliminar_historial_global(id_g0))
            self.assertIsNone(obtener_historial_global_por_id(id_g0))
        finally:
            eliminar_partida(id_partida, eliminar_dependencias=True)
            eliminar_enfermedad(id_enfermedad)
            eliminar_jugador(id_jugador)

    def test_07_crud_noticia_pais(self) -> None:
        tag = _sufijo()
        creado = iniciar_nueva_partida(
            nombre_jugador=f"test_np_jug_{tag}",
            nombre_enfermedad=f"EGYPT-N-{tag}",
            tipo_agente="BACTERIA",
            ciudad_paciente_cero="EGY_001",
        )
        id_partida = creado["partida"]["id_partida"]
        id_jugador = creado["jugador"]["id_jugador"]
        id_enfermedad = creado["enfermedad"]["id_enfermedad"]

        try:
            n1 = crear_noticia(
                id_partida=id_partida,
                dia=1,
                titulo="Brote detectado en El Cairo",
                descripcion="Autoridades sanitarias reportan primeros casos en EGY_001.",
            )
            id_n1 = n1["id_noticia"]
            self.assertEqual(obtener_noticia_por_id(id_n1), n1)

            lote = crear_noticias_lote(
                id_partida=id_partida,
                dia=2,
                noticias=[
                    {
                        "titulo": "Restricción aérea",
                        "descripcion": "Se reduce el flujo aéreo desde EGY_001 al 30%.",
                    },
                    {
                        "titulo": "Inicio de investigación",
                        "descripcion": "Laboratorios nacionales inician desarrollo de cura.",
                    },
                ],
            )
            self.assertEqual(len(lote), 2)

            todas = listar_noticias_por_partida(id_partida)
            self.assertEqual(len(todas), 3)

            solo_d2 = listar_noticias_por_partida(id_partida, dia=2)
            self.assertEqual(len(solo_d2), 2)

            editada = actualizar_noticia(id_n1, titulo="Brote confirmado en EGY_001")
            assert editada is not None
            self.assertEqual(editada["titulo"], "Brote confirmado en EGY_001")

            self.assertTrue(eliminar_noticia(id_n1))
            self.assertIsNone(obtener_noticia_por_id(id_n1))
        finally:
            eliminar_partida(id_partida, eliminar_dependencias=True)
            eliminar_enfermedad(id_enfermedad)
            eliminar_jugador(id_jugador)

    def test_08_transacciones_avance_dia_y_rollback(self) -> None:
        tag = _sufijo()
        creado = iniciar_nueva_partida(
            nombre_jugador=f"test_tx_jug_{tag}",
            nombre_enfermedad=f"EGYPT-TX-{tag}",
            tipo_agente="VIRUS",
            ciudad_paciente_cero="EGY_001",
        )
        id_partida = creado["partida"]["id_partida"]
        id_jugador = creado["jugador"]["id_jugador"]
        id_enfermedad = creado["enfermedad"]["id_enfermedad"]

        try:
            # 1. Commit atómico del día 1 en las 4 tablas
            dia1 = registrar_avance_dia(
                id_partida=id_partida,
                dia=1,
                puntos_saldo=25,
                nivel_alerta="VIGILANCIA",
                progreso_cura=8,
                registros_ciudades=[
                    {
                        "ciudad_nombre": "EGY_001",
                        "sanos": 999_000,
                        "infectados": 950,
                        "muertos": 50,
                        "puntos_ganados": 25,
                    }
                ],
                noticias=[
                    {
                        "titulo": "Alerta temprana",
                        "descripcion": "Egipto eleva nivel a VIGILANCIA.",
                    }
                ],
            )
            self.assertEqual(dia1["partida"]["dia_actual"], 1)
            self.assertEqual(dia1["historial_global"]["progreso_cura"], 8)
            self.assertEqual(len(dia1["historial_ciudades"]), 1)
            self.assertEqual(len(dia1["noticias"]), 1)

            # 2. Rollback completo cuando falla el lote de ciudades del día 2 (ciudad duplicada)
            with self.assertRaises(UniqueViolation):
                registrar_avance_dia(
                    id_partida=id_partida,
                    dia=2,
                    puntos_saldo=80,
                    nivel_alerta="ALERTA",
                    progreso_cura=20,
                    registros_ciudades=[
                        {
                            "ciudad_nombre": "EGY_001",
                            "sanos": 990_000,
                            "infectados": 9_500,
                            "muertos": 500,
                            "puntos_ganados": 55,
                        },
                        {
                            "ciudad_nombre": "EGY_001",  # Duplicado intencional -> dispara rollback
                            "sanos": 990_000,
                            "infectados": 9_500,
                            "muertos": 500,
                            "puntos_ganados": 55,
                        },
                    ],
                    noticias=[
                        {
                            "titulo": "No debe guardarse",
                            "descripcion": "Esta noticia debe revertirse con la transacción.",
                        }
                    ],
                )

            # Confirmar que NADA del día 2 se persistió
            partida_actual = obtener_partida_por_id(id_partida)
            assert partida_actual is not None
            self.assertEqual(partida_actual["dia_actual"], 1)
            self.assertEqual(partida_actual["puntos"], 25)
            self.assertEqual(partida_actual["nivel_alerta"], "VIGILANCIA")
            self.assertIsNone(obtener_historial_global_por_dia(id_partida, 2))
            self.assertEqual(listar_historial_ciudades_por_dia(id_partida, 2), [])
            self.assertEqual(listar_noticias_por_partida(id_partida, dia=2), [])

            # 3. Verificar rollback en transacción manual multi-repositorio
            nombre_revertido = f"test_rollback_jug_{tag}"
            with self.assertRaises(RuntimeError):
                with transaction() as conn:
                    crear_jugador(nombre_revertido, conn=conn)
                    raise RuntimeError("Fallo simulado para verificar rollback")

            self.assertIsNone(obtener_jugador_por_nombre(nombre_revertido))
        finally:
            eliminar_partida(id_partida, eliminar_dependencias=True)
            eliminar_enfermedad(id_enfermedad)
            eliminar_jugador(id_jugador)


if __name__ == "__main__":
    unittest.main(verbosity=2)
