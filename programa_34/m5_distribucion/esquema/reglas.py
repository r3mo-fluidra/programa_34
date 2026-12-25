"""Conexiones, descartes y puntaje de un esquema (reglas de Z1, S1–S12). Geometría en celdas enteras.

Descartan: las conexiones obligatorias (S4, con S1 servicio–social ≥ 2,7 m), S5 (garaje–privado), S10 (visitas sin
pasar por privado; evacuación del privado a la escalera o a lo común), S11 (entrada), un bloque partido y la huella
máxima del 02. S12 (movilidad reducida) no aplica: el contexto del 04 no trae ese dato (queda en `medido`).
Lo demás puntúa (sobre 100): diferencia de área, crujía sobre la luz, muro alto sin apoyo, forma (S3), implantación,
apilar (E3), habitable sobre el garaje (E4), circulación fuera de la meta y patio.
"""
from __future__ import annotations

from collections import deque

from programa_34.m5_distribucion.esquema.ejes import interseccion, largo

def compartido(ra: list, rb: list) -> tuple[int, tuple | None]:
    """Mayor tramo de borde compartido entre dos bloques (listas de rects en celdas): (largo, ((x0, y0), (x1, y1)))."""
    mejor, borde = 0, None
    for a in ra:
        for b in rb:
            for p, q in ((a[2], b[0]), (b[2], a[0])):
                if p == q:
                    lo, hi = max(a[1], b[1]), min(a[3], b[3])
                    if hi - lo > mejor:
                        mejor, borde = hi - lo, ((p, lo), (p, hi))
            for p, q in ((a[3], b[1]), (b[3], a[1])):
                if p == q:
                    lo, hi = max(a[0], b[0]), min(a[2], b[2])
                    if hi - lo > mejor:
                        mejor, borde = hi - lo, ((lo, p), (hi, p))
    return mejor, borde


def sobre_linea(rects: list, dir_: str, pos: int) -> tuple[int, tuple | None]:
    """Mayor tramo de los bloques sobre la línea exterior y = pos ('y') o x = pos ('x')."""
    mejor, borde = 0, None
    for r in rects:
        if dir_ == "y" and pos in (r[1], r[3]) and r[2] - r[0] > mejor:
            mejor, borde = r[2] - r[0], ((r[0], pos), (r[2], pos))
        if dir_ == "x" and pos in (r[0], r[2]) and r[3] - r[1] > mejor:
            mejor, borde = r[3] - r[1], ((pos, r[1]), (pos, r[3]))
    return mejor, borde


def conexiones(pisos: dict, huella1, ce, Conexion, entrantes=()) -> list:
    """Conexiones obligatorias y deseables. `pisos`: {piso: {bloque: [rects]}} en celdas; largos en metros."""
    g = ce.grilla_m
    cm = ce.conexion_min
    salida = []

    def entre(p, a, b, tipo, minimo, obligatoria=True):
        bs = pisos.get(p, {})
        if a not in bs or b not in bs:
            return None
        n, borde = compartido(bs[a], bs[b])
        c = Conexion(a, b, p, tipo, round(n * g, 3), minimo, obligatoria, borde)
        salida.append(c)
        return c

    def exterior(p, a, nombre, dir_, pos, tipo, minimo):
        n, borde = sobre_linea(pisos[p][a], dir_, pos)
        salida.append(Conexion(a, nombre, p, tipo, round(n * g, 3), minimo, True, borde))

    b1 = pisos[1]
    if entrantes and "entrada" in b1 and compartido(b1["entrada"], list(entrantes))[0]:   # escalón: la entrada
        n, borde = compartido(b1["entrada"], list(entrantes))                           # da al antejardín
        salida.append(Conexion("entrada", "via", 1, "principal", round(n * g, 3), cm["principal"], True, borde))
    else:
        exterior(1, "entrada", "via", "y", huella1[1], "principal", cm["principal"])
    if "garaje" in b1:
        exterior(1, "garaje", "via", "y", huella1[1], "porton", round(ce.garaje_frente_min_m, 2))
        entre(1, "garaje", "servicio", "interior", cm["interior"])
    # M6 (usuario, 2026-12-24): sin mudroom, el servicio es la lavandería con su puerta a la cocina (sin el borde S1)
    entre(1, "servicio", "social", "servicio_social", cm["interior"] if ce.sin_mudroom else cm["servicio_social"])
    entre(1, "entrada", "social", "interior", cm["interior"])
    n_f, b_f = sobre_linea(pisos[1]["social"], "y", huella1[3]) if "social" in pisos[1] else (0, None)
    libre = huella1[2] if any(r[0] == huella1[0] for r in b1.get("garaje", [])) else huella1[0]
    n_l, b_l = sobre_linea(pisos[1]["social"], "x", libre) if "social" in pisos[1] else (0, None)
    if entrantes and n_f == 0 and n_l:   # escalón con el privado en todo el fondo: lo social sale al retiro lateral
        salida.append(Conexion("social", "patio", 1, "patio", round(n_l * g, 3), cm["patio"], True, b_l))  # (E1)
    else:
        salida.append(Conexion("social", "patio", 1, "patio", round(n_f * g, 3), cm["patio"], True, b_f))
    if "flex" in b1:
        entre(1, "flex", "entrada", "interior", cm["interior"])
    if "escalera" in b1:   # la escalera llega a la entrada o a lo social: obligatoria la mejor de las dos
        cs = [c for c in (entre(1, "escalera", "entrada", "interior", cm["interior"], False),
                          entre(1, "escalera", "social", "interior", cm["interior"], False)) if c]
        if cs:
            max(cs, key=lambda c: (c.largo_m, c.b == "entrada")).obligatoria = True
            for c in cs:   # la que no se tocan no es una conexión corta (la U con su pie en la entrada)
                if not c.obligatoria and c.largo_m == 0:
                    salida.remove(c)
    if "privado" in b1:    # el ala privada del piso 1 con un acceso desde lo social o la entrada
        cs = [c for c in (entre(1, "privado", "entrada", "interior", cm["interior"], False),
                          entre(1, "privado", "social", "interior", cm["interior"], False),
                          entre(1, "privado", "escalera", "interior", cm["interior"], False)) if c]
        if cs:
            max(cs, key=lambda c: c.largo_m).obligatoria = True
    for p in sorted(pisos):
        if p > 1:
            entre(p, "escalera", "privado", "interior", cm["interior"])
    return salida


def _camino(pisos: dict, desde: str, hasta: str, evitar: set, minimo: int) -> bool:
    """Hay recorrido de bloques del piso 1 (bordes ≥ minimo celdas) de `desde` a `hasta` sin pasar por `evitar`."""
    bs = {k: v for k, v in pisos[1].items() if k not in evitar or k in (desde, hasta)}
    vistos, cola = {desde}, deque([desde])
    while cola:
        a = cola.popleft()
        if a == hasta:
            return True
        for b in bs:
            if b not in vistos and compartido(bs[a], bs[b])[0] >= minimo:
                vistos.add(b)
                cola.append(b)
    return False


def descartes(pisos: dict, conex: list, ce, huella1, huella_max_m2: float | None, entrantes=()) -> list:
    g = ce.grilla_m
    motivos = [f"conexion {c.a}-{c.b} {c.largo_m:g} < {c.minimo_m:g}" for c in conex if c.obligatoria and not c.cumple]
    b1 = pisos[1]
    if "garaje" in b1 and "privado" in b1 and compartido(b1["garaje"], b1["privado"])[0] > 0:
        motivos.append("S5 garaje comparte borde con privado")
    puerta = round(ce.conexion_min["interior"] / g + 0.4999)
    if "entrada" in b1 and "social" in b1 and not _camino(pisos, "entrada", "social", {"privado"}, puerta):
        motivos.append("S10 visitas entrada-social pasan por privado")
    ent = b1.get("entrada", [])
    area_ent = sum((r[2] - r[0]) * (r[3] - r[1]) for r in ent) * g * g
    lado_ent = max((min(r[2] - r[0], r[3] - r[1]) for r in ent), default=0) * g
    if area_ent < ce.entrada_min_m2 - 1e-6 or lado_ent < ce.entrada_lado_min_m - 1e-6:
        motivos.append(f"S11 entrada {area_ent:.2f} m2, lado {lado_ent:.1f}")
    for p, bs in pisos.items():
        for nombre, rs in bs.items():
            if len(rs) == 2 and compartido([rs[0]], [rs[1]])[0] == 0:
                motivos.append(f"bloque {nombre} del piso {p} partido")
    area1 = ((huella1[2] - huella1[0]) * (huella1[3] - huella1[1]) - sum((e[2] - e[0]) * (e[3] - e[1])
                                                                       for e in entrantes)) * g * g
    for e in entrantes:   # escalón: antejardín de al menos su fondo y su área
        if (e[3] - e[1]) * g < ce.entrante_lado_min_m - 1e-6 or \
                (e[2] - e[0]) * (e[3] - e[1]) * g * g < ce.entrante_area_min_m2 - 1e-6:
            motivos.append("escalón menor que su mínimo")
    if huella_max_m2 and area1 > huella_max_m2 + 1e-6:
        motivos.append(f"huella {area1:.1f} > huella_max {huella_max_m2:g}")
    return motivos


def forma(rects: list, lado_min: float, ce, nombre: str = "", lado_de: dict | None = None) -> list:
    """S3: avisos de forma de un bloque (lado mínimo de su programa y proporción). `proporcion_franja` da su propia
    proporción a los bloques que son franjas (escalera recta, vestíbulo-pasillo, servicio tras el garaje, G1/G5/G7).
    `lado_de`: {rect: lado mínimo} propio de algunas piezas (la franja social de B1, etapa 4)."""
    g = ce.grilla_m
    avisos = []
    tope = ce.proporcion_franja.get(nombre, ce.proporcion_max)
    for r in rects:
        a, b = sorted(((r[2] - r[0]) * g, (r[3] - r[1]) * g))
        minimo = (lado_de or {}).get(r, lado_min)
        if a < minimo - 1e-6:
            avisos.append(f"lado {a:.1f} < {minimo:g}")
        if b / a > tope + 1e-6 and len(rects) == 1:
            avisos.append(f"proporcion {b / a:.2f} > {tope:g}")
    return avisos


def sobre(rs_alto: list, rs_bajo: list) -> bool:
    return any(interseccion(a, b) for a in rs_alto for b in rs_bajo)


def puntaje(partes: dict, ce) -> float:
    p = ce.puntaje
    total = (p["area_pct"] * partes["area_pct"] + p["crujia_m"] * partes["crujia_exceso_m"]
             + p["muro_alto_m"] * partes["muro_alto_sin_apoyo_m"] + p["conexion"] * partes["conexiones_cortas"]
             + p["forma"] * partes["formas"] + p["implantacion"] * partes["implantacion"]
             + p["apilar"] * partes["apilar"] + p["sobre_garaje"] * partes["sobre_garaje"]
             + p["circulacion_pct"] * partes["circulacion_fuera_pct"] + p["patio"] * partes["patio"]
             + p.get("faltante_bloque_pct", 0) * partes.get("faltante_bloque_pct", 0))
    return round(max(0.0, 100.0 - total), 2)


__all__ = ["compartido", "conexiones", "descartes", "forma", "largo", "puntaje", "sobre", "sobre_linea"]
