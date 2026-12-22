"""Casa en L (etapa 3, aprobada por el usuario): vacío en una esquina del fondo y recorte del pasillo junto a él.

Funciones puras en celdas de la grilla: no mutan sus argumentos. `generador.construir` las aplica de arriba abajo
(crítica de código del cierre): un piso decide su vacío conociendo ya lo que queda encima, sin revertir nada después.
"""
from __future__ import annotations

import math

from programa_34.m5_distribucion.geometria import solape

VACIO_LADO_MIN = 3     # celdas (1,8 m): lado mínimo de un vacío de la casa en L
VACIO_AREA_MIN_M2 = 4.0
_TOL = 1e-9


def vacio_de_esquina(circ: list, xs: tuple, fondo: int, g: float):
    """El final de franja vacío (un rectángulo de `circ`) que llega a una esquina del fondo de la huella (toca el
    borde lateral y el del fondo), con lado >= 1,8 m y área >= 4 m²; el de mayor área. None si no hay."""
    for c in sorted(circ, key=lambda c: -c[2] * c[3]):
        x, y, w, h = c
        esquina = (x == xs[0] or x + w == xs[1]) and y + h == fondo and y > 0
        if esquina and min(w, h) >= VACIO_LADO_MIN and w * h * g * g >= VACIO_AREA_MIN_M2 - _TOL:
            return c
    return None


def recorte_pasillo(vacio, circ: list, rects: dict, fondo: int, xc: int, c: int, puerta: int,
                    verticales: set):
    """(pasillo, pasillo acortado, tramo recortado) si el pasillo (`xc`, ancho `c`, de 0 a `fondo`) se puede recortar
    junto al vacío: el tramo final desde la altura `yt`, si nadie de la otra franja lo necesita (todo lo que toca el
    pasillo conserva al menos `puerta` celdas de contacto debajo de `yt`; la escalera, todo su lado). None si no."""
    x, y, w, _ = vacio
    if x + w != xc and x != xc + c:
        return None
    pasillo = next((r for r in circ if r[0] == xc and r[1] == 0 and r[2] == c and r[3] == fondo), None)
    if pasillo is None:
        return None
    a_la_derecha = x + w == xc                          # el vacío a la izquierda: la otra franja, a la derecha
    yt = y
    piezas = list(rects.items()) + [(None, r) for r in circ if r != pasillo and r != vacio]
    for i, (rx, ry, rw, rh) in piezas:
        if not (rx == xc + c if a_la_derecha else rx + rw == xc):
            continue
        if ry + rh <= y:
            continue                                    # toca el pasillo solo debajo del vacío
        yt = max(yt, ry + rh if i in verticales else min(ry + rh, ry + puerta))
    if yt >= fondo or fondo - yt < VACIO_LADO_MIN:
        return None
    return pasillo, (xc, 0, c, yt), (xc, yt, c, fondo - yt)


def vacios_del_piso(circ: list, rects: dict, xs: tuple, fondo: int, xc: int, c: int, g: float,
                    puerta_min_m: float, verticales: set, arriba: list = ()) -> tuple[list, list]:
    """(vacíos, circulación que queda) de un piso: a lo más un vacío de esquina más el tramo recortado del pasillo.
    Nada de eso puede quedar bajo `arriba` (las piezas del piso de encima, en celdas): sin voladizos. Si queda, el
    piso no tiene vacíos y la circulación es la de entrada."""
    v = vacio_de_esquina(circ, xs, fondo, g)
    if v is None:
        return [], list(circ)
    puerta = math.ceil(puerta_min_m / g - _TOL)
    r = recorte_pasillo(v, circ, rects, fondo, xc, c, puerta, verticales)
    vacios = [v] + ([r[2]] if r else [])
    if any(solape(x, a) for x in vacios for a in arriba):
        return [], list(circ)
    quedan = [x for x in circ if x != v and (r is None or x != r[0])]
    return vacios, ([r[1]] + quedan if r else quedan)
