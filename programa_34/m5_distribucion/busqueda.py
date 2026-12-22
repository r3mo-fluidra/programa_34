"""Búsqueda de la planta de una variante: combinaciones, búsqueda local y elección de la mejor válida.

Separada de `generador.py` (que construye una planta a partir de un combo y unos órdenes) para que la búsqueda y la
construcción cambien por separado. Determinista: el azar sale de `random.Random(semilla)` con la semilla tomada del
id de la variante (D-M5-11).
"""
from __future__ import annotations

import random
from collections import Counter
from dataclasses import dataclass

from programa_34.m5_distribucion.bolsillos import guardar
from programa_34.m5_distribucion.generador import Generador
from programa_34.m5_distribucion.geometria import area_neta
from programa_34.m5_distribucion.metricas import evaluar
from programa_34.m5_distribucion.modelos import Contexto
from programa_34.m5_distribucion.reglas import DURAS, grafo_comunicacion, validar_planta
from programa_34.m5_distribucion.zonificacion import semilla

TOP_ESTADOS = 8       # estados de los que parte la búsqueda local
COMBOS_FASE1 = 150    # combinaciones de la fase 1 de la búsqueda (con 300 intentos, la mitad, como antes)


@dataclass
class Resultado:
    planta: dict | None
    intentos: int
    validos: int
    fallas: Counter
    mas_cerca: tuple = ()    # (reglas duras, reglas de forma) que rompe el mejor intento, para el diagnóstico


def buscar(gen: Generador) -> Resultado:
    """La mejor planta válida de `gen` (o None) con el conteo de fallas de sus intentos."""
    ctx = gen.ctx
    fallas: Counter = Counter()
    if len(gen.verticales) > 1:
        fallas["escalera"] += 1      # v1: un solo vertical
        return Resultado(None, 0, 0, fallas)
    combos = gen.combos()
    if not combos:
        fallas["dentro"] += 1
        return Resultado(None, 0, 0, fallas)
    rng = random.Random(semilla(ctx.id + ctx.config.semilla))
    mejor, validos, n = None, 0, ctx.config.intentos
    estados = []          # (clave, combo, ordenes, planta): clave = (duras, forma, huella, -puntaje, i), menor es mejor

    def probar(i, combo, ordenes, azar):
        nonlocal mejor, validos
        planta = gen.construir(combo, ordenes, azar)
        if planta is None:
            fallas["reparto"] += 1
            return None
        g = grafo_comunicacion(planta, ctx)
        f = validar_planta(planta, ctx, gen.poligonos, gen.limites, g)
        for clave in {k for k, _ in f}:
            fallas[clave] += 1
        duras = sum(k in DURAS for k, _ in f)
        puntaje, servicio = 0.0, 0
        if not f:
            validos += 1
            antes = planta
            planta = guardar(planta, ctx.config.ancho_pasillo_m, ctx.config.puerta_min_m, lambda q: not validar_planta(
                q, ctx, gen.poligonos, gen.limites, grafo_comunicacion(q, ctx)), gen.g)
            if planta is not antes:
                g = grafo_comunicacion(planta, ctx)
            evaluacion, medido, ady = evaluar(planta, ctx, g)
            planta.update({"evaluacion": evaluacion, "adyacencias": ady, "medido": medido})
            puntaje = evaluacion["puntaje"] - medido["circulacion_pct"] / 1000   # desempate: menos circulación
            # servicio como regla (etapa 3): garaje -> cocina sin cruzar gana siempre; si ninguna planta lo
            # logra, se entrega la mejor con aviso (motor)
            servicio = int(any(d.startswith("servicio") for d in medido["cruces_detalle"]))
            # carpintería: entre las válidas, la que no deja closets que abren por la punta (antes que el puntaje)
            punta = medido["closets_por_la_punta"]
            if mejor is None or (-servicio, -len(punta), puntaje) > mejor[0]:
                mejor = ((-servicio, -len(punta), puntaje), planta)
        # mientras rompe reglas, una huella menor (menos desperdicio) acerca a la envolvente
        huella = sum(area_neta(q) for q in planta["pisos"].values()) if f else 0.0
        return (duras, len(f) - duras + servicio, round(huella, 2), -puntaje, i), combo, ordenes, planta

    # Búsqueda monótona (etapa 3.7). 1) Combinaciones con el orden inicial: las primeras `COMBOS_FASE1` de las
    # barajadas una vez (un número fijo, no una fracción de `intentos`). 2) El resto es búsqueda local. Cada
    # intento depende solo de los anteriores, así que la secuencia con `n` intentos es el comienzo de la de
    # `n + k`: más intentos nunca dan una planta peor (prueba en test_m5_aplicacion).
    rng.shuffle(combos)
    combos = combos[:min(n, COMBOS_FASE1)]
    for i, combo in enumerate(combos):
        r = probar(i, combo, gen.ordenes(combo), None)
        if r is not None:
            estados.append(r)
    # 2) búsqueda local: se perturba el orden de uno de los mejores estados y se acepta si no empeora
    i = len(combos)
    estados.sort(key=lambda e: e[0])
    estados = estados[:TOP_ESTADOS]
    while i < n and estados:
        k = rng.randrange(len(estados))
        clave, combo, ordenes, _ = estados[k]
        r = probar(i, combo, gen.perturbar(ordenes, rng), rng)
        i += 1
        if r is not None and r[0][:4] <= clave[:4]:
            estados[k] = r
    estados.sort(key=lambda e: e[0])
    cerca = estados[0][0][:2] if estados else ()
    return Resultado(mejor and mejor[1], i, validos, fallas, cerca)


def distribuir(ctx: Contexto, poligonos: dict, limites: dict | None = None) -> Resultado:
    """La mejor planta válida de la variante (o None) con el conteo de fallas de los intentos."""
    return buscar(Generador(ctx, poligonos, limites))
