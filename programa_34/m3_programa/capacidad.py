"""Factor útil, capacidad útil por piso y topes (crítica 1)."""
from __future__ import annotations

from programa_34.m3_programa.modelos import Brief, Envolvente, Factores


def factor_util(factores: Factores, pisos: int) -> float:
    """1 − (muros_pct + circulacion_pct) / 100 para ese número de pisos."""
    muros, circulacion = factores.por_pisos[pisos]
    return 1.0 - (muros + circulacion) / 100.0


def area_poligono(puntos: list) -> float:
    """Área por la fórmula del zapatero (valor absoluto)."""
    n = len(puntos)
    s = 0.0
    for i in range(n):
        x1, y1 = puntos[i]
        x2, y2 = puntos[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return abs(s) / 2.0


def huella_piso_m2(env: Envolvente, piso: int) -> float:
    """min(huella_max_m2, área del polígono del piso). Sin polígono del piso se usa el edificable."""
    poligono = env.poligonos_por_piso_m.get(piso) or env.poligono_edificable_m
    if not poligono:
        return env.huella_max_m2
    return min(env.huella_max_m2, area_poligono(poligono))


def huellas_m2(env: Envolvente, pisos: int) -> dict:
    """{piso: huella del piso} para 1..pisos."""
    return {i: huella_piso_m2(env, i) for i in range(1, pisos + 1)}


def reserva_pct(factores: Factores, pisos: int) -> float:
    """reserva_huella_pct para ese número de pisos (0 si el perfil no la declara)."""
    return factores.reserva_pct.get(pisos, 0.0)


def capacidad_util_m2(huella_piso_m2: float, no_util_piso_m2: float, factor: float,
                      reserva_pct: float = 0.0) -> float:
    """(huella del piso − área no útil del piso) × (1 − reserva/100) × factor. Única definición de la capacidad útil.

    La reserva es la parte de la huella útil que el 03 deja sin llenar para el módulo 5 (pasillo, grilla y
    escalera); solo pesa cuando la huella es el tope. No es la `HOLGURA_HUELLA` del módulo 5 (filas de celdas).
    """
    return (huella_piso_m2 - no_util_piso_m2) * (1.0 - reserva_pct / 100.0) * factor


def tope_util_lote_m2(env: Envolvente, factor: float, no_util_m2: float) -> float:
    """area_construible × factor; el no útil se resta antes si el parqueadero cuenta en el índice."""
    base = env.area_construible_m2
    if env.reglas_computo.get("parqueadero_cuenta_ic", False):
        base -= no_util_m2
    return base * factor


def tope_util_brief_m2(brief: Brief, factor: float, no_util_m2: float) -> float | None:
    """(tope_construida_m2 − área no útil) × factor; None si el brief no pone tope.

    La construida incluye lo no útil (el garaje), así que se resta antes de aplicar el factor.
    """
    if brief.tope_construida_m2 is None:
        return None
    return (float(brief.tope_construida_m2) - no_util_m2) * factor
