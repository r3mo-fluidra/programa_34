"""Huella de partida de la cabida (E1, usuario 2026-12-25): el frente edificable F, el fondo P y los rectángulos
alineados al frente que caben en el polígono edificable.

Sin I/O. Lee el 01 (lados con tipo y posición) y el 02 (polígono edificable); no cambia ninguno de los dos: el bloque
va a `cabida.yaml` (decisión (ii): el 02 no cambia para no vencer la cadena 03–07).

- Marco: y entra al lote contra la normal media de la calle del frente (el frente y sus tramos, la misma calle
  quebrada o curva); x a lo largo del frente. Origen en la esquina (x, y mínimos) del lote en ese marco: y = 0 en el
  lindero del frente. En un lote con la calle en y mínima coincide con el marco del mundo (el que supone el m5).
- `opciones`: los rectángulos alineados al marco que no se pueden agrandar en ancho sin perder fondo (frontera de
  Pareto ancho–fondo), de a ≥ `PASO_OPCION_M` de ancho. En un rectángulo o un trapecio que se angosta, una o pocas;
  en una cuña (cul-de-sac), varias: retrasar la casa da más ancho y menos fondo.
- Opción válida: ancho y fondo de al menos `ancho_min_m` (el mínimo habitable de la normativa). La línea del frente
  es el borde delantero de la opción más adelantada; F es el ancho del edificable sobre esa línea (el lado a la
  calle menos los retiros, en un rectángulo); P, el mayor fondo de las opciones.
- `tipo_lote`: esquina > pasante > cul_de_sac > medianera (el primero que se cumple). El lote bandera no se
  desarrolla (usuario, 2026-12-25): no se detecta.
- `forma`: ancho del edificable al fondo / al frente ≥ `RAZON_CUNA`: cuña; ≤ 1 / `RAZON_CUNA`: cuña invertida;
  si no, rectangular si el polígono es un rectángulo del marco, e irregular lo demás.
"""
from __future__ import annotations

import math

import numpy as np
from shapely import contains_xy
from shapely.geometry import Polygon

from programa_34.comun.numeros import r2
from programa_34.comun.sitio import COS_FRENTE, normal_exterior

GIRO_CUL_DE_SAC = 20.0   # grados: calle del frente curva (sus tramos giran al menos esto en total), umbral aprobado
RAZON_CUNA = 1.2         # ancho al fondo / ancho al frente (o al revés) desde el que el lote es una cuña, aprobado
PASO_RASTER_M = 0.1      # resolución de los rectángulos en un polígono que no es un rectángulo del marco
PASO_OPCION_M = 0.6      # una opción más ancha se guarda si gana al menos esto (la celda de la grilla del m5)
TOL_M = 1e-6


def _dot(a, b) -> float:
    return a[0] * b[0] + a[1] * b[1]


def _marco(sitio: dict) -> tuple[tuple, tuple, list]:
    """(eje_x, eje_y, lados de la calle del frente): el frente y las vías `lateral_via` que miran como él."""
    pts = sitio["lote"]["poligono_m"]
    ccw = Polygon(pts).exterior.is_ccw
    frente = next(x for x in sitio["lados"] if x["posicion"] == "frente")
    nf = normal_exterior(frente["de"], frente["a"], ccw)
    calle = [frente] + [x for x in sitio["lados"] if x["tipo"] == "via" and x["posicion"] == "lateral_via"
                        and _dot(normal_exterior(x["de"], x["a"], ccw), nf) > COS_FRENTE]
    sx = sy = 0.0
    for x in calle:
        n = normal_exterior(x["de"], x["a"], ccw)
        sx, sy = sx + n[0] * x["longitud_m"], sy + n[1] * x["longitud_m"]
    m = math.hypot(sx, sy) or 1.0
    ey = (-sx / m, -sy / m)
    ex = (ey[1], -ey[0])
    return ex, ey, calle


def _giro_calle(calle: list, ccw: bool) -> float:
    """Mayor ángulo (grados) entre las normales de los tramos de la calle del frente."""
    ns = [normal_exterior(x["de"], x["a"], ccw) for x in calle]
    return max((math.degrees(math.acos(max(-1.0, min(1.0, _dot(a, b))))) for a in ns for b in ns), default=0.0)


def _mayor_tramo(fila: np.ndarray) -> tuple[int, int]:
    """(inicio, largo) del tramo más largo de True en `fila`."""
    d = np.diff(np.concatenate(([0], fila.astype(np.int8), [0])))
    ini, fin = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
    if not len(ini):
        return 0, 0
    k = int(np.argmax(fin - ini))
    return int(ini[k]), int(fin[k] - ini[k])


def _rectangulos(local: Polygon) -> list[tuple]:
    """[(x0, y0, ancho, fondo)] en el marco: la frontera ancho–fondo de los rectángulos inscritos."""
    x0, y0, x1, y1 = local.bounds
    if abs(local.area - (x1 - x0) * (y1 - y0)) <= 1e-6 * max(local.area, 1.0):
        return [(x0, y0, x1 - x0, y1 - y0)]
    p = PASO_RASTER_M
    nx, ny = max(1, int((x1 - x0) / p)), max(1, int((y1 - y0) / p))
    xs = x0 + (np.arange(nx) + 0.5) * p
    ys = y0 + (np.arange(ny) + 0.5) * p
    mx, my = np.meshgrid(xs, ys)
    dentro = contains_xy(local, mx, my)
    mejor = {}                                   # ancho (celdas) -> (fondo, fila, columna): el más hondo, y adelante
    for i in range(ny):
        acum = dentro[i].copy()
        for j in range(i, ny):
            acum &= dentro[j]
            ini, w = _mayor_tramo(acum)
            if w == 0:
                break
            h = j - i + 1
            if w not in mejor or h > mejor[w][0]:
                mejor[w] = (h, i, ini)
    frontera, hondo = [], 0
    for w in sorted(mejor, reverse=True):        # del más ancho al más angosto: queda si es más hondo que los anchos
        h, i, ini = mejor[w]
        if h > hondo:
            frontera.append((x0 + ini * p, y0 + i * p, w * p, h * p))
            hondo = h
    return frontera


def _ancho_en(local: Polygon, y: float) -> float:
    """Ancho del tramo más largo del corte del polígono a la profundidad `y` del marco."""
    x0, _, x1, _ = local.bounds
    corte = local.intersection(Polygon([(x0 - 1, y - 1e-3), (x1 + 1, y - 1e-3), (x1 + 1, y + 1e-3),
                                        (x0 - 1, y + 1e-3)]))
    piezas = getattr(corte, "geoms", [corte])
    return max((g.bounds[2] - g.bounds[0] for g in piezas if not g.is_empty), default=0.0)


def _linea(local: Polygon, y: float, a_mundo, frente: tuple) -> list:
    """Extremos (mundo) del tramo del edificable sobre la línea del frente que contiene la opción del frente."""
    x0, _, x1, _ = local.bounds
    yc = y + PASO_RASTER_M / 2      # el centro de la primera fila: en una curva, la línea justo en y la toca
    corte = local.intersection(Polygon([(x0 - 1, yc), (x1 + 1, yc), (x1 + 1, yc + 1e-3), (x0 - 1, yc + 1e-3)]))
    piezas = [g for g in getattr(corte, "geoms", [corte]) if not g.is_empty]
    medio = frente[0] + frente[2] / 2
    g = min(piezas, key=lambda g: 0 if g.bounds[0] - TOL_M <= medio <= g.bounds[2] + TOL_M else 1,
            default=None)
    a, b = (g.bounds[0], g.bounds[2]) if g is not None else (frente[0], frente[0] + frente[2])
    return [a_mundo(a, y), a_mundo(b, y)]


def huella_partida(sitio: dict, envolvente: dict, ancho_min_m: float = 0.0) -> dict:
    """El bloque `huella_partida` de la cabida (ver el docstring del módulo). `ancho_min_m`: el rectángulo del frente
    es el primero de al menos este ancho (el mínimo habitable de la normativa)."""
    pts = sitio["lote"]["poligono_m"]
    ccw = Polygon(pts).exterior.is_ccw
    ex, ey, calle = _marco(sitio)
    lados = sitio["lados"]
    vias = [x for x in lados if x["tipo"] == "via"]
    esquinas = [x for x in vias if x["posicion"] == "lateral_via" and x not in calle]
    giro = _giro_calle(calle, ccw)

    ox = min(_dot(p, ex) for p in pts)
    oy = min(_dot(p, ey) for p in pts)
    origen = (ox * ex[0] + oy * ey[0], ox * ex[1] + oy * ey[1])

    def a_local(p):
        return (_dot(p, ex) - ox, _dot(p, ey) - oy)

    def a_mundo(u, v):
        return [r2(origen[0] + u * ex[0] + v * ey[0] + 0.0), r2(origen[1] + u * ex[1] + v * ey[1] + 0.0)]

    salida = {"tipo_lote": None, "forma": None,
              "marco": {"origen_m": [r2(c + 0.0) for c in origen], "eje_x": [round(c, 4) + 0.0 for c in ex],
                        "eje_y": [round(c, 4) + 0.0 for c in ey]},
              "linea_frente_m": None, "frente_edificable_m": None, "fondo_edificable_m": None, "proporcion": None,
              "lado_via": None, "opciones": []}
    if any(x["posicion"] == "fondo" for x in vias):
        tipo = "pasante"
    else:
        tipo = "medianera"
    if esquinas:
        tipo = "esquina"
        u = sum(_dot([(a + b) / 2 for a, b in zip(x["de"], x["a"])], ex) - ox for x in esquinas) / len(esquinas)
        ancho_lote = max(_dot(p, ex) for p in pts) - ox
        salida["lado_via"] = "izq" if u < ancho_lote / 2 else "der"

    if not envolvente.get("edificable") or not envolvente.get("poligono_edificable_m"):
        salida["tipo_lote"] = tipo
        return salida
    local = Polygon([a_local(p) for p in envolvente["poligono_edificable_m"]])
    rects = _rectangulos(local)
    validos = [r for r in rects if min(r[2], r[3]) >= ancho_min_m - TOL_M] or rects
    frente = min(validos, key=lambda r: (round(r[1], 6), -r[2]))
    fondo = max(r[3] for r in validos)
    y_frente = frente[1]
    opciones, ultimo = [], -math.inf
    for r in sorted(validos, key=lambda r: (r[2], r[1])):   # del más angosto al más ancho
        if r[1] < y_frente - TOL_M:
            continue
        if r[2] >= ultimo + PASO_OPCION_M - TOL_M:
            opciones.append(r)
            ultimo = r[2]
    if frente not in opciones:
        opciones.insert(0, frente)

    a_frente = frente[2] if len(rects) == 1 else _ancho_en(local, y_frente + PASO_RASTER_M / 2)
    a_fondo = _ancho_en(local, local.bounds[3] - PASO_RASTER_M / 2)
    if a_frente > 0 and a_fondo / a_frente >= RAZON_CUNA:
        forma = "cuna"
    elif a_frente > 0 and a_fondo / a_frente <= 1 / RAZON_CUNA:
        forma = "cuna_invertida"
    elif len(rects) == 1 and abs(local.area - rects[0][2] * rects[0][3]) <= 1e-6 * max(local.area, 1.0):
        forma = "rectangular"
    else:
        forma = "irregular"
    if tipo == "medianera" and giro >= GIRO_CUL_DE_SAC and forma == "cuna":
        tipo = "cul_de_sac"

    F = a_frente
    salida.update(tipo_lote=tipo, forma=forma,
                  linea_frente_m=_linea(local, y_frente, a_mundo, frente),
                  frente_edificable_m=r2(F), fondo_edificable_m=r2(fondo), proporcion=r2(fondo / F),
                  opciones=[{"retraso_m": r2(r[1] - y_frente + 0.0), "x0_m": r2(r[0] + 0.0), "ancho_m": r2(r[2]),
                             "fondo_m": r2(r[3])} for r in opciones])
    return salida
