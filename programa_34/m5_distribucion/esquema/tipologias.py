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
    # usuario (2026-12-23, G2 de las referencias): la puerta principal escalonada detrás de un porche (`entrante`)
    # junto al garaje, en vez de un vestíbulo largo
    "fondo_l_porche": ("y", [("x", [("y", ["garaje", "servicio"]), ("y", ["entrante", "EG", "social*"])]), "social"]),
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
    # casa escalonada (usuario, 2026-12-23): el garaje sale al frente y el escalón lo absorbe un antejardín delante
    # de la entrada (`entrante`, hoja vacía que queda fuera de la huella); el servicio detrás del garaje, en su misma
    # banda; lo social del otro lado y en L detrás del servicio (`social*`, la cocina: L sala–comedor–cocina en
    # planta abierta); el privado ocupa todo el fondo (el servicio toca lo social por la cocina)
    "ala_fondo_escalonada": ("y", [("x", [("y", ["garaje", "servicio", "social*"]),
                                          ("y", ["entrante", "EG", "social"])]), "privado"]),
}
VACIOS = ("entrante",)
FIJOS = ("garaje", "escalera")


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
            if paso > 0:   # el garaje y la escalera tienen su medida: lo que sobra va a los otros si los hay
                cand = [i for i in cand if hijos[i] not in FIJOS] or cand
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
    """Rectángulos del piso 1 y su fondo (celdas): el ancho es el del lote edificable; el fondo, el que da el área.
    Si los mínimos de una franja dejan al privado o a lo social bajo su área, se les sube el objetivo (solo a ellos)
    y se vuelve a repartir, hasta 6 veces."""
    obj = dict(objetivos)
    primero = None
    for _ in range(7):
        total = _objetivo(arbol, obj)
        fondo = max(math.ceil(total / ancho - 1e-9), _minimo(arbol, "y", mins))
        if fondo > fondo_max or _minimo(arbol, "x", mins) > ancho:
            if primero is None:
                raise NoCabe
            return primero
        hs = asignar(arbol, 0, 0, ancho, fondo, mins, obj, {})
        primero = primero or (hs, fondo)
        cortos = {k: objetivos[k] / (w * h) for k, (_, _, w, h) in hs.items()
                  if k.rstrip("^!") in ("privado", "social") and not k.endswith("*")
                  and w * h < 0.97 * objetivos[k]}
        if not cortos:
            return hs, fondo
        for k, f in cortos.items():
            obj[k] *= f
    return primero


def espejo(rects: dict, ancho: int) -> dict:
    return {k: (ancho - x - w, y, w, h) for k, (x, y, w, h) in rects.items()}


def restar_rect(rs: list, q: tuple) -> list:
    """Rectángulos `rs` menos el rectángulo `q` (todo en (x0, y0, x1, y1)), en piezas que no se solapan."""
    salida = []
    for r in rs:
        if not interseccion(r, q):
            salida.append(r)
            continue
        x0, y0, x1, y1 = r
        qx0, qy0, qx1, qy1 = max(x0, q[0]), max(y0, q[1]), min(x1, q[2]), min(y1, q[3])
        piezas = [(x0, y0, x1, qy0), (x0, qy1, x1, y1), (x0, qy0, qx0, qy1), (qx1, qy0, x1, qy1)]
        salida.extend(p for p in piezas if p[2] > p[0] and p[3] > p[1])
    return fusionar(salida)


def fusionar(rs: list) -> list:
    """Une de a pares los rectángulos que comparten un lado entero, hasta que no quede ninguno por unir."""
    rs = list(rs)
    cambio = True
    while cambio:
        cambio = False
        for i, a in enumerate(rs):
            for j in range(i + 1, len(rs)):
                b = rs[j]
                u = None
                if a[1] == b[1] and a[3] == b[3] and (a[2] == b[0] or b[2] == a[0]):
                    u = (min(a[0], b[0]), a[1], max(a[2], b[2]), a[3])
                elif a[0] == b[0] and a[2] == b[2] and (a[3] == b[1] or b[3] == a[1]):
                    u = (a[0], min(a[1], b[1]), a[2], max(a[3], b[3]))
                if u:
                    rs[i] = u
                    del rs[j]
                    cambio = True
                    break
            if cambio:
                break
    return sorted(rs)


def conexa(rs: list) -> bool:
    """True si las piezas forman una sola figura (cada una comparte un tramo de lado con otra)."""
    if not rs:
        return False
    vistos, pila = {0}, [0]
    while pila:
        a = rs[pila.pop()]
        for j, b in enumerate(rs):
            if j not in vistos and _contacto(a, b):
                vistos.add(j)
                pila.append(j)
    return len(vistos) == len(rs)


def _contacto(a, b) -> bool:
    if a[2] == b[0] or b[2] == a[0]:
        return min(a[3], b[3]) > max(a[1], b[1])
    if a[3] == b[1] or b[3] == a[1]:
        return min(a[2], b[2]) > max(a[0], b[0])
    return False


def delgado(rs: list, b: int, hall: tuple = ()) -> int:
    """Celdas de `rs` que no cubre ningún cuadrado de `b` × `b` celdas metido entero en `rs` (brazos angostos). Las
    celdas de los rectángulos `hall` no cuentan (el hall de llegada de la escalera, G9)."""
    celdas_ = {(x, y) for r in rs for x in range(r[0], r[2]) for y in range(r[1], r[3])}
    libres = {(x, y) for r in hall for x in range(r[0], r[2]) for y in range(r[1], r[3])}
    cubiertas = set()
    for (x, y) in celdas_:
        cuadro = {(x + i, y + j) for i in range(b) for j in range(b)}
        if cuadro <= celdas_:
            cubiertas |= cuadro
    return len(celdas_ - cubiertas - libres)


def _cubre(forma: list, base: tuple) -> bool:
    """True si las piezas (sin solaparse) de `forma` cubren entero cada rectángulo de `base`."""
    for q in base:
        dentro = sum((min(a[2], q[2]) - max(a[0], q[0])) * (min(a[3], q[3]) - max(a[1], q[1]))
                     for a in forma if interseccion(a, q))
        if dentro < (q[2] - q[0]) * (q[3] - q[1]):
            return False
    return True


def huella_alta(piso1: dict, escalera: tuple, objetivo: float, muros1: dict, permitir_garaje: bool,
                humedos: list, pesos: dict, g: float, brazo: int = 0, tolerancia: int = 0, base: tuple = ()):
    """Huella del piso alto (celdas) sobre los ejes del piso 1: un rectángulo que contiene la escalera (misma posición
    en los dos pisos), menos el garaje salvo `permitir_garaje` (E4). Así el piso alto puede envolver el garaje por
    encima de la entrada (decisión del usuario del 2026-12-22) en vez de quedarse corto. El privado (huella menos la
    escalera) queda en una sola pieza de hasta 3 rectángulos. Elige el de menor costo: diferencia de área, muro alto
    sin muro debajo, habitable sobre el garaje y apilado (E3).
    `base` (mutación, E2-D8): piezas del alto del min que la huella tiene que contener (el alto solo crece).
    Devuelve (huella [rects], privado [rects], costo) o None."""
    from programa_34.m5_distribucion.esquema.ejes import contornos
    todos = [r for rs in piso1.values() for r in rs]
    xs = sorted({v for r in todos for v in (r[0], r[2])})
    ys = sorted({v for r in todos for v in (r[1], r[3])})
    garaje = piso1.get("garaje", [])
    # E6 (referencias, G9): delante de cada punta de la escalera, a lo ancho de ella y hasta `brazo` de fondo, va el
    # hall de llegada; ahí una pieza angosta no es un brazo inservible
    ex0, ey0, ex1, ey1 = escalera
    if ey1 - ey0 >= ex1 - ex0:
        hall = ((ex0, ey1, ex1, ey1 + brazo), (ex0, ey0 - brazo, ex1, ey0))
    else:
        hall = ((ex1, ey0, ex1 + brazo, ey1), (ex0 - brazo, ey0, ex0, ey1))
    largo_e, ancho_e = max(ex1 - ex0, ey1 - ey0), min(ex1 - ex0, ey1 - ey0)
    if largo_e >= 2 * ancho_e:   # escalera recta (usuario, 2026-12-23): el paso a su lado, de su ancho, es pasillo
        if ey1 - ey0 >= ex1 - ex0:
            hall += ((ex1, ey0, ex1 + ancho_e, ey1), (ex0 - ancho_e, ey0, ex0, ey1))
        else:
            hall += ((ex0, ey1, ex1, ey1 + ancho_e), (ex0, ey0 - ancho_e, ex1, ey0))
    mejor = None
    for i, xa in enumerate(xs):
        for xb in xs[i + 1:]:
            if xa > escalera[0] or xb < escalera[2]:
                continue
            for yb in ys:
                if yb < escalera[3]:
                    continue
                for ya in range(0, escalera[1] + 1):
                    if (xb - xa) * (yb - ya) < 0.8 * objetivo:
                        continue
                    r = (xa, ya, xb, yb)
                    forma = [r]
                    if not permitir_garaje:
                        for q in garaje:
                            forma = restar_rect(forma, q)
                    area = sum((a[2] - a[0]) * (a[3] - a[1]) for a in forma)
                    if not 0.8 * objetivo <= area <= 1.2 * objetivo or not conexa(forma):
                        continue
                    # usuario (2026-12-23, G2): el alto no vuela sobre el porche ni otro vacío del piso 1
                    vuela = forma
                    for q in todos:
                        vuela = restar_rect(vuela, q)
                    if vuela:
                        continue
                    if base and not _cubre(forma, base):
                        continue
                    sobre_g = any(interseccion(a, q) for a in forma for q in garaje)
                    privado = restar_rect(forma, escalera)
                    if not conexa(privado) or len(privado) > 3:
                        continue
                    if brazo and delgado(privado, brazo, hall) > tolerancia:   # opción (a): sin brazos angostos
                        continue
                    sin_muro = sum(largo(restar(t, muros1.get(k, [])))
                                   for k, t in contornos({"alto": forma}).items()) * g
                    apila = any(interseccion(p, h) for p in privado for h in humedos)
                    faltante = max(0.0, objetivo - area) / objetivo * 100   # opción (a): faltar cuesta más que sobrar
                    costo = (abs(area - objetivo) / objetivo * 100 * pesos["area_pct"]
                             + faltante * pesos.get("faltante_alto_pct", 0) + sin_muro * pesos["muro_alto_m"]
                             + pesos["sobre_garaje"] * sobre_g - pesos["apilar"] * apila)
                    clave = (round(costo, 6), r)
                    if mejor is None or clave < mejor[0]:
                        mejor = (clave, forma, privado)
    return None if mejor is None else (mejor[1], mejor[2], mejor[0][0])
