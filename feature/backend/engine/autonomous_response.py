"""Sistema de respuesta autonoma, gradual y adaptativa de Egipto."""

from __future__ import annotations

import random
from typing import Any

# Orden progresivo de los niveles de alerta del pais.
ORDEN_ALERTA: tuple[str, ...] = ("NORMAL", "VIGILANCIA", "ALERTA", "EMERGENCIA")

# Tipos de ruta priorizados para reduccion de flujo segun cada agente.
PRIORIDAD_RUTAS_POR_AGENTE: dict[str, tuple[str, ...]] = {
    "VIRUS": ("AEREO", "CARRETERA", "MARITIMO", "FLUVIAL"),
    "BACTERIA": ("FLUVIAL", "CARRETERA", "MARITIMO", "AEREO"),
    "HONGO": ("CARRETERA", "MARITIMO", "FLUVIAL", "AEREO"),
    "PARASITO": ("FLUVIAL", "MARITIMO", "CARRETERA", "AEREO"),
}

# Nombres legibles para redactar comunicados del pais.
NOMBRE_TIPO_RUTA: dict[str, str] = {
    "AEREO": "vuelos internos",
    "CARRETERA": "corredores terrestres",
    "FLUVIAL": "rutas fluviales del Nilo",
    "MARITIMO": "conexiones marítimas",
}


def calcular_estado_ruta(flujo: float, flujo_base: float) -> str:
    """Clasifica una ruta como ABIERTA, RESTRINGIDA o CASI_CERRADA segun su flujo."""
    if flujo <= 0.15:
        return "CASI_CERRADA"
    if flujo < flujo_base * 0.85:
        return "RESTRINGIDA"
    return "ABIERTA"


def evaluar_respuesta_pais(
    *,
    dia: int,
    tipo_agente: str,
    nivel_alerta_actual: str,
    progreso_cura_actual: int,
    poblacion_total: int,
    sanos_total: int,
    infectados_total: int,
    muertos_total: int,
    ciudades_infectadas: int,
    capacidad_hospitalaria_media: float,
    sigilo_efectivo: float,
    freno_cura_mutaciones: float,
    velocidad_cura_factor: float,
    rutas: list[dict[str, Any]],
    ciudades_estado: dict[str, dict[str, Any]],
    rng: random.Random,
) -> dict[str, Any]:
    """Calcula decisiones autonomas del pais para el dia actual.

    Retorna el nuevo nivel de alerta, el nuevo progreso de cura,
    las rutas modificadas y las noticias generadas.
    """
    noticias: list[dict[str, str]] = []
    rutas_modificadas: list[dict[str, Any]] = []

    if poblacion_total <= 0:
        return {
            "nivel_alerta": nivel_alerta_actual,
            "progreso_cura": progreso_cura_actual,
            "rutas_modificadas": [],
            "noticias": [],
        }

    # Visibilidad epidemiologica ponderada por infectados, fallecidos y sigilo del agente.
    tasa_infectados = infectados_total / poblacion_total
    tasa_muertos = muertos_total / poblacion_total
    factor_deteccion = max(0.30, 1.15 - min(0.80, max(0.0, sigilo_efectivo)))
    visibilidad = (tasa_infectados * 1.5 + tasa_muertos * 7.0 + ciudades_infectadas * 0.008) * factor_deteccion
    muertos_visibles = muertos_total * factor_deteccion
    ciudades_visibles = ciudades_infectadas * factor_deteccion

    # Determinacion progresiva del nivel de alerta del pais.
    nivel_nuevo = nivel_alerta_actual
    indice_actual = ORDEN_ALERTA.index(nivel_alerta_actual)

    if indice_actual == 0 and (visibilidad >= 0.016 or muertos_visibles >= 450 or ciudades_visibles >= 3.0):
        nivel_nuevo = "VIGILANCIA"
        noticias.append(
            {
                "titulo": "Alerta epidemiológica inicial",
                "descripcion": (
                    "El Ministerio de Salud de Egipto detecta un patrón inusual de contagios "
                    "y activa el monitoreo sanitario nacional."
                ),
            }
        )
    elif indice_actual <= 1 and (visibilidad >= 0.068 or muertos_visibles >= 7_000 or ciudades_visibles >= 6.0):
        nivel_nuevo = "ALERTA"
        noticias.append(
            {
                "titulo": "Estado de alerta sanitaria nacional",
                "descripcion": (
                    "Las autoridades confirman propagación activa en varias gobernaciones y "
                    "ordenan controles progresivos en el transporte."
                ),
            }
        )
    elif indice_actual <= 2 and (visibilidad >= 0.17 or muertos_visibles >= 65_000 or ciudades_visibles >= 9.0):
        nivel_nuevo = "EMERGENCIA"
        noticias.append(
            {
                "titulo": "Emergencia sanitaria en todo Egipto",
                "descripcion": (
                    "El gobierno declara emergencia nacional, refuerza hospitales y asigna "
                    "fondos extraordinarios para acelerar la cura."
                ),
            }
        )

    indice_nuevo = ORDEN_ALERTA.index(nivel_nuevo)

    # Presion economica calculada segun proporcion de flujo restringido en el pais.
    flujo_base_total = sum(float(r["flujo_base"]) for r in rutas) or 1.0
    flujo_actual_total = sum(float(r["flujo"]) for r in rutas)
    indice_restriccion = 1.0 - (flujo_actual_total / flujo_base_total)

    # Reduccion gradual de flujo en rutas conectadas a ciudades con brotes activos.
    if indice_nuevo >= 1:
        prioridades = PRIORIDAD_RUTAS_POR_AGENTE.get(tipo_agente, ("CARRETERA", "AEREO", "FLUVIAL", "MARITIMO"))
        tipo_objetivo = prioridades[0] if indice_nuevo == 1 else prioridades[min(indice_nuevo - 1, len(prioridades) - 1)]

        candidatas = []
        for ruta in rutas:
            origen_inf = ciudades_estado.get(ruta["origen"], {}).get("infectados", 0)
            destino_inf = ciudades_estado.get(ruta["destino"], {}).get("infectados", 0)
            if (origen_inf > 0 or destino_inf > 0) and ruta["flujo"] > 0.05:
                candidatas.append(ruta)

        preferidas = [r for r in candidatas if r["tipo"] == tipo_objetivo]
        grupo = preferidas if preferidas else candidatas

        prob_medida = {1: 0.30, 2: 0.55, 3: 0.78}.get(indice_nuevo, 0.0)
        if grupo and rng.random() < prob_medida:
            cantidad = 1 if indice_nuevo == 1 else min(2, len(grupo))
            seleccionadas = rng.sample(grupo, k=cantidad)
            reduccion = {1: 0.20, 2: 0.30, 3: 0.40}[indice_nuevo]

            for ruta in seleccionadas:
                flujo_minimo = 0.05 if ruta["tipo"] == "AEREO" else 0.12
                flujo_nuevo = max(
                    flujo_minimo,
                    round(float(ruta["flujo"]) - float(ruta["flujo_base"]) * reduccion, 3),
                )
                if flujo_nuevo <= 0.15 and indice_nuevo < 3:
                    flujo_nuevo = 0.18
                estado_nuevo = calcular_estado_ruta(flujo_nuevo, float(ruta["flujo_base"]))
                if flujo_nuevo != ruta["flujo"] or estado_nuevo != ruta["estado"]:
                    ruta["flujo"] = flujo_nuevo
                    ruta["estado"] = estado_nuevo
                    rutas_modificadas.append(dict(ruta))

            if rutas_modificadas:
                tipo_texto = NOMBRE_TIPO_RUTA.get(rutas_modificadas[0]["tipo"], "rutas nacionales")
                noticias.append(
                    {
                        "titulo": f"Control gradual en {tipo_texto}",
                        "descripcion": (
                            f"Egipto reduce el flujo en {len(rutas_modificadas)} corredor(es) para "
                            f"frenar el avance del agente {tipo_agente.lower()}."
                        ),
                    }
                )

    # Reapertura parcial por presion economica si muchas rutas llevan tiempo limitadas.
    if indice_restriccion >= 0.35 and rng.random() < 0.28:
        restringidas = [
            r
            for r in rutas
            if r["estado"] in ("RESTRINGIDA", "CASI_CERRADA", "CERRADA")
            and r["tipo"] in ("CARRETERA", "MARITIMO")
        ]
        if restringidas:
            ruta = rng.choice(restringidas)
            flujo_nuevo = min(float(ruta["flujo_base"]), round(float(ruta["flujo"]) + float(ruta["flujo_base"]) * 0.25, 3))
            estado_nuevo = calcular_estado_ruta(flujo_nuevo, float(ruta["flujo_base"]))
            ruta["flujo"] = flujo_nuevo
            ruta["estado"] = estado_nuevo
            rutas_modificadas.append(dict(ruta))
            noticias.append(
                {
                    "titulo": "Reapertura parcial por presión económica",
                    "descripcion": (
                        "Para evitar desabastecimiento y tensión social, el país reactiva parcialmente "
                        f"el corredor {ruta['id_ruta']} bajo controles sanitarios."
                    ),
                }
            )

    # Avance de la investigacion de la cura segun alerta, hospitales vivos y mutaciones.
    progreso_nuevo = progreso_cura_actual
    if indice_nuevo >= 1 and sanos_total + infectados_total > 0:
        base_cura = {1: 0.9, 2: 2.0, 3: 3.2}[indice_nuevo]
        factor_supervivencia = max(0.28, (sanos_total + infectados_total * 0.4) / poblacion_total)
        factor_hospitales = max(0.45, capacidad_hospitalaria_media / 65.0)
        factor_freno = max(0.25, 1.0 - freno_cura_mutaciones)
        variacion_azar = rng.uniform(0.75, 1.30)

        incremento_float = base_cura * factor_supervivencia * factor_hospitales * velocidad_cura_factor * factor_freno * variacion_azar
        incremento = int(incremento_float)
        if rng.random() < (incremento_float - incremento):
            incremento += 1

        progreso_nuevo = min(100, progreso_cura_actual + incremento)

        # Hitos de avance cientifico comunicados en el feed de noticias.
        for hito in (25, 50, 75, 95):
            if progreso_cura_actual < hito <= progreso_nuevo:
                noticias.append(
                    {
                        "titulo": f"Investigación de la cura alcanza {hito}%",
                        "descripcion": (
                            f"Los centros médicos en El Cairo y Alejandría reportan un avance "
                            f"del {progreso_nuevo}% en el desarrollo de la cura en el día {dia}."
                        ),
                    }
                )

    return {
        "nivel_alerta": nivel_nuevo,
        "progreso_cura": progreso_nuevo,
        "rutas_modificadas": rutas_modificadas,
        "noticias": noticias,
    }
