"""Rectángulos alineados a los ejes, como tuplas (x, y, ancho, largo).

Las mismas funciones sirven en celdas de la grilla (enteros, el generador) y en metros (floats, las reglas):
`EPS` absorbe el redondeo de los metros a 3 decimales en la salida.
"""
from __future__ import annotations

EPS = 1e-3


def area(r) -> float:
    return r[2] * r[3]


def area_neta(piso: dict) -> float:
    """Área de la huella de un piso menos sus vacíos (`vacios_m`, casa en L; plantas@2)."""
    return area(piso["huella_m"]) - sum(area(v) for v in piso.get("vacios_m", []))


def solape(a, b) -> bool:
    """Se solapan con área > 0 (tocarse por un borde no es solape)."""
    return (min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]) > EPS
            and min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]) > EPS)


def dentro(a, b) -> bool:
    """`a` está dentro de `b`."""
    return (a[0] >= b[0] - EPS and a[1] >= b[1] - EPS
            and a[0] + a[2] <= b[0] + b[2] + EPS and a[1] + a[3] <= b[1] + b[3] + EPS)


def muro(a, b) -> float:
    """Largo del borde que comparten (0 si no se tocan)."""
    if abs(a[0] + a[2] - b[0]) < EPS or abs(b[0] + b[2] - a[0]) < EPS:
        return max(0.0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    if abs(a[1] + a[3] - b[1]) < EPS or abs(b[1] + b[3] - a[1]) < EPS:
        return max(0.0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
    return 0.0


def bordes(r, huella) -> set:
    """Bordes de la huella que toca `r`: via (y mínima), fondo (y máxima), izquierda, derecha."""
    x, y, w, h = r
    hx, hy, hw, hh = huella
    tocados = set()
    if abs(y - hy) < EPS:
        tocados.add("via")
    if abs(y + h - (hy + hh)) < EPS:
        tocados.add("fondo")
    if abs(x - hx) < EPS:
        tocados.add("izquierda")
    if abs(x + w - (hx + hw)) < EPS:
        tocados.add("derecha")
    return tocados
