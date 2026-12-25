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

from programa_34.m5_distribucion.esquema.ejes import bordes, interseccion, largo, restar, sobre_rects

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


def _de_medida(h, eje: str) -> bool:
    """La hoja fija (garaje, escalera), o la columna que la apila a lo largo de `eje` en x: su ancho es el de la
    hoja fija (etapa 4, 1c: al ensanchar la casa, el garaje no crece; crece lo demás)."""
    if isinstance(h, str):
        return h in FIJOS
    return eje == "x" and h[0] == "y" and "garaje" in h[1]


def _repartir(hijos, largo: int, perp: int, mins: dict, objetivos: dict, eje: str) -> list:
    mn = [_minimo(h, eje, mins) for h in hijos]
    obj = [_objetivo(h, objetivos) / perp for h in hijos]
    relleno = [isinstance(h, str) and h.endswith("*") for h in hijos]   # la parte en L toma lo que sobra
    medida = [not isinstance(h, str) and _de_medida(h, eje) for h in hijos]
    base = [m if (r or f) else max(m, round(o)) for m, o, r, f in zip(mn, obj, relleno, medida)]
    resto = largo - sum(base)
    if resto < 0 or not any(relleno):
        # quita (o pone) de a una celda donde más sobra (o falta) respecto del objetivo, sin bajar del mínimo
        paso = 1 if resto > 0 else -1
        while resto != 0:
            cand = [i for i in range(len(hijos)) if not relleno[i] and (paso > 0 or base[i] > mn[i])]
            if paso > 0:   # el garaje y la escalera tienen su medida: lo que sobra va a los otros si los hay
                cand = [i for i in cand if not _de_medida(hijos[i], eje)] or cand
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


def ranura_de(escalera: tuple, r: tuple, ancho: int, hall: int):
    """R2-A (usuario, 2026-12-23, noche): el rincón del piso alto detrás de la escalera en U, del lado al que llega
    (el fondo), de `ancho` celdas a lo largo de la escalera y desde `hall` celdas más allá de su llegada hasta el
    borde de la huella `r`. Pegado al lado de `r` que toca la escalera (o a su lado de afuera). None si no cabe un
    rincón de al menos `hall` celdas de fondo."""
    ex0, ey0, ex1, ey1 = escalera
    xa, ya, xb, yb = r
    if not ancho:
        return None
    if ey1 - ey0 >= ex1 - ex0:   # la escalera a lo largo del fondo: llega por su lado corto de atrás o de adelante
        atras = (yb - ey1) >= (ey0 - ya)
        y0, y1 = (ey1 + hall, yb) if atras else (ya, ey0 - hall)
        if ex1 == xb or ex1 - ancho >= xa and ex0 != xa:
            x0, x1 = ex1 - ancho, ex1
        else:
            x0, x1 = ex0, ex0 + ancho
        if x0 < xa or x1 > xb:
            return None
    else:
        atras = (xb - ex1) >= (ex0 - xa)
        x0, x1 = (ex1 + hall, xb) if atras else (xa, ex0 - hall)
        if ey1 == yb or ey1 - ancho >= ya and ey0 != ya:
            y0, y1 = ey1 - ancho, ey1
        else:
            y0, y1 = ey0, ey0 + ancho
        if y0 < ya or y1 > yb:
            return None
    if x1 - x0 < hall or y1 - y0 < hall:
        return None
    return (x0, y0, x1, y1)


def huella_alta(piso1: dict, escalera: tuple, objetivo: float, muros1: dict, permitir_garaje: bool,
                humedos: list, pesos: dict, g: float, brazo: int = 0, tolerancia: int = 0, base: tuple = (),
                ranura: tuple = (0, 0), ranura_obligada: bool = False, viga_max: int = 0, un_piso: int = 0,
                machon_max: int = 0):
    """Huella del piso alto (celdas) sobre los ejes del piso 1: un rectángulo que contiene la escalera (misma posición
    en los dos pisos), menos el garaje salvo `permitir_garaje` (E4). Así el piso alto puede envolver el garaje por
    encima de la entrada (decisión del usuario del 2026-12-22) en vez de quedarse corto. El privado (huella menos la
    escalera) queda en una sola pieza de hasta 3 rectángulos. Elige el de menor costo: diferencia de área, muro alto
    sin muro debajo, habitable sobre el garaje y apilado (E3).
    `base` (mutación, E2-D8): piezas del alto del min que la huella tiene que contener (el alto solo crece).
    `ranura` = (ancho, hall[, se puede tomar]) en celdas (R2-A, usuario 2026-12-23, noche): el rincón detrás de la escalera queda fuera
    del privado; la huella lo deja como techo o lo toma entero (estudio, loft): gana el área más cerca del objetivo.
    Con `ranura_obligada` (el programa trae un loft arriba) la huella lo toma siempre.
    `viga_max` (celdas; etapa 4, A1–A3 del usuario, 2026-12-24): si se da, todo muro del envolvente del alto va
    sobre un muro del piso 1, o sobre el dintel del garaje o una viga con machones (`apoyo_envolvente`).
    Devuelve (huella [rects], privado [rects], costo, ranura tomada o None) o None."""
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
    mejor = None
    for i, xa in enumerate(xs):
        for xb in xs[i + 1:]:
            if xa > escalera[0] or xb < escalera[2]:
                continue
            # usuario (2026-12-23, noche): el fondo del alto en cualquier línea de grilla detrás de la escalera, no
            # solo sobre un muro del piso 1 (lo que no cae sobre muro paga muro_alto_m: viga declarada)
            for yb in range(escalera[3], max(ys) + 1):
                for ya in range(0, escalera[1] + 1):
                    if (xb - xa) * (yb - ya) < 0.8 * objetivo:
                        continue
                    r = (xa, ya, xb, yb)
                    rn = ranura_de(escalera, r, ranura[0], ranura[1])
                    tomas = (True,) if ranura_obligada else (False, True) if len(ranura) < 3 or ranura[2] else (False,)
                    for toma in tomas if rn else (False,):
                        forma = [r]
                        if not permitir_garaje:
                            for q in garaje:
                                forma = restar_rect(forma, q)
                        if rn and not toma:   # techo: el rincón no se construye
                            forma = restar_rect(forma, rn)
                        c = _costo_alta(forma, rn if toma else None, rn, todos, base, garaje, escalera, objetivo,
                                        brazo, hall, tolerancia, muros1, humedos, pesos, g, viga_max, un_piso,
                                        piso1.get("social", []), max(ys), machon_max)
                        if c is None:
                            continue
                        clave = (round(c[0], 6), r, toma)
                        if mejor is None or clave < mejor[0]:
                            mejor = (clave, forma, c[1], rn if toma else None)
    return None if mejor is None else (mejor[1], mejor[2], mejor[0][0], mejor[3])


def apoyo_envolvente(k, a, b, garaje, social, fondo1, viga_max, un_piso, muros1=None, machon_max=0):
    """Cómo se apoya un tramo del envolvente del alto que no cae sobre un borde de bloque del piso 1 (etapa 4,
    usuario 2026-12-24), o None si no se puede:
    - {'tipo': 'dintel_garaje'}: A2, sobre el garaje y de hasta `viga_max`;
    - {'tipo': 'viga', 'apoyos': [...], 'machones': [...]}: sobre lo social (el fondo del alto deja detrás una parte
      de un piso de al menos `un_piso`), con tramos de hasta `viga_max` entre apoyos: muros del piso 1 que tocan la
      línea o machones (prolongación de un muro existente por su línea hasta la viga, de hasta `machon_max`, dentro
      de lo social). No se agrega ningún muro que corte lo social."""
    dir_, pos = k
    if garaje and b - a <= viga_max and sobre_rects(dir_, pos, a, b, list(garaje)):
        return {"tipo": "dintel_garaje"}
    if not sobre_rects(dir_, pos, a, b, list(social)):
        return None
    if dir_ == "y" and un_piso and fondo1 - pos < un_piso:
        return None
    muros1 = muros1 or {}
    otro = "x" if dir_ == "y" else "y"

    def apoyo(t):   # (largo del machón, tramo del machón o None) del apoyo en t, o None
        if any(c <= t <= d for c, d in muros1.get(k, [])):   # un muro del piso 1 por la misma línea llega a t
            return (0, None)
        mejor = None
        for c, d in muros1.get((otro, t), []):
            if c <= pos <= d:
                return (0, None)
            lado = (d, pos) if d < pos else (pos, c)
            n = lado[1] - lado[0]
            if machon_max and n <= machon_max and sobre_rects(otro, t, lado[0], lado[1], list(social)) \
                    and (mejor is None or n < mejor[0]):
                mejor = (n, (otro, t, lado[0], lado[1]))
        return mejor

    if apoyo(a) is None or apoyo(b) is None or apoyo(a)[0] or apoyo(b)[0]:
        return None   # las puntas, sobre muro
    apoyos, machones, cur = [a], [], a
    while b - cur > viga_max:
        cand = [(t, apoyo(t)) for t in range(cur + viga_max, cur, -1)]
        cand = [(t, ap) for t, ap in cand if ap is not None]
        if not cand:
            return None
        # el más lejos que llega; entre los que quedan a una celda de él, el de machón más corto
        lejos = cand[0][0]
        t, ap = min((x for x in cand if lejos - x[0] <= 1), key=lambda x: (x[1][0], -x[0]))
        apoyos.append(t)
        if ap[1]:
            machones.append(ap[1])
        cur = t
    apoyos.append(b)
    return {"tipo": "viga", "apoyos": apoyos, "machones": machones}


def _costo_alta(forma, tomada, rn, todos, base, garaje, escalera, objetivo, brazo, hall, tolerancia, muros1, humedos,
                pesos, g, viga_max=0, un_piso=0, social=(), fondo1=0, machon_max=0):
    """(costo, privado) de una huella alta candidata, o None si no sirve (ver huella_alta)."""
    from programa_34.m5_distribucion.esquema.ejes import contornos
    area = sum((a[2] - a[0]) * (a[3] - a[1]) for a in forma)
    if not 0.8 * objetivo <= area <= 1.2 * objetivo or not conexa(forma):
        return None
    # usuario (2026-12-23, G2): el alto no vuela sobre el porche ni otro vacío del piso 1
    vuela = forma
    for q in todos:
        vuela = restar_rect(vuela, q)
    if vuela:
        return None
    if base and not _cubre(forma, base):
        return None
    sobre_g = any(interseccion(a, q) for a in forma for q in garaje)
    privado = restar_rect(forma, escalera)
    if tomada:
        privado = restar_rect(privado, tomada)
    # con la ranura el privado es una L más el hall de llegada (hasta 4 piezas)
    if not conexa(privado) or len(privado) > (4 if rn else 3):
        return None
    sala = (rn,) if rn else ()
    if brazo and delgado(privado, brazo, hall + sala) > tolerancia:   # opción (a): sin brazos angostos
        return None
    sueltos = [(k, s) for k, t in contornos({"alto": forma}).items() for s in restar(t, muros1.get(k, []))]
    if viga_max and any(apoyo_envolvente(k, a, b, garaje, social, fondo1, viga_max, un_piso, muros1, machon_max)
                        is None for k, (a, b) in sueltos):   # A1 y viga con machón: el envolvente, siempre apoyado
        return None
    sin_muro = largo([s for _, s in sueltos]) * g
    apila = any(interseccion(p, h) for p in privado for h in humedos)
    faltante = max(0.0, objetivo - area) / objetivo * 100   # opción (a): faltar cuesta más que sobrar
    costo = (abs(area - objetivo) / objetivo * 100 * pesos["area_pct"]
             + faltante * pesos.get("faltante_alto_pct", 0) + sin_muro * pesos["muro_alto_m"]
             + pesos["sobre_garaje"] * sobre_g - pesos["apilar"] * apila)
    return costo, privado
