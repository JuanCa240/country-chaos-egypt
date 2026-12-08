"""Pruebas demostrables de caché Redis (Cache-Aside, TTL, invalidación, benchmark y fallback).

Pensado también para demostración en vivo durante la sustentación.

Ejecución desde la raíz del proyecto:
    python -m feature.persistence.tests.test_redis_cache
"""

from __future__ import annotations

import statistics
import time
import unittest
from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from feature.persistence.postgres.repositories import (
    eliminar_enfermedad,
    eliminar_jugador,
    eliminar_partida,
    iniciar_nueva_partida,
    listar_historial_ciudades_por_dia,
    obtener_historial_ranking,
    registrar_avance_dia,
)
from feature.persistence.redis.connection import (
    check_redis_connection,
    get_redis_client,
    get_safe_redis_client,
)
from feature.persistence.redis.services import (
    CACHE_FAMILIES,
    CACHE_MISS,
    CacheService,
    GameCacheService,
    build_noticias_key,
    build_partida_estado_key,
    build_ranking_key,
    build_resumen_dia_key,
)


class TestRedisCache(unittest.TestCase):
    """Valida e imprime evidencia reproducible del caché Redis integrado con PostgreSQL."""

    def setUp(self) -> None:
        self.tag = uuid4().hex[:8]
        self.redis_client = get_redis_client()
        self.cache = CacheService(client=self.redis_client)
        self.game_cache = GameCacheService(cache=self.cache)
        self.creadas: list[dict[str, int]] = []
        self.claves_extra: list[str] = []

    def tearDown(self) -> None:
        for item in reversed(self.creadas):
            id_partida = item["id_partida"]
            self.game_cache.invalidar_cache_partida_completa(id_partida)
            eliminar_partida(id_partida, eliminar_dependencias=True)
            eliminar_enfermedad(item["id_enfermedad"])
            eliminar_jugador(item["id_jugador"])

        if self.claves_extra:
            self.cache.delete(*self.claves_extra)
        self.game_cache.invalidar_ranking()
        self.redis_client.close()

    def _crear_partida_con_datos(self, num_ciudades: int = 15, dias: int = 3) -> int:
        res = iniciar_nueva_partida(
            nombre_jugador=f"cache_jug_{self.tag}_{len(self.creadas)}",
            nombre_enfermedad=f"EGYPT-C-{self.tag}-{len(self.creadas)}",
            tipo_agente="VIRUS",
            ciudad_paciente_cero="EGY_001",
            estado_inicial="EN_CURSO",
            puntos_iniciales=10,
        )
        id_partida = res["partida"]["id_partida"]
        self.creadas.append(
            {
                "id_partida": id_partida,
                "id_jugador": res["jugador"]["id_jugador"],
                "id_enfermedad": res["enfermedad"]["id_enfermedad"],
            }
        )

        for dia in range(1, dias + 1):
            registros = [
                {
                    "ciudad_nombre": f"EGY_{i:03d}",
                    "sanos": 1_000_000 - (dia * i * 100),
                    "infectados": dia * i * 90,
                    "muertos": dia * i * 10,
                    "puntos_ganados": 5 * dia,
                }
                for i in range(1, num_ciudades + 1)
            ]
            registrar_avance_dia(
                id_partida=id_partida,
                dia=dia,
                puntos_saldo=10 + (dia * 20),
                nivel_alerta="VIGILANCIA" if dia < 3 else "ALERTA",
                progreso_cura=dia * 5,
                registros_ciudades=registros,
                noticias=[
                    {
                        "titulo": f"Reporte día {dia}",
                        "descripcion": f"Actualización epidemiológica del día {dia}.",
                    }
                ],
            )
        return id_partida

    def test_01_conexion_primitivas_y_miss_vs_vacio(self) -> None:
        self.assertTrue(
            check_redis_connection(self.redis_client),
            "Redis no responde. Verifica que 'docker compose up -d' esté activo.",
        )
        self.assertIsNotNone(get_safe_redis_client(self.redis_client))

        # Validar convención de claves en minúsculas separadas por ':' y políticas de caché (etapa 07)
        claves_muestra = [
            build_ranking_key(),
            build_ranking_key("VIRUS", ["VICTORIA", "EN_CURSO"], limit=10, offset=0),
            build_partida_estado_key(4),
            build_resumen_dia_key(4, 12),
            build_noticias_key(4),
            build_noticias_key(4, dia=5),
        ]
        for clave in claves_muestra:
            self.assertEqual(clave, clave.lower())
            self.assertIn(":", clave)
            self.assertNotIn(" ", clave)
        self.assertEqual(
            set(CACHE_FAMILIES.keys()),
            {"ranking_partidas", "partida_estado", "partida_resumen_dia", "partida_noticias"},
        )

        k_ausente = f"test:ausente:{self.tag}"
        k_lista_vacia = f"test:lista_vacia:{self.tag}"
        k_dict_vacio = f"test:dict_vacio:{self.tag}"
        k_generico = f"test:generico:{self.tag}"
        self.claves_extra.extend([k_ausente, k_lista_vacia, k_dict_vacio, k_generico])

        # Clave ausente -> CACHE_MISS
        self.assertIs(self.cache.get(k_ausente), CACHE_MISS)
        self.assertEqual(self.cache.ttl(k_ausente), -2)

        # Valores vacíos válidos ([] y {}) -> HIT explícito, nunca confundidos con CACHE_MISS
        self.assertTrue(self.cache.set(k_lista_vacia, [], ttl_seconds=30))
        self.assertTrue(self.cache.set(k_dict_vacio, {}, ttl_seconds=30))

        val_lista = self.cache.get(k_lista_vacia)
        val_dict = self.cache.get(k_dict_vacio)
        self.assertIsNot(val_lista, CACHE_MISS)
        self.assertIsNot(val_dict, CACHE_MISS)
        self.assertEqual(val_lista, [])
        self.assertEqual(val_dict, {})

        # Serialización JSON con datos genéricos (incluyendo datetime y Decimal)
        payload_generico = {
            "id_ciudad": "EGY_001",
            "fecha": datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc),
            "tasa": Decimal("0.75"),
            "etiquetas": ["cairo", "puerto"],
        }
        self.assertTrue(self.cache.set(k_generico, payload_generico, ttl_seconds=30))
        leido_generico = self.cache.get(k_generico)
        self.assertEqual(leido_generico["id_ciudad"], "EGY_001")
        self.assertEqual(leido_generico["fecha"], "2026-12-08T12:00:00+00:00")
        self.assertEqual(leido_generico["tasa"], 0.75)
        self.assertEqual(leido_generico["etiquetas"], ["cairo", "puerto"])

        ttl_restante = self.cache.ttl(k_lista_vacia)
        self.assertIsNotNone(ttl_restante)
        assert ttl_restante is not None
        self.assertGreater(ttl_restante, 0)
        self.assertLessEqual(ttl_restante, 30)

        # DEL elimina las claves
        eliminadas = self.cache.delete(k_lista_vacia, k_dict_vacio, k_generico)
        self.assertEqual(eliminadas, 3)
        self.assertIs(self.cache.get(k_lista_vacia), CACHE_MISS)
        self.assertIs(self.cache.get(k_dict_vacio), CACHE_MISS)
        self.assertIs(self.cache.get(k_generico), CACHE_MISS)

    def test_02_miss_vs_hit_vacio_cacheado_y_benchmark(self) -> None:
        id_partida = self._crear_partida_con_datos(num_ciudades=15, dias=3)
        self.game_cache.invalidar_cache_partida_completa(id_partida)
        self.cache.stats.reset()

        # 1) Detalle de partida: MISS -> HIT
        det_miss, meta_det_miss = self.game_cache.obtener_detalle_partida_con_meta(id_partida)
        det_hit, meta_det_hit = self.game_cache.obtener_detalle_partida_con_meta(id_partida)
        self.assertFalse(meta_det_miss["hit"])
        self.assertEqual(meta_det_miss["source"], "postgres")
        self.assertTrue(meta_det_hit["hit"])
        self.assertEqual(meta_det_hit["source"], "redis")
        self.assertEqual(det_miss, det_hit)
        self.assertEqual(meta_det_hit["key"], build_partida_estado_key(id_partida))

        # 2) Totales nacionales por día: MISS -> HIT
        tot_miss, meta_tot_miss = self.game_cache.obtener_totales_nacionales_dia_con_meta(id_partida, 3)
        tot_hit, meta_tot_hit = self.game_cache.obtener_totales_nacionales_dia_con_meta(id_partida, 3)
        self.assertFalse(meta_tot_miss["hit"])
        self.assertTrue(meta_tot_hit["hit"])
        self.assertEqual(tot_miss, tot_hit)
        self.assertEqual(tot_hit["ciudades_registradas"], 15)
        self.assertEqual(meta_tot_hit["key"], build_resumen_dia_key(id_partida, 3))

        # 3) Resultado vacío válido ([]): día sin noticias debe cachearse como HIT
        not_miss, meta_not_miss = self.game_cache.listar_noticias_partida_con_meta(id_partida, dia=99)
        not_hit, meta_not_hit = self.game_cache.listar_noticias_partida_con_meta(id_partida, dia=99)
        self.assertEqual(not_miss, [])
        self.assertEqual(not_hit, [])
        self.assertFalse(meta_not_miss["hit"])
        self.assertTrue(meta_not_hit["hit"])
        self.assertEqual(meta_not_hit["key"], build_noticias_key(id_partida, dia=99))

        # 4) Benchmark reproducible: Ranking directo en PostgreSQL vs Cache-Aside en Redis
        iteraciones = 15
        tiempos_pg_ms: list[float] = []
        for _ in range(iteraciones):
            t0 = time.perf_counter()
            obtener_historial_ranking(tipo_agente="VIRUS", estado_partida="EN_CURSO")
            tiempos_pg_ms.append((time.perf_counter() - t0) * 1000.0)

        self.game_cache.invalidar_ranking()
        self.cache.stats.reset()

        ranking_miss, meta_rk_miss = self.game_cache.obtener_historial_ranking_con_meta(
            tipo_agente="VIRUS", estado_partida="EN_CURSO"
        )
        self.assertFalse(meta_rk_miss["hit"])
        self.assertEqual(meta_rk_miss["key"], build_ranking_key("VIRUS", "EN_CURSO"))
        self.assertEqual(self.cache.stats.db_queries, 1)

        tiempos_redis_ms: list[float] = []
        for _ in range(iteraciones):
            ranking_hit, meta_rk_hit = self.game_cache.obtener_historial_ranking_con_meta(
                tipo_agente="VIRUS", estado_partida="EN_CURSO"
            )
            self.assertTrue(meta_rk_hit["hit"])
            self.assertEqual(ranking_hit, ranking_miss)
            tiempos_redis_ms.append(meta_rk_hit["elapsed_ms"])

        # En 15 lecturas cacheadas, solo 1 consulta llegó a PostgreSQL (el MISS inicial)
        self.assertEqual(self.cache.stats.db_queries, 1)
        self.assertEqual(self.cache.stats.hits, iteraciones)
        self.assertEqual(self.cache.stats.misses, 1)

        prom_pg = statistics.mean(tiempos_pg_ms)
        prom_redis = statistics.mean(tiempos_redis_ms)
        aceleracion = prom_pg / prom_redis if prom_redis > 0 else 0.0

        print("\n" + "=" * 72)
        print("EVIDENCIA BENCHMARK CACHE-ASIDE (RANKING POSTGRESQL vs REDIS)")
        print("=" * 72)
        print(f"Clave Redis          : {meta_rk_miss['key']}")
        print(f"1ra lectura (MISS)   : {meta_rk_miss['elapsed_ms']:.3f} ms  (origen: PostgreSQL)")
        print(f"Sin caché ({iteraciones}x PG)   : {prom_pg:.3f} ms promedio  (consultas a PostgreSQL: {iteraciones})")
        print(f"Con caché ({iteraciones}x HIT)  : {prom_redis:.3f} ms promedio  (consultas a PostgreSQL: {self.cache.stats.db_queries})")
        print(f"Aceleración estimada : {aceleracion:.2f}x más rápido con Redis")
        print("=" * 72)

    def test_03_expiracion_por_ttl(self) -> None:
        id_partida = self._crear_partida_con_datos(num_ciudades=3, dias=1)
        self.game_cache.invalidar_cache_partida_completa(id_partida)
        self.cache.stats.reset()

        key_estado = build_partida_estado_key(id_partida)

        # Guardar con TTL corto de 2 segundos
        _, meta1 = self.game_cache.obtener_detalle_partida_con_meta(id_partida, ttl_seconds=2)
        self.assertFalse(meta1["hit"])
        ttl_inicial = self.cache.ttl(key_estado)
        self.assertIsNotNone(ttl_inicial)
        assert ttl_inicial is not None
        self.assertGreater(ttl_inicial, 0)

        # Antes de expirar -> HIT
        _, meta2 = self.game_cache.obtener_detalle_partida_con_meta(id_partida, ttl_seconds=2)
        self.assertTrue(meta2["hit"])
        self.assertEqual(self.cache.stats.db_queries, 1)

        # Esperar expiración natural del TTL
        time.sleep(2.3)
        self.assertEqual(self.cache.ttl(key_estado), -2)

        # Tras expirar -> MISS y recarga desde PostgreSQL
        _, meta3 = self.game_cache.obtener_detalle_partida_con_meta(id_partida, ttl_seconds=2)
        self.assertFalse(meta3["hit"])
        self.assertEqual(meta3["source"], "postgres")
        self.assertEqual(self.cache.stats.db_queries, 2)

        print(
            f"\n[TTL] Expiración verificada en '{key_estado}': "
            f"MISS ({meta1['elapsed_ms']:.2f} ms) -> HIT ({meta2['elapsed_ms']:.2f} ms) "
            f"-> expiración (2s) -> MISS ({meta3['elapsed_ms']:.2f} ms)"
        )

    def test_04_invalidacion_tras_escrituras(self) -> None:
        id_partida = self._crear_partida_con_datos(num_ciudades=2, dias=1)
        self.game_cache.invalidar_cache_partida_completa(id_partida)

        # Poblar caché y confirmar HIT en estado, resumen_dia, noticias y ranking
        det_antes, _ = self.game_cache.obtener_detalle_partida_con_meta(id_partida)
        _, meta_det_hit = self.game_cache.obtener_detalle_partida_con_meta(id_partida)
        self.assertTrue(meta_det_hit["hit"])
        assert det_antes is not None
        puntos_iniciales = det_antes["puntos"]

        rk_antes, _ = self.game_cache.obtener_historial_ranking_con_meta(tipo_agente="VIRUS")
        _, meta_rk_hit = self.game_cache.obtener_historial_ranking_con_meta(tipo_agente="VIRUS")
        self.assertTrue(meta_rk_hit["hit"])
        puntos_totales_antes = next(r["puntos_totales"] for r in rk_antes if r["id_partida"] == id_partida)

        not_antes, _ = self.game_cache.listar_noticias_partida_con_meta(id_partida)
        _, meta_not_hit = self.game_cache.listar_noticias_partida_con_meta(id_partida)
        self.assertTrue(meta_not_hit["hit"])

        # Poblar caché de totales diarios para día 2 (aún sin registros -> 0 ciudades) y confirmar HIT
        tot_d2_antes, meta_tot_d2_miss = self.game_cache.obtener_totales_nacionales_dia_con_meta(id_partida, 2)
        _, meta_tot_d2_hit = self.game_cache.obtener_totales_nacionales_dia_con_meta(id_partida, 2)
        self.assertFalse(meta_tot_d2_miss["hit"])
        self.assertTrue(meta_tot_d2_hit["hit"])
        self.assertEqual(tot_d2_antes["ciudades_registradas"], 0)

        # 1) Actualizar puntos -> invalida partida:<id>:estado
        self.game_cache.actualizar_puntos_partida_con_invalidacion(id_partida, puntos_iniciales + 50)
        det_post_puntos, meta_post_puntos = self.game_cache.obtener_detalle_partida_con_meta(id_partida)
        self.assertFalse(meta_post_puntos["hit"])
        assert det_post_puntos is not None
        self.assertEqual(det_post_puntos["puntos"], puntos_iniciales + 50)

        # 2) Crear noticia -> invalida partida:<id>:noticias:*
        self.game_cache.crear_noticia_con_invalidacion(
            id_partida=id_partida,
            dia=1,
            titulo="Cierre de aeropuertos",
            descripcion="Se restringen vuelos internacionales en EGY_001.",
        )
        not_despues, meta_not_post = self.game_cache.listar_noticias_partida_con_meta(id_partida)
        self.assertFalse(meta_not_post["hit"])
        self.assertEqual(len(not_despues), len(not_antes) + 1)

        # 3) Avanzar día -> invalida estado, resumen_dia (totales diarios), noticias y ranking
        self.game_cache.registrar_avance_dia_con_invalidacion(
            id_partida=id_partida,
            dia=2,
            puntos_saldo=puntos_iniciales + 150,
            nivel_alerta="ALERTA",
            progreso_cura=25,
            registros_ciudades=[
                {"ciudad_nombre": "EGY_001", "sanos": 900_000, "infectados": 90_000, "muertos": 10_000, "puntos_ganados": 60},
                {"ciudad_nombre": "EGY_002", "sanos": 950_000, "infectados": 45_000, "muertos": 5_000, "puntos_ganados": 40},
            ],
            noticias=[{"titulo": "Emergencia sanitaria", "descripcion": "Día 2 crítico."}],
        )
        # Verificar invalidación explícita de totales diarios (día 2)
        tot_d2_despues, meta_tot_d2_post = self.game_cache.obtener_totales_nacionales_dia_con_meta(id_partida, 2)
        self.assertFalse(meta_tot_d2_post["hit"])
        self.assertEqual(tot_d2_despues["ciudades_registradas"], 2)
        self.assertEqual(tot_d2_despues["infectados"], 135_000)
        self.assertEqual(tot_d2_despues["puntos_ganados"], 100)

        # Verificar invalidación explícita de ranking
        rk_despues, meta_rk_post = self.game_cache.obtener_historial_ranking_con_meta(tipo_agente="VIRUS")
        self.assertFalse(meta_rk_post["hit"])
        puntos_totales_despues = next(r["puntos_totales"] for r in rk_despues if r["id_partida"] == id_partida)
        self.assertEqual(puntos_totales_despues, puntos_totales_antes + 100)

        # 4) Actualizar un registro diario de ciudad -> invalida resumen_dia y ranking
        _, meta_tot_d2_hit2 = self.game_cache.obtener_totales_nacionales_dia_con_meta(id_partida, 2)
        self.assertTrue(meta_tot_d2_hit2["hit"])
        filas_dia_2 = listar_historial_ciudades_por_dia(id_partida, 2)
        primera_ciudad = filas_dia_2[0]
        self.game_cache.actualizar_historial_ciudad_con_invalidacion(
            id_historial_diario_ciudad=int(primera_ciudad["id_historial_diario_ciudad"]),
            sanos=880_000,
            infectados=110_000,
            muertos=10_000,
            puntos_ganados=85,
        )
        tot_d2_editado, meta_tot_d2_editado = self.game_cache.obtener_totales_nacionales_dia_con_meta(id_partida, 2)
        self.assertFalse(meta_tot_d2_editado["hit"])
        self.assertEqual(tot_d2_editado["puntos_ganados"], 125)
        rk_editado, meta_rk_editado = self.game_cache.obtener_historial_ranking_con_meta(tipo_agente="VIRUS")
        self.assertFalse(meta_rk_editado["hit"])
        puntos_totales_editado = next(r["puntos_totales"] for r in rk_editado if r["id_partida"] == id_partida)
        self.assertEqual(puntos_totales_editado, puntos_totales_antes + 125)

        # 5) Finalizar partida -> invalida estado y ranking
        self.game_cache.finalizar_partida_con_invalidacion(id_partida, "VICTORIA")
        det_final, meta_det_final = self.game_cache.obtener_detalle_partida_con_meta(id_partida)
        self.assertFalse(meta_det_final["hit"])
        assert det_final is not None
        self.assertEqual(det_final["estado_partida"], "VICTORIA")
        self.assertIsNotNone(det_final["fecha_fin"])

        rk_final, meta_rk_final = self.game_cache.obtener_historial_ranking_con_meta(estado_partida="VICTORIA")
        self.assertFalse(meta_rk_final["hit"])
        self.assertTrue(any(r["id_partida"] == id_partida for r in rk_final))

        print(
            f"\n[INVALIDACIÓN] Verificada en estado, totales diarios (0 -> 2 ciudades, 100 -> 125 pts), "
            f"noticias, ranking ({puntos_totales_antes} -> {puntos_totales_editado} pts) y cierre (VICTORIA)."
        )

    def test_05_tolerancia_a_fallos_redis_caido(self) -> None:
        id_partida = self._crear_partida_con_datos(num_ciudades=2, dias=1)

        # Simular Redis caído apuntando a un puerto inactivo con timeout corto
        redis_caido = get_redis_client(
            host="127.0.0.1",
            port=6399,
            socket_timeout=0.3,
            socket_connect_timeout=0.3,
        )
        try:
            self.assertFalse(check_redis_connection(redis_caido))
            self.assertIsNone(get_safe_redis_client(redis_caido))
            cache_resiliente = CacheService(client=redis_caido)
            game_cache_resiliente = GameCacheService(cache=cache_resiliente)

            # Todas las lecturas deben continuar sin error consultando PostgreSQL
            detalle, meta_det = game_cache_resiliente.obtener_detalle_partida_con_meta(id_partida)
            self.assertIsNotNone(detalle)
            self.assertFalse(meta_det["hit"])
            self.assertTrue(meta_det["fallback"])
            self.assertEqual(meta_det["source"], "postgres_fallback")

            totales, meta_tot = game_cache_resiliente.obtener_totales_nacionales_dia_con_meta(id_partida, 1)
            self.assertEqual(totales["ciudades_registradas"], 2)
            self.assertEqual(meta_tot["source"], "postgres_fallback")

            ranking, meta_rk = game_cache_resiliente.obtener_historial_ranking_con_meta(tipo_agente="VIRUS")
            self.assertTrue(any(r["id_partida"] == id_partida for r in ranking))
            self.assertEqual(meta_rk["source"], "postgres_fallback")

            # Escritura con invalidación tampoco debe fallar aunque Redis no responda
            actualizada = game_cache_resiliente.actualizar_puntos_partida_con_invalidacion(id_partida, 77)
            self.assertIsNotNone(actualizada)
            assert actualizada is not None
            self.assertEqual(actualizada["puntos"], 77)

            self.assertGreaterEqual(cache_resiliente.stats.errors, 4)
            self.assertEqual(cache_resiliente.stats.db_queries, 3)

            print(
                f"\n[FALLBACK] Redis caído manejado sin interrupciones: "
                f"errores capturados={cache_resiliente.stats.errors}, "
                f"consultas atendidas por PostgreSQL={cache_resiliente.stats.db_queries}."
            )
        finally:
            redis_caido.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
