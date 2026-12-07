"""Banda útil calculada desde el catálogo (crítica 3)."""
from __future__ import annotations


def util_m2(piezas: dict, pisos: int, usar_minimo: bool) -> float:
    """Suma del área útil de las piezas: `todas` cuenta su área mínima en cada piso."""
    total = 0.0
    for p in piezas.values():
        if not p.computa_util:
            continue
        if p.en_todas:
            total += p.area_min_m2 * pisos * p.cantidad
        else:
            total += (p.area_min_m2 if usar_minimo else p.area_nivel_m2) * p.cantidad
    return total


def no_util_m2(piezas: dict) -> float:
    return sum(p.area_nivel_m2 * p.cantidad for p in piezas.values() if not p.computa_util)


def banda(piezas_por_nivel: dict, pisos: int) -> dict:
    """min = núcleo con áreas mínimas; opt y max = elegibles del nivel con sus áreas.

    `piezas_por_nivel` = {'min': piezas del núcleo, 'opt': ..., 'max': ...}.
    """
    return {
        "min": util_m2(piezas_por_nivel["min"], pisos, usar_minimo=True),
        "opt": util_m2(piezas_por_nivel["opt"], pisos, usar_minimo=False),
        "max": util_m2(piezas_por_nivel["max"], pisos, usar_minimo=False),
    }
