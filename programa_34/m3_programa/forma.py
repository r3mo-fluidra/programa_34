"""Chequeo de forma contra el ancho útil del lote (crítica 2)."""
from __future__ import annotations

from programa_34.m3_programa.modelos import Catalogo

_EPS = 1e-9


def ancho_requerido_m(catalogo: Catalogo, tipo: str) -> float:
    """lado_min_m, más el pasillo si el paso es propio."""
    e = catalogo.espacios[tipo]
    return e.lado_min_m + (catalogo.ancho_pasillo_m if e.paso == "propio" else 0.0)


def no_caben(catalogo: Catalogo, tipos, ancho_util_m: float) -> list[tuple[str, float]]:
    """(tipo, ancho requerido) de los tipos que no caben en el ancho útil."""
    fuera = []
    for t in tipos:
        req = ancho_requerido_m(catalogo, t)
        if req > ancho_util_m + _EPS:
            fuera.append((t, req))
    return fuera
