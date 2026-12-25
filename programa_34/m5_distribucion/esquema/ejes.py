"""Ejes guía comunes a los pisos, luces y arriostramiento (regla 2 de Z1, S7, S8). Todo en celdas enteras.

- Los bordes de los bloques de los dos pisos (y los muros exteriores) son ejes.
- Luz solo con piso encima (S8): en cada parte de un bloque del piso 1 que tiene piso habitable arriba, la crujía (la
  mayor distancia entre ejes que la cruzan, en el sentido más corto de los dos) no pasa de `luz_max_m` (6,6 m en el
  garaje). Si pasa, se agregan ejes interiores repartidos en la grilla, en el sentido que pide menos.
- Arriostramiento (S7): ejes a ≤ `arriostramiento_max_m` en los dos sentidos; si no, uno más a lo largo de la huella.
- Un muro alto que no cae sobre un borde del piso 1 es tramo sin apoyo: viga declarada si mide ≤ `viga_max_m` (R2),
  si no, falla que puntúa.
"""
from __future__ import annotations

import math


def bordes(rects) -> dict:
    """{(dir, pos): [(a, b)]} de los lados de rectángulos (x0, y0, x1, y1) en celdas, unidos por línea."""
    lineas: dict = {}
    for x0, y0, x1, y1 in rects:
        for clave, tramo in ((("x", x0), (y0, y1)), (("x", x1), (y0, y1)), (("y", y0), (x0, x1)), (("y", y1), (x0, x1))):
            lineas.setdefault(clave, []).append(tramo)
    return {k: unir(v) for k, v in lineas.items()}


def contornos(bloques: dict) -> dict:
    """Como `bordes`, pero de bloques {nombre: [rects]}: sin el borde interior entre las dos partes de una L."""
    lineas: dict = {}
    for rs in bloques.values():
        propios = bordes(rs)
        for i, a in enumerate(rs):
            for b in rs[i + 1:]:
                for clave, tramo in _compartido(a, b):
                    propios[clave] = restar(propios[clave], [tramo])
        for clave, tramos in propios.items():
            lineas.setdefault(clave, []).extend(tramos)
    return {k: unir(v) for k, v in lineas.items() if v}


def _compartido(a, b) -> list:
    salida = []
    for p in {a[0], a[2]} & {b[0], b[2]}:
        lo, hi = max(a[1], b[1]), min(a[3], b[3])
        if hi > lo and ((a[2] == p and b[0] == p) or (b[2] == p and a[0] == p)):
            salida.append((("x", p), (lo, hi)))
    for p in {a[1], a[3]} & {b[1], b[3]}:
        lo, hi = max(a[0], b[0]), min(a[2], b[2])
        if hi > lo and ((a[3] == p and b[1] == p) or (b[3] == p and a[1] == p)):
            salida.append((("y", p), (lo, hi)))
    return salida


def unir(tramos) -> list:
    salida: list = []
    for a, b in sorted(tramos):
        if salida and a <= salida[-1][1]:
            salida[-1] = (salida[-1][0], max(salida[-1][1], b))
        else:
            salida.append((a, b))
    return salida


def restar(tramos, quitar) -> list:
    """Partes de `tramos` que no cubre `quitar` (listas de (a, b) unidas)."""
    salida = []
    for a, b in tramos:
        cur = a
        for c, d in quitar:
            if d <= cur or c >= b:
                continue
            if c > cur:
                salida.append((cur, c))
            cur = max(cur, d)
        if cur < b:
            salida.append((cur, b))
    return salida


def largo(tramos) -> int:
    return sum(b - a for a, b in tramos)


def sobre_rects(dir_: str, pos, a, b, rs: list) -> bool:
    """True si el tramo de la línea (dir_, pos) de `a` a `b` cae entero dentro (o en el borde) de los rects `rs`."""
    cortes = sorted({a, b} | {v for r in rs for v in ((r[0], r[2]) if dir_ == "y" else (r[1], r[3])) if a < v < b})
    for c, d in zip(cortes, cortes[1:]):
        m = (c + d) / 2
        if not any((r[0] <= m <= r[2] and r[1] <= pos <= r[3]) if dir_ == "y" else
                   (r[1] <= m <= r[3] and r[0] <= pos <= r[2]) for r in rs):
            return False
    return True


def interseccion(a, b):
    x0, y0, x1, y1 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    return (x0, y0, x1, y1) if x0 < x1 and y0 < y1 else None


def _cruzan(lineas: dict, dir_: str, region) -> list:
    """Posiciones de ejes `dir_` que cruzan la región (dentro de su rango y con un tramo que la toca)."""
    x0, y0, x1, y1 = region
    lo, hi, a, b = (x0, x1, y0, y1) if dir_ == "x" else (y0, y1, x0, x1)
    pos = {lo, hi}
    for (d, p), tramos in lineas.items():
        if d == dir_ and lo < p < hi and any(c < b and e > a for c, e in tramos):
            pos.add(p)
    return sorted(pos)


def crujia(lineas: dict, region) -> int:
    """Crujía de una región: el menor de los dos sentidos de la mayor distancia entre ejes que la cruzan."""
    xs, ys = _cruzan(lineas, "x", region), _cruzan(lineas, "y", region)
    return min(max(b - a for a, b in zip(xs, xs[1:])), max(b - a for a, b in zip(ys, ys[1:])))


def trazar(piso1: dict, alto: dict, luz: int, luz_garaje: int, arriostre: int, huella1,
           extra_muros: dict | None = None) -> tuple[dict, dict]:
    """Ejes {(dir, pos): {"tramos", "origen"}} y medidas. `piso1`, `alto`: {bloque: [rects]} en celdas.
    `extra_muros`: muros nuevos del piso 1 que no son borde de bloque (bajo el envolvente del alto, etapa 4)."""
    r2 = [r for rs in alto.values() for r in rs]
    muros1, muros2 = contornos(piso1), contornos(alto)
    for k, ts in (extra_muros or {}).items():
        muros1[k] = unir(muros1.get(k, []) + list(ts))
    lineas = {k: unir(muros1.get(k, []) + muros2.get(k, [])) for k in set(muros1) | set(muros2)}
    origen = {k: "borde" for k in lineas}
    hx0, hy0, hx1, hy1 = huella1
    for k in lineas:
        if k in (("x", hx0), ("x", hx1), ("y", hy0), ("y", hy1)):
            origen[k] = "exterior"
    # S8: luz solo donde hay piso encima
    regiones = []
    for nombre, rs in piso1.items():
        for r in rs:
            for s in r2:
                i = interseccion(r, s)
                if i:
                    regiones.append((nombre, i))
    for nombre, reg in regiones:
        tope = luz_garaje if nombre == "garaje" else luz
        if crujia(lineas, reg) <= tope:
            continue
        x0, y0, x1, y1 = reg
        nx, ny = math.ceil((x1 - x0) / tope), math.ceil((y1 - y0) / tope)
        dir_, lo, hi, n, a, b = ("x", x0, x1, nx, y0, y1) if nx <= ny else ("y", y0, y1, ny, x0, x1)
        for k in range(1, n):
            p = lo + round(k * (hi - lo) / n)
            clave = (dir_, p)
            lineas[clave] = unir(lineas.get(clave, []) + [(a, b)])
            origen.setdefault(clave, "luz")
    # S7: arriostramiento en los dos sentidos, a lo largo de la huella del piso 1
    for dir_, lo, hi, a, b in (("x", hx0, hx1, hy0, hy1), ("y", hy0, hy1, hx0, hx1)):
        while True:
            pos = sorted({p for d, p in lineas if d == dir_ and lo <= p <= hi})
            huecos = [(q - p, p, q) for p, q in zip(pos, pos[1:]) if q - p > arriostre]
            if not huecos:
                break
            _, p, q = max(huecos)
            clave = (dir_, (p + q) // 2)
            lineas[clave] = unir(lineas.get(clave, []) + [(a, b)])
            origen.setdefault(clave, "arriostramiento")
    # medidas
    crujias = []
    for nombre, reg in regiones:
        crujias.append((crujia(lineas, reg), nombre, reg))
    altos_sin_muro = [(clave, t) for clave, tramos in sorted(muros2.items())
                      for t in restar(tramos, muros1.get(clave, []))]
    ejes = {}
    for clave in sorted(lineas):
        ejes[clave] = {"tramos": lineas[clave], "origen": origen[clave],
                       "sin_muro": restar(lineas[clave], muros1.get(clave, []))}
    return ejes, {"crujias": crujias, "tramos_altos_sin_muro": altos_sin_muro}
