"""Reparto del área sobrante (crítica 6).

Cada espacio empieza en su área mínima y crece hacia la del nivel con una fracción
común t para todos los pisos:

    t = min(1, t_piso_1, ..., t_piso_n, t_topes)
    t_piso_i = (capacidad_i − fijo_i − Σmin_i) / Σ(nivel − min)_i
    area = min + t · (nivel − min), redondeada hacia abajo a 0,1 m²; el residuo del
    redondeo vuelve en pasos de 0,1 a los espacios de mayor resto, sin pasar el área
    exacta del piso (la suma del piso queda redondeada hacia abajo)

Lo fijo (la escalera, `planta: todas`, en su área mínima por piso) no participa; lo no
útil ya está descontado de la capacidad del piso.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from programa_34.m3_programa.modelos import EPS, TOL_REDONDEO, por_piso


def abajo_01(x: float) -> float:
    """Redondeo hacia abajo a 0,1 (con tolerancia para errores de coma flotante)."""
    return math.floor(x * 10 + TOL_REDONDEO) / 10


@dataclass(frozen=True)
class Reparto:
    fraccion: float           # t común
    area_m2: dict             # tipo -> área por unidad (en `todas`: por piso), ya redondeada
    util_por_piso_m2: dict    # piso -> útil final


def repartir(piezas: dict, piso_de: dict, pisos: int, capacidad_util_m2: dict,
             topes_util_m2: list) -> Reparto:
    """`capacidad_util_m2[piso]` ya descuenta lo no útil; `topes_util_m2` = topes totales (None se ignora)."""
    fijo, base, delta = por_piso(pisos), por_piso(pisos), por_piso(pisos)
    for t, p in piezas.items():
        if not p.computa_util:
            continue
        if p.en_todas:
            for i in range(1, pisos + 1):
                fijo[i] += p.area_min_m2 * p.cantidad
            continue
        i = piso_de[t]
        base[i] += p.area_min_m2 * p.cantidad
        delta[i] += (p.area_nivel_m2 - p.area_min_m2) * p.cantidad

    limites = [1.0]
    for i in range(1, pisos + 1):
        if delta[i] > EPS:
            limites.append((capacidad_util_m2[i] - fijo[i] - base[i]) / delta[i])
    total_delta = sum(delta.values())
    if total_delta > EPS:
        ocupado = sum(fijo.values()) + sum(base.values())
        for tope in topes_util_m2:
            if tope is not None:
                limites.append((tope - ocupado) / total_delta)
    fraccion = max(0.0, min(limites))

    areas = {}
    util = dict(fijo)
    objetivo = dict(fijo)        # útil sin redondear por piso (nunca pasa la capacidad)
    restos = []
    for orden, (t, p) in enumerate(piezas.items()):
        if p.fija:
            areas[t] = p.area_nivel_m2          # en lo fijo es su área final
            continue
        exacta = p.area_min_m2 + fraccion * (p.area_nivel_m2 - p.area_min_m2)
        a = max(abajo_01(exacta), p.area_min_m2)
        areas[t] = a
        i = piso_de[t]
        util[i] += a * p.cantidad
        objetivo[i] += exacta * p.cantidad
        restos.append((-(exacta - a), orden, t))

    # El redondeo hacia abajo deja un residuo de hasta 0,1 m² por espacio. Se devuelve en
    # pasos de 0,1 a los de mayor resto (desempate por orden), sin pasar el área exacta
    # del piso: así la suma del piso queda redondeada hacia abajo y no la de cada espacio.
    for _, _, t in sorted(restos):
        p = piezas[t]
        i = piso_de[t]
        paso = 0.1 * p.cantidad
        if (util[i] + paso <= objetivo[i] + TOL_REDONDEO
                and areas[t] + 0.1 <= p.area_nivel_m2 + TOL_REDONDEO):
            areas[t] = round(areas[t] + 0.1, 1)
            util[i] += paso
    util = {i: round(u, 6) for i, u in util.items()}
    return Reparto(fraccion=fraccion, area_m2=areas, util_por_piso_m2=util)
