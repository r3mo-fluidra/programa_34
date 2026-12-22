"""Geometría de rectángulos alineados a los ejes ([x, y, ancho, alto], en metros) para el módulo 6.

Un muro es un segmento horizontal o vertical: (eje, fijo, desde, hasta), con eje 'x' (horizontal: y = fijo, x de
desde a hasta) o 'y' (vertical: x = fijo, y de desde a hasta).
"""
from __future__ import annotations

EPS = 1e-6
NORMALES = {"S": (0.0, -1.0), "E": (1.0, 0.0), "N": (0.0, 1.0), "O": (-1.0, 0.0)}


def lados(rect) -> dict:
    """{S|E|N|O: muro} de un rectángulo; la letra es hacia dónde mira el lado (normal exterior)."""
    x, y, w, h = rect
    return {"S": ("x", y, x, x + w), "N": ("x", y + h, x, x + w), "O": ("y", x, y, y + h), "E": ("y", x + w, y, y + h)}


def compartido(a, b) -> list:
    """Muros compartidos (longitud > 0) entre dos rectángulos que se tocan sin solaparse, vistos desde `a`.

    Devuelve [(letra del lado de `a`, muro)].
    """
    salida = []
    la, lb = lados(a), lados(b)
    for letra, opuesta in (("S", "N"), ("N", "S"), ("O", "E"), ("E", "O")):
        eje, f, d, h = la[letra]
        _, fb, db, hb = lb[opuesta]
        if abs(f - fb) < EPS:
            ini, fin = max(d, db), min(h, hb)
            if fin - ini > EPS:
                salida.append((letra, (eje, f, ini, fin)))
    return salida


def restar(muro, tramos: list) -> list:
    """Partes de `muro` que no cubre ningún tramo [(desde, hasta)] sobre la misma línea."""
    eje, f, d, h = muro
    libres = [(d, h)]
    for td, th in sorted(tramos):
        nuevos = []
        for ld, lh in libres:
            if th <= ld + EPS or td >= lh - EPS:
                nuevos.append((ld, lh))
                continue
            if td > ld + EPS:
                nuevos.append((ld, td))
            if th < lh - EPS:
                nuevos.append((th, lh))
        libres = nuevos
    return [(eje, f, a, b) for a, b in libres if b - a > EPS]


def largo(muro) -> float:
    return muro[3] - muro[2]


def puntos(muro, desde: float, hasta: float) -> tuple:
    """Extremos [x, y] del tramo [desde, hasta] (posiciones absolutas sobre el eje del muro)."""
    eje, f = muro[0], muro[1]
    return ([desde, f], [hasta, f]) if eje == "x" else ([f, desde], [f, hasta])


def barrido(muro, desde: float, ancho: float, letra_hacia: str):
    """Cuadrado ancho × ancho que barre una hoja que abre hacia el lado `letra_hacia` del muro."""
    eje, f = muro[0], muro[1]
    if eje == "x":
        return [desde, f, ancho, ancho] if letra_hacia == "N" else [desde, f - ancho, ancho, ancho]
    return [f, desde, ancho, ancho] if letra_hacia == "E" else [f - ancho, desde, ancho, ancho]


def dentro(a, b) -> bool:
    """`a` contenido en `b`."""
    return (a[0] >= b[0] - EPS and a[1] >= b[1] - EPS
            and a[0] + a[2] <= b[0] + b[2] + EPS and a[1] + a[3] <= b[1] + b[3] + EPS)


def solapan(a, b) -> bool:
    """Interiores que se cortan (tocarse por un borde no cuenta)."""
    return (min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]) > EPS
            and min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]) > EPS)


OPUESTA = {"S": "N", "N": "S", "E": "O", "O": "E"}
