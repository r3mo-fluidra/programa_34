"""Tipologías fijas del piso 1, cortadas en franjas (guillotina), y la huella del piso alto.

Una tipología es un árbol de cortes: ("x", [hijos]) pone los hijos lado a lado (de la izquierda a la derecha, el
garaje primero; el espejo lo pasa a la derecha), ("y", [hijos]) los apila de la vía al fondo, y una hoja es el nombre
de un bloque. Una hoja con `*` es la segunda parte de un bloque en L: pesa con su área estimada en los cortes de
arriba y en el suyo rellena lo que sobra. `social^` es lo social con un ancho mínimo que pasa la columna del garaje
(para que toque su parte en L). `EG` es el
grupo de la entrada: entrada, flex y (en 2 pisos, si la tipología no la pone en otro lado) escalera, lado a lado.

Cada corte reparte su largo entre los hijos en proporción a su área objetivo, sin bajar del lado mínimo de cada uno
(garaje: frente ≥ portón + 2 × margen y fondo ≥ su lado del 04; escalera: su forma, a lo largo; el resto: el mayor
lado_min de su programa) y en celdas de la grilla. Sin azar.
"""
from __future__ import annotations

import math

from programa_34.m5_distribucion.esquema.ejes import bordes, interseccion, largo, restar

# Casas con privado arriba (el piso 1 solo lleva entrada, flex, servicio, social, garaje y escalera).
SIN_PRIVADO = {
    "fondo_l": ("y", [("x", [("y", ["garaje", "servicio"]), ("y", ["EG", "social*"])]), "social"]),
    "fondo_banda": ("y", [("x", [("y", ["garaje", "servicio"]), "EG"]), "social"]),
    "lateral": ("x", [("y", ["garaje", "servicio"]), ("y", ["EG", "social"])]),
    "lateral_l": ("x", [("y", ["garaje", "servicio"]), ("y", ["EG", "social*"]), "social"]),
    "tres_columnas": ("x", [("y", ["garaje", "servicio"]), "EG", "social"]),
    # escalera detrás del servicio, abierta a lo social: el piso alto puede ir sobre el fondo sin pisar el garaje (E4)
    "fondo_escalera_atras": ("y", [("x", [("y", ["garaje", "servicio"]), ("y", ["EG", "social*"])]),
                                   ("x", ["escalera", "social"])]),
    "lateral_escalera_atras": ("x", [("y", ["garaje", "servicio", "escalera"]), ("y", ["EG", "social"])]),
    "tres_columnas_escalera_atras": ("x", [("y", ["garaje", "servicio", "escalera"]), ("y", ["EG", "social*"]),
                                           "social"]),
}
# Casas con privado en el piso 1 (un piso, o el principal abajo): una sola ala privada (D4).
CON_PRIVADO = {
    "ala_lateral": ("x", [("y", ["garaje", "servicio"]), ("y", ["EG", "social"]), "privado"]),
    "ala_lateral_l": ("x", [("y", ["garaje", "servicio", "social*"]), ("y", ["EG", "social"]), "privado"]),
    "ala_tras_servicio": ("x", [("y", ["garaje", "servicio", "privado"]), ("y", ["EG", "social*"]), "social"]),
    "ala_frente": ("y", [("x", [("y", ["garaje", "servicio"]), ("y", ["EG", "social*"]), "privado"]), "social"]),
    "ala_frente_l": ("y", [("x", [("y", ["garaje", "servicio"]), ("y", ["EG", "social*"]), "privado"]),
                           ("x", ["social^", "privado*"])]),
    # lote angosto: lo social al fondo detrás del servicio y el ala privada al fondo del otro lado (los dos al patio)
    "ala_fondo": ("y", [("x", [("y", ["garaje", "servicio"]), ("y", ["EG", "social*"])]), ("x", ["social^", "privado"])]),
    "ala_fondo_escalera": ("y", [("x", [("y", ["garaje", "servicio"]), ("y", ["EG", "social*"])]),
                                 ("x", ["social^", "privado", "escalera"])]),
}


class NoCabe(Exception):
    pass


def celdas(m: float, g: float) -> int:
    return math.ceil(m / g - 1e-9)


def expandir(arbol, grupo_entrada: list, raiz=True):
    if raiz and "escalera" in hojas(arbol):   # la tipología ya pone la escalera: el grupo de la entrada no la lleva
        grupo_entrada = [h for h in grupo_entrada if h != "escalera"]
    if arbol == "EG":
        return grupo_entrada[0] if len(grupo_entrada) == 1 else ("x", list(grupo_entrada))
    if isinstance(arbol, str):
        return arbol
    return (arbol[0], [expandir(h, grupo_entrada, False) for h in arbol[1]])


def hojas(arbol) -> list:
    return [arbol] if isinstance(arbol, str) else [h for x in arbol[1] for h in hojas(x)]


def _minimo(nodo, eje: str, mins: dict) -> int:
    if isinstance(nodo, str):
        return mins[nodo][0 if eje == "x" else 1]
    partes = [_minimo(h, eje, mins) for h in nodo[1]]
    return sum(partes) if nodo[0] == eje else max(partes)


def _objetivo(nodo, objetivos: dict) -> float:
    if isinstance(nodo, str):
        return objetivos.get(nodo, 0.0)
    return sum(_objetivo(h, objetivos) for h in nodo[1])


def _repartir(hijos, largo: int, perp: int, mins: dict, objetivos: dict, eje: str) -> list:
    mn = [_minimo(h, eje, mins) for h in hijos]
    obj = [_objetivo(h, objetivos) / perp for h in hijos]
    relleno = [isinstance(h, str) and h.endswith("*") for h in hijos]   # la parte en L toma lo que sobra
    base = [m if r else max(m, round(o)) for m, o, r in zip(mn, obj, relleno)]
    resto = largo - sum(base)
    if resto < 0 or not any(relleno):
        # quita (o pone) de a una celda donde más sobra (o falta) respecto del objetivo, sin bajar del mínimo
        paso = 1 if resto > 0 else -1
        while resto != 0:
            cand = [i for i in range(len(hijos)) if not relleno[i] and (paso > 0 or base[i] > mn[i])]
            if not cand:
                break
            i = max(cand, key=lambda i: ((obj[i] - base[i]) * paso, obj[i], -i))
            base[i] += paso
            resto -= paso
        if resto < 0:
            raise NoCabe
    if resto > 0:
        llenar = [i for i in range(len(hijos)) if relleno[i]]
        for k, i in enumerate(llenar):
            base[i] += resto // len(llenar) + (1 if k < resto % len(llenar) else 0)
    return base


def asignar(nodo, x: int, y: int, w: int, h: int, mins: dict, objetivos: dict, salida: dict) -> dict:
    """Rectángulos en celdas {hoja: (x, y, w, h)} de un árbol dentro de (x, y, w, h). Lanza NoCabe."""
    if isinstance(nodo, str):
        salida[nodo] = (x, y, w, h)
        return salida
    eje, hijos = nodo
    largos = _repartir(hijos, w if eje == "x" else h, h if eje == "x" else w, mins, objetivos, eje)
    for hijo, n in zip(hijos, largos):
        if eje == "x":
            asignar(hijo, x, y, n, h, mins, objetivos, salida)
            x += n
        else:
            asignar(hijo, x, y, w, n, mins, objetivos, salida)
            y += n
    return salida


def piso_1(arbol, ancho: int, fondo_max: int, mins: dict, objetivos: dict) -> tuple[dict, int]:
    """Rectángulos del piso 1 y su fondo (celdas): el ancho es el del lote edificable; el fondo, el que da el área."""
    total = _objetivo(arbol, objetivos)
    fondo = max(math.ceil(total / ancho - 1e-9), _minimo(arbol, "y", mins))
    if fondo > fondo_max or _minimo(arbol, "x", mins) > ancho:
        raise NoCabe
    return asignar(arbol, 0, 0, ancho, fondo, mins, objetivos, {}), fondo


def espejo(rects: dict, ancho: int) -> dict:
    return {k: (ancho - x - w, y, w, h) for k, (x, y, w, h) in rects.items()}


def resta_escalera(r: tuple, k: tuple) -> list | None:
    """Rectángulo r menos la escalera k (dentro de r), en (x0, y0, x1, y1): 1 rectángulo, una L (2) o None si queda
    partido o en U (S3: a lo más una L por piso)."""
    ax, ay, bx, by = r
    kx0, ky0, kx1, ky1 = k
    izq, der, aba, arr = kx0 == ax, kx1 == bx, ky0 == ay, ky1 == by
    if izq and der:
        if aba == arr:
            return None
        return [(ax, ky1, bx, by)] if aba else [(ax, ay, bx, ky0)]
    if aba and arr:
        return [(kx1, ay, bx, by)] if izq else [(ax, ay, kx0, by)]
    if (izq or der) and (aba or arr):
        lado = (kx1, ay, bx, by) if izq else (ax, ay, kx0, by)
        resto = (kx0, ky1, kx1, by) if aba else (kx0, ay, kx1, ky0)
        return [lado, resto]
    return None


def huella_alta(piso1: dict, escalera: tuple, objetivo: float, muros1: dict, permitir_garaje: bool,
                humedos: list, pesos: dict, g: float):
    """Rectángulo del piso alto (celdas) sobre los ejes del piso 1: contiene la escalera (misma posición en los dos
    pisos), deja el privado en rectángulo o L, no pisa el garaje salvo `permitir_garaje` (E4) y elige el de menor
    costo: diferencia de área, muro alto sin muro debajo, habitable sobre el garaje y apilado (E3).
    Devuelve (rect, privado [rects], costo) o None."""
    todos = [r for rs in piso1.values() for r in rs]
    xs = sorted({v for r in todos for v in (r[0], r[2])})
    ys = sorted({v for r in todos for v in (r[1], r[3])})
    garaje = piso1.get("garaje", [])
    mejor = None
    for i, xa in enumerate(xs):
        for xb in xs[i + 1:]:
            if xa > escalera[0] or xb < escalera[2]:
                continue
            for yb in ys:
                if yb < escalera[3]:
                    continue
                for ya in range(0, escalera[1] + 1):
                    area = (xb - xa) * (yb - ya)
                    if not 0.8 * objetivo <= area <= 1.35 * objetivo:
                        continue
                    r = (xa, ya, xb, yb)
                    sobre_g = any(interseccion(r, q) for q in garaje)
                    if sobre_g and not permitir_garaje:
                        continue
                    privado = resta_escalera(r, escalera)
                    if privado is None:
                        continue
                    sin_muro = sum(largo(restar(t, muros1.get(k, []))) for k, t in bordes([r]).items()) * g
                    apila = any(interseccion(p, h) for p in privado for h in humedos)
                    costo = (abs(area - objetivo) / objetivo * 100 * pesos["area_pct"] + sin_muro * pesos["muro_alto_m"]
                             + pesos["sobre_garaje"] * sobre_g - pesos["apilar"] * apila)
                    clave = (round(costo, 6), r)
                    if mejor is None or clave < mejor[0]:
                        mejor = (clave, r, privado)
    return None if mejor is None else (mejor[1], mejor[2], mejor[0][0])
