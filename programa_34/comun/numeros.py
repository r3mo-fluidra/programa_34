"""Vocabulario numérico compartido por los módulos: niveles del programa y redondeos de salida.

Las tolerancias (`EPS`) siguen en cada módulo a propósito: el 3 compara áreas que él mismo calcula
(1e-9), y el 4 compara áreas ya redondeadas a 0,1 m² al leer el 03 (1e-6, más holgada).
"""
from __future__ import annotations

NIVELES = ("min", "opt", "max")
INDICE_NIVEL = {n: i for i, n in enumerate(NIVELES)}


def r1(x: float | None) -> float | None:
    """Redondeo a 0,1 (m²). `+ 0.0` convierte -0.0 en 0.0, para que el YAML nunca muestre "-0.0"."""
    return None if x is None else round(x + 0.0, 1) + 0.0


def r3(x: float | None) -> float | None:
    """Redondeo a 0,001 (puntajes, factores y fracciones)."""
    return None if x is None else round(x, 3) + 0.0


def r2(x: float | None) -> float | None:
    """Redondeo a 0,01 (coordenadas y longitudes en metros)."""
    return None if x is None else round(x + 0.0, 2) + 0.0
