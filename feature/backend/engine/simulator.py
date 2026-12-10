"""Motor de simulacion diaria por turnos para Country Chaos: Egypt."""

from __future__ import annotations

import math
import random
from typing import Any

from feature.backend.engine.autonomous_response import evaluar_respuesta_pais


def _bonos_mutaciones(mutaciones_adquiridas: list[dict[str, Any]]) -> dict[str, float]:
    """Suma los efectos acumulados de todas las mutaciones adquiridas."""
    totales = {
        "infeccion": 0.0,
        "resistencia": 0.0,
        "letalidad": 0.0,
        "sigilo": 0.0,
        "freno_cura": 0.0,
    }
    for mut in mutaciones_adquiridas:
        totales["infeccion"] += float(mut.get("bono_infeccion", 0.0))
        totales["resistencia"] += float(mut.get("bono_resistencia", 0.0))
        totales["letalidad"] += float(mut.get("bono_letalidad", 0.0))
        totales["sigilo"] += float(mut.get("bono_sigilo", 0.0))
        totales["freno_cura"] += float(mut.get("freno_cura", 0.0))
    return totales


# Nombres legibles en espanol para redactar noticias de propagacion por tipo de ruta.
_NOMBRE_RUTA_NOTICIA: dict[str, str] = {
    "CARRETERA": "una carretera",
    "FLUVIAL": "una ruta fluvial del Nilo",
    "AEREO": "una ruta aérea",
    "MARITIMO": "una ruta marítima",
}


def _redondeo_estocastico(valor: float, generador: random.Random) -> int:
    """Convierte un valor esperado continuo a entero respetando su parte fraccionaria."""
    if valor <= 0:
        return 0
    entero = int(valor)
    return entero + (1 if generador.random() < (valor - entero) else 0)


def _factor_entorno_ciudad(ciudad_meta: dict[str, Any], tipo_agente: str, resistencia: float) -> float:
    """Ajusta el contagio local segun densidad, higiene, agua, humedad, clima y altitud."""
    densidad = float(ciudad_meta.get("densidad", 50)) / 100.0
    higiene = float(ciudad_meta.get("higiene", 50)) / 100.0
    agua = float(ciudad_meta.get("agua", 50)) / 100.0
    humedad = float(ciudad_meta.get("humedad", 45)) / 100.0
    altitud_m = float(ciudad_meta.get("altitud_m", 20))
    clima = str(ciudad_meta.get("clima", "")).lower()

    factor_altitud = min(1.0, max(0.0, altitud_m / 90.0))
    es_calido = any(tok in clima for tok in ("cálido", "calido", "árido", "arido", "desértico", "desertico"))
    es_humedo = any(tok in clima for tok in ("húmedo", "humedo", "costero"))
    es_desertico = any(tok in clima for tok in ("desértico", "desertico", "muy cálido", "muy calido"))

    # Cada agente responde distinto a las condiciones sanitarias, climaticas y de altitud.
    if tipo_agente == "VIRUS":
        ajuste_clima = 0.08 if ("templado" in clima or "costero" in clima) else (-0.08 if es_desertico else 0.0)
        factor = 0.72 + densidad * 0.80 - higiene * 0.22 + ajuste_clima - factor_altitud * 0.05
    elif tipo_agente == "BACTERIA":
        ajuste_clima = 0.08 if es_calido else 0.0
        factor = 0.74 + (1.0 - higiene) * 0.50 + (1.0 - agua) * 0.45 + ajuste_clima
    elif tipo_agente == "HONGO":
        # El hongo prospera con mayor humedad y calor; el desierto seco lo penaliza.
        ajuste_clima = (0.10 if es_humedo else 0.0) - (0.14 if es_desertico else 0.0)
        factor = 0.66 + humedad * 0.58 + densidad * 0.22 + ajuste_clima
    else:  # PARASITO
        # El parasito depende de climas calidos, humedad/agua y baja altitud para sus vectores.
        ajuste_clima = 0.08 if es_calido else 0.0
        factor = 0.72 + (1.0 - agua) * 0.40 + humedad * 0.42 + ajuste_clima - factor_altitud * 0.24

    # La resistencia atenua penalizaciones ambientales.
    return max(0.35, factor * (0.85 + min(0.85, resistencia * 0.48)))


def simular_dia(
    *,
    dia_siguiente: int,
    agente: dict[str, Any],
    mutaciones_adquiridas: list[dict[str, Any]],
    ciudades_catalogo: list[dict[str, Any]],
    estados_ciudades_previo: dict[str, dict[str, int]],
    rutas_partida: list[dict[str, Any]],
    puntos_actuales: int,
    nivel_alerta_actual: str,
    progreso_cura_actual: int,
    rng: random.Random | None = None,
) -> dict[str, Any]:
    """Ejecuta un turno completo de propagacion, mortalidad y respuesta del pais."""
    generador = rng if rng is not None else random.Random()
    tipo_agente = str(agente["tipo_agente"])
    bonos = _bonos_mutaciones(mutaciones_adquiridas)

    infectividad = float(agente["infectividad_base"]) + bonos["infeccion"]
    resistencia = float(agente["resistencia_base"]) + bonos["resistencia"]
    letalidad = float(agente["letalidad_base"]) + bonos["letalidad"]
    sigilo = float(agente["sigilo_base"]) + bonos["sigilo"]
    afinidad_rutas: dict[str, float] = agente.get("afinidad_rutas", {})

    catalogo_por_id = {c["id"]: c for c in ciudades_catalogo}
    nuevos_estados: dict[str, dict[str, int]] = {}
    contagios_nuevos: list[dict[str, Any]] = []
    noticias: list[dict[str, str]] = []

    # Paso 1: Contagio interno y mortalidad en cada ciudad ya afectada.
    for ciudad_id, meta in catalogo_por_id.items():
        previo = estados_ciudades_previo[ciudad_id]
        sanos = int(previo["sanos"])
        infectados = int(previo["infectados"])
        muertos = int(previo["muertos"])
        poblacion = sanos + infectados + muertos
        puntos_ciudad = 0

        if infectados > 0 and poblacion > 0:
            factor_entorno = _factor_entorno_ciudad(meta, tipo_agente, resistencia)
            proporcion_sanos = sanos / poblacion
            ruido = generador.uniform(0.85, 1.18)

            # Crecimiento logistico diario acotado por la poblacion sana restante.
            esperados_contagio = infectados * infectividad * factor_entorno * (0.25 + 0.75 * proporcion_sanos) * ruido
            if sanos > 0 and esperados_contagio > 0:
                nuevos_infectados = min(sanos, _redondeo_estocastico(esperados_contagio, generador))
            else:
                nuevos_infectados = 0

            # Mortalidad modulada por la capacidad hospitalaria de la ciudad.
            hospitales = float(meta.get("hospitales", 50)) / 100.0
            factor_hospital = max(0.45, 1.25 - hospitales * 0.65)
            esperados_muertos = (infectados + nuevos_infectados * 0.25) * letalidad * factor_hospital * generador.uniform(0.80, 1.20)
            nuevos_muertos = min(infectados + nuevos_infectados, _redondeo_estocastico(esperados_muertos, generador))

            # Asegura cierre limpio cuando quedan pocos infectados y ya no hay sanos.
            if sanos - nuevos_infectados == 0 and (infectados + nuevos_infectados) <= 50 and letalidad >= 0.01:
                nuevos_muertos = infectados + nuevos_infectados

            sanos -= nuevos_infectados
            infectados = infectados + nuevos_infectados - nuevos_muertos
            muertos += nuevos_muertos

            # Puntos ganados segun fallecimientos del dia (escala controlada para mantener decisiones).
            if nuevos_muertos >= 8:
                puntos_ciudad += max(1, int(math.log10(nuevos_muertos + 9) * 0.90))
            elif nuevos_muertos > 0 and generador.random() < (nuevos_muertos / 8.0):
                puntos_ciudad += 1

        nuevos_estados[ciudad_id] = {
            "ciudad_nombre": ciudad_id,
            "sanos": sanos,
            "infectados": infectados,
            "muertos": muertos,
            "puntos_ganados": puntos_ciudad,
        }

    # Paso 2: Propagacion entre ciudades a traves de las rutas activas.
    rutas_copia = [dict(r) for r in rutas_partida]
    for ruta in rutas_copia:
        flujo = float(ruta["flujo"])
        if flujo <= 0.02 or ruta["estado"] == "CERRADA":
            continue

        afinidad = float(afinidad_rutas.get(ruta["tipo"], 1.0))
        extremos = ((ruta["origen"], ruta["destino"]), (ruta["destino"], ruta["origen"]))

        for origen_id, destino_id in extremos:
            if origen_id not in nuevos_estados or destino_id not in nuevos_estados:
                continue
            origen_prev = estados_ciudades_previo[origen_id]
            destino_nuevo = nuevos_estados[destino_id]

            if origen_prev["infectados"] <= 0 or destino_nuevo["sanos"] <= 0:
                continue

            pob_origen = max(1, origen_prev["sanos"] + origen_prev["infectados"] + origen_prev["muertos"])
            ratio_origen = origen_prev["infectados"] / pob_origen
            carga_origen = min(1.0, math.log10(max(1, origen_prev["infectados"])) / 5.5)
            base_salto = ratio_origen * 2.2 + (0.004 if origen_prev["infectados"] < 250 else 0.022 * carga_origen)
            prob_salto = min(0.85, base_salto * flujo * afinidad * (0.8 + infectividad * 2.5))

            if generador.random() < prob_salto:
                viajeros = max(1, int(math.ceil(origen_prev["infectados"] * 0.0025 * flujo * afinidad)))
                viajeros = min(destino_nuevo["sanos"], min(viajeros, 250))

                era_ciudad_limpia = destino_nuevo["infectados"] == 0 and destino_nuevo["muertos"] == 0
                destino_nuevo["sanos"] -= viajeros
                destino_nuevo["infectados"] += viajeros

                if era_ciudad_limpia:
                    destino_nuevo["puntos_ganados"] += 4
                    contagios_nuevos.append(
                        {"origen": origen_id, "destino": destino_id, "dia": dia_siguiente}
                    )
                    nombre_destino = catalogo_por_id[destino_id]["nombre"]
                    texto_ruta = _NOMBRE_RUTA_NOTICIA.get(str(ruta["tipo"]).upper(), "una ruta activa")
                    noticias.append(
                        {
                            "titulo": f"Primeros casos en {nombre_destino}",
                            "descripcion": (
                                f"El patógeno alcanza {nombre_destino} mediante {texto_ruta} "
                                f"en el día {dia_siguiente}."
                            ),
                        }
                    )

    # Paso 3: Totales nacionales para evaluar respuesta autonoma y cierre de partida.
    sanos_total = sum(c["sanos"] for c in nuevos_estados.values())
    infectados_total = sum(c["infectados"] for c in nuevos_estados.values())
    muertos_total = sum(c["muertos"] for c in nuevos_estados.values())
    poblacion_total = sanos_total + infectados_total + muertos_total
    puntos_ganados_dia = sum(c["puntos_ganados"] for c in nuevos_estados.values())
    ciudades_infectadas = sum(
        1 for c in nuevos_estados.values() if c["infectados"] > 0 or c["muertos"] > 0
    )

    hospitales_vivos = [
        float(catalogo_por_id[cid]["hospitales"])
        for cid, est in nuevos_estados.items()
        if est["sanos"] + est["infectados"] > 0
    ]
    capacidad_hospitalaria_media = (
        sum(hospitales_vivos) / len(hospitales_vivos) if hospitales_vivos else 0.0
    )

    # Paso 4: Respuesta autonoma de Egipto (alerta, rutas, cura y noticias).
    respuesta_pais = evaluar_respuesta_pais(
        dia=dia_siguiente,
        tipo_agente=tipo_agente,
        nivel_alerta_actual=nivel_alerta_actual,
        progreso_cura_actual=progreso_cura_actual,
        poblacion_total=poblacion_total,
        sanos_total=sanos_total,
        infectados_total=infectados_total,
        muertos_total=muertos_total,
        ciudades_infectadas=ciudades_infectadas,
        capacidad_hospitalaria_media=capacidad_hospitalaria_media,
        sigilo_efectivo=sigilo,
        freno_cura_mutaciones=bonos["freno_cura"],
        velocidad_cura_factor=float(agente.get("velocidad_cura_factor", 1.0)),
        rutas=rutas_copia,
        ciudades_estado=nuevos_estados,
        rng=generador,
    )

    nivel_alerta_nuevo = str(respuesta_pais["nivel_alerta"])
    progreso_cura_nuevo = int(respuesta_pais["progreso_cura"])
    noticias.extend(respuesta_pais["noticias"])

    # Paso 5: Evaluacion de condicion de victoria o derrota.
    estado_partida_nuevo = "EN_CURSO"
    if sanos_total == 0 and infectados_total == 0 and poblacion_total > 0:
        estado_partida_nuevo = "VICTORIA"
        noticias.append(
            {
                "titulo": "Colapso total de Egipto",
                "descripcion": (
                    f"La enfermedad de Simón ha acabado con la totalidad de la población "
                    f"en el día {dia_siguiente}."
                ),
            }
        )
    elif progreso_cura_nuevo >= 100:
        progreso_cura_nuevo = 100
        estado_partida_nuevo = "DERROTA"
        noticias.append(
            {
                "titulo": "Cura completada en Egipto",
                "descripcion": (
                    f"Los laboratorios logran distribuir la cura definitiva en el día {dia_siguiente}, "
                    "deteniendo la propagación del agente."
                ),
            }
        )
    elif infectados_total == 0 and sanos_total > 0:
        estado_partida_nuevo = "DERROTA"
        noticias.append(
            {
                "titulo": "Extinción del brote",
                "descripcion": (
                    f"Sin portadores activos en el día {dia_siguiente}, el brote se extingue "
                    "y Egipto logra sobrevivir."
                ),
            }
        )

    registros_ciudades = [nuevos_estados[c["id"]] for c in ciudades_catalogo]

    return {
        "dia": dia_siguiente,
        "estado_partida": estado_partida_nuevo,
        "nivel_alerta": nivel_alerta_nuevo,
        "progreso_cura": progreso_cura_nuevo,
        "puntos_saldo": puntos_actuales + puntos_ganados_dia,
        "puntos_ganados_dia": puntos_ganados_dia,
        "registros_ciudades": registros_ciudades,
        "rutas_modificadas": respuesta_pais["rutas_modificadas"],
        "contagios_nuevos": contagios_nuevos,
        "noticias": noticias,
    }
