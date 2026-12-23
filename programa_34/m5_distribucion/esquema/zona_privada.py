"""Módulo de la zona privada (etapa Z3 de doc/plan_m5_zonas_ejes.md, decisiones Z3-2 a Z3-8): llena el bloque
`privado` de un piso del esquema con su pasillo y sus recintos, en el formato de planta del 05.

Cómo (sin azar):
1. El pasillo (`pasillo_ancho_m`, 1,07 m) nace en el acceso del ala (la llegada de la escalera o la puerta del ala de
   1 piso) y entra perpendicular a su borde; puede girar una vez (dos tramos) para llegar a un brazo del bloque.
   Largo total ≤ `pasillo_max_m`.
2. Lo que queda más allá del último tramo es el **remate**: ahí va la suite (dormitorio principal con su baño y su
   vestier), al extremo más lejos del acceso (Z3-6).
3. A cada lado de cada tramo, una **banda** de recintos que abren al pasillo; los dormitorios van en bandas con
   fachada (Z3-1, S6), los húmedos y el closet donde quede. Cada recinto ocupa todo el fondo de su banda y se reparte
   el largo según su área, dentro de sus lados mínimos y su proporción (Z3-4).
4. Lo que no es pasillo, remate ni banda es **sobrante** (puntúa en contra).
5. Se prueban los desfases, largos y giros posibles y gana el de mejor puntaje; los que pasan la circulación máxima,
   el largo de pasillo o dejan la suite sin la fachada que pide el 04 se descartan (Z3-3, Z3-6).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import copy

from programa_34.m5_distribucion.esquema.tipologias import fusionar, restar_rect

R = 3   # decimales de las coordenadas


def _r(v: float) -> float:
    return round(v + 0.0, R)


def _rect(x0, y0, x1, y1) -> tuple:
    return (_r(min(x0, x1)), _r(min(y0, y1)), _r(max(x0, x1)), _r(max(y0, y1)))


def _area(r) -> float:
    return (r[2] - r[0]) * (r[3] - r[1])


def _inter(a, b):
    x0, y0, x1, y1 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    return (x0, y0, x1, y1) if x1 - x0 > 1e-6 and y1 - y0 > 1e-6 else None


def _dentro(r, rects) -> bool:
    """r cae entero dentro de la unión de `rects` (se resta y se mira si queda algo)."""
    resto = [r]
    for q in rects:
        resto = restar_rect(resto, q)
    return sum(_area(x) for x in resto) < 1e-4


def _borde_comun(a, b) -> tuple | None:
    """Tramo compartido ((x0, y0), (x1, y1)) entre dos rectángulos que se tocan por un lado, o None."""
    for xa in (a[0], a[2]):
        for xb in (b[0], b[2]):
            if abs(xa - xb) < 1e-6 and ((xa == a[2]) != (xb == b[2]) or a[0] == b[2] or a[2] == b[0]):
                lo, hi = max(a[1], b[1]), min(a[3], b[3])
                if hi - lo > 1e-6 and (abs(a[2] - b[0]) < 1e-6 or abs(b[2] - a[0]) < 1e-6):
                    return ((xa, lo), (xa, hi))
    for ya in (a[1], a[3]):
        for yb in (b[1], b[3]):
            if abs(ya - yb) < 1e-6:
                lo, hi = max(a[0], b[0]), min(a[2], b[2])
                if hi - lo > 1e-6 and (abs(a[3] - b[1]) < 1e-6 or abs(b[3] - a[1]) < 1e-6):
                    return ((lo, ya), (hi, ya))
    return None


def _largo_tramo(t) -> float:
    (x0, y0), (x1, y1) = t
    return abs(x1 - x0) + abs(y1 - y0)


@dataclass
class ResultadoZona:
    """Una zona llena: recintos y circulación en el formato de planta del 05 (rect_m en metros)."""
    bloque: str
    piso: int
    recintos: list = field(default_factory=list)      # [{"id", "rect_m"}]
    circulacion: list = field(default_factory=list)   # [rect_m]
    sobrante: list = field(default_factory=list)      # [rect_m]
    puertas: list = field(default_factory=list)       # [{"entre": [a, b], "tramo", "abre_hacia"}]
    medido: dict = field(default_factory=dict)
    fallas: list = field(default_factory=list)
    puntaje: float = 0.0

    @property
    def valida(self) -> bool:
        return not self.fallas

    def a_dict(self) -> dict:
        return {"bloque": self.bloque, "piso": self.piso, "recintos": self.recintos,
                "circulacion": {"rects_m": self.circulacion}, "sobrante": {"rects_m": self.sobrante},
                "puertas": self.puertas, "medido": self.medido, "fallas": list(self.fallas),
                "puntaje": self.puntaje}


# --- datos --------------------------------------------------------------------------------------------------------

DORMITORIOS = ("dorm", "dorm_principal", "dorm_huespedes", "estudio")
SUITE = ("bano_principal", "vestier", "bano_vestier")
HUMEDOS = ("bano", "bano_principal", "bano_vestier", "lavanderia", "medio_bano", "lavanderia_mudroom")


def datos_zona(esquema_cfg: dict) -> dict:
    z = esquema_cfg.get("zona_privada") or {}
    return {
        "pasillo": float(z.get("pasillo_ancho_m", 1.07)), "pasillo_max": float(z.get("pasillo_max_m", 8.0)),
        "circ_max_pct": float(z.get("circulacion_max_pct", 20)), "puerta_lado": float(z.get("puerta_lado_m", 1.06)),
        "minimos": {k: tuple(float(x) for x in v) for k, v in (z.get("minimos_m") or {}).items()},
        "prop_dorm": float(z.get("proporcion_max_dormitorio", 1.5)), "prop": float(z.get("proporcion_max", 2.5)),
        "paso": float(z.get("paso_m", 0.3)), "fachada_min": float(z.get("fachada_dormitorio_min_m", 1.5)),
        "bano_dist_max": float(z.get("bano_a_dormitorio_max_m", 3.0)), "eje_tol": float(z.get("eje_tolerancia_m", 0.3)),
        "pesos": {k: float(v) for k, v in (z.get("puntaje") or {}).items()},
    }


@dataclass
class Recinto:
    id: str
    tipo: str
    area: float
    corto: float          # lado mínimo
    largo: float          # lado largo mínimo
    prop: float           # proporción máxima
    clase: str            # suite | dormitorio | humedo | otro


def _recintos(bloque, ctx, dz) -> list:
    salida = []
    for eid in bloque.espacios:
        e = ctx.espacios[eid]
        t = e.tipo
        corto, largo = dz["minimos"].get(t, (e.lado_min_m, e.lado_min_m))
        corto = max(corto, min(e.lado_min_m, largo))
        if t == "dorm_principal" or t in SUITE:
            clase = "suite"
        elif t in DORMITORIOS or ctx.exige_fachada(e):
            clase = "dormitorio"
        elif t in HUMEDOS:
            clase = "humedo"
        else:
            clase = "otro"
        prop = dz["prop_dorm"] if clase == "dormitorio" or t == "dorm_principal" else dz["prop"]
        salida.append(Recinto(eid, t, e.area_m2, corto, max(largo, corto), prop, clase))
    return salida


def _rango_largo(r: Recinto, fondo: float, puerta: float | None) -> tuple | None:
    """(mínimo, máximo) del largo de `r` en una banda de `fondo` (todo el fondo es suyo), o None si no cabe."""
    lo_lados = r.corto if fondo >= r.largo - 1e-6 else r.largo
    if fondo < r.corto - 1e-6:
        return None
    lo = max(lo_lados, fondo / r.prop, puerta or 0.0, 0.6)
    hi = r.prop * fondo
    return (lo, hi) if lo <= hi + 1e-6 else None


# --- geometría del pasillo, el remate y las bandas ------------------------------------------------------------------

def _tramo(eje: str, signo: int, inicio: float, cruce: tuple, largo: float) -> tuple:
    a, b = inicio, inicio + signo * largo
    return _rect(a, cruce[0], b, cruce[1]) if eje == "x" else _rect(cruce[0], a, cruce[1], b)


def _franja_max(base: tuple, eje: str, signo: int, poli: list, ocupado: list, paso: float, tope: float = 30.0):
    """Mayor franja que nace en el lado `base` = (desde, hasta, coord) y crece en `eje` hacia `signo`, toda dentro
    del polígono y sin pisar lo ocupado. Devuelve (rect, fondo) o None. Lo que cabe es un prefijo del fondo y su
    final cae en un borde del polígono o de lo ocupado: se prueban esos bordes en orden."""
    desde, hasta, c = base
    k0, k1 = (0, 2) if eje == "x" else (1, 3)
    cand = sorted({v for q in poli + ocupado for v in (q[k0], q[k1]) if 1e-6 < signo * (v - c) <= tope + 1e-6},
                  key=lambda v: signo * (v - c))
    mejor = None
    for v in cand:
        r = _rect(c, desde, v, hasta) if eje == "x" else _rect(desde, c, hasta, v)
        if not _dentro(r, poli) or any(_inter(r, o) for o in ocupado):
            break
        mejor = r
    return (mejor, _r((mejor[2] - mejor[0]) if eje == "x" else (mejor[3] - mejor[1]))) if mejor else None


def _limite(r, eje, signo, poli, ocupado):
    """Extiende r en `eje`/`signo` hasta el primer borde de polígono u ocupado (coordenadas candidatas)."""
    coords = sorted({v for q in poli + ocupado for v in ((q[0], q[2]) if eje == "x" else (q[1], q[3]))})
    if eje == "x":
        fijo = r[0] if signo > 0 else r[2]
        cand = [c for c in coords if (c > r[2] + 1e-6 if signo > 0 else c < r[0] - 1e-6)]
    else:
        fijo = r[1] if signo > 0 else r[3]
        cand = [c for c in coords if (c > r[3] + 1e-6 if signo > 0 else c < r[1] - 1e-6)]
    cand = sorted(cand, key=lambda c: abs(c - fijo))
    mejor = r
    for c in cand:
        q = (_rect(fijo, r[1], c, r[3]) if eje == "x" else _rect(r[0], fijo, r[2], c))
        if _dentro(q, poli) and not any(_inter(q, o) for o in ocupado):
            mejor = q
        else:
            break
    return mejor


def _exterior(segmento: tuple, otros_bloques: list) -> float:
    """Largo de `segmento` que no toca otro bloque del mismo piso (fachada)."""
    (x0, y0), (x1, y1) = segmento
    hor = abs(y0 - y1) < 1e-6
    a, b = (min(x0, x1), max(x0, x1)) if hor else (min(y0, y1), max(y0, y1))
    tapado = []
    for q in otros_bloques:
        if hor and (abs(q[1] - y0) < 1e-6 or abs(q[3] - y0) < 1e-6):
            lo, hi = max(a, q[0]), min(b, q[2])
        elif not hor and (abs(q[0] - x0) < 1e-6 or abs(q[2] - x0) < 1e-6):
            lo, hi = max(a, q[1]), min(b, q[3])
        else:
            continue
        if hi > lo:
            tapado.append((lo, hi))
    tapado.sort()
    libre, cur = 0.0, a
    for lo, hi in tapado:
        if lo > cur:
            libre += lo - cur
        cur = max(cur, hi)
    return libre + max(0.0, b - cur)


def _lados(r) -> list:
    x0, y0, x1, y1 = r
    return [((x0, y0), (x1, y0)), ((x0, y1), (x1, y1)), ((x0, y0), (x0, y1)), ((x1, y0), (x1, y1))]


def _fachada(r, otros) -> float:
    return max(_exterior(s, otros) for s in _lados(r))


# --- un candidato -------------------------------------------------------------------------------------------------

def _candidato(poli, otros, acceso_tramo, entra, recintos, dz, legs, ctx, huella_piso, ejes):
    """Llena el bloque con un pasillo de tramos `legs` = [(eje, signo, cruce, largo)]. Devuelve ResultadoZona."""
    w = dz["pasillo"]
    tramos = []
    (ax0, ay0), (ax1, ay1) = acceso_tramo
    eje1, s1, cruce1, l1 = legs[0]
    inicio = ax0 if eje1 == "x" else ay0
    t1 = _tramo(eje1, s1, inicio, cruce1, l1)
    tramos.append(t1)
    fin = inicio + s1 * l1
    if len(legs) > 1:
        eje2, s2, _, l2 = legs[1]
        # el segundo tramo nace del costado del primero, en su último ancho de pasillo
        cruce2 = (fin - s1 * w, fin) if s1 > 0 else (fin, fin + w)
        lado = cruce1[1] if s2 > 0 else cruce1[0]
        t2 = _tramo(eje2, s2, lado, (min(cruce2), max(cruce2)), l2)
        tramos.append(t2)
    for t in tramos:
        if not _dentro(t, poli):
            return None
    ocupado = list(tramos)
    # remate: más allá del último tramo, a lo ancho
    eje_f, s_f = (legs[-1][0], legs[-1][1])
    ult = tramos[-1]
    if eje_f == "x":
        base = (ult[1], ult[3], ult[2] if s_f > 0 else ult[0])
    else:
        base = (ult[0], ult[2], ult[3] if s_f > 0 else ult[1])
    remate = None
    fm = _franja_max(base, eje_f, s_f, poli, ocupado, dz["paso"])
    if fm:
        r0, _ = fm
        # ensanchar el remate hacia los costados mientras quepa
        for lado_ in (-1, 1):
            otro = "y" if eje_f == "x" else "x"
            borde = (r0[0], r0[2], r0[1] if lado_ < 0 else r0[3]) if otro == "y" else (r0[1], r0[3], r0[0] if lado_ < 0 else r0[2])
            ext = _franja_max(borde, otro, lado_, poli, ocupado + [r0], dz["paso"])
            if ext:
                r0 = _rect(min(r0[0], ext[0][0]), min(r0[1], ext[0][1]), max(r0[2], ext[0][2]), max(r0[3], ext[0][3]))
        remate = r0
        ocupado.append(remate)
    # bandas a cada lado de cada tramo
    bandas = []   # (rect, tramo_puerta, fondo, eje_largo)
    orden_t = sorted(range(len(tramos)), key=lambda k: -max(tramos[k][2] - tramos[k][0], tramos[k][3] - tramos[k][1]))
    for t, (eje, s, _, _) in [(tramos[k], legs[k]) for k in orden_t]:   # el tramo largo reparte primero
        otro = "y" if eje == "x" else "x"
        for lado_ in (-1, 1):
            if otro == "y":
                base = (t[0], t[2], t[1] if lado_ < 0 else t[3])
            else:
                base = (t[1], t[3], t[0] if lado_ < 0 else t[2])
            fm = _franja_max(base, otro, lado_, poli, ocupado, dz["paso"])
            if fm and fm[1] >= 0.6:
                rb, fondo = fm
                puerta = _borde_comun(rb, t)
                if puerta and _largo_tramo(puerta) >= dz["puerta_lado"] - 1e-6:
                    bandas.append((rb, puerta, fondo, eje))
                    ocupado.append(rb)
    resto = [r for r in poli]
    for o in ocupado:
        resto = restar_rect(resto, o)
    resto = [r for r in fusionar([_rect(*r) for r in resto]) if _area(r) > 1e-3]
    rects, sobrante, fallas = _repartir(tramos, remate, bandas, resto, recintos, dz, entra, otros, ctx, huella_piso,
                                       ejes, eje_f, s_f, legs)
    return {"tramos": tramos, "remate": remate, "rects": rects, "sobrante": sobrante, "fallas": fallas, "legs": legs}


def _orden_largo(r, eje):
    return (r[0], r[2]) if eje == "x" else (r[1], r[3])


def _repartir(tramos, remate, bandas, resto, recintos, dz, entra, otros, ctx, huella_piso, ejes, eje_f, s_f, legs):
    """Reparte los recintos en el remate y las bandas. La suite (principal + baño + vestier) va junta: en el remate
    (el principal cubre la llegada del pasillo) o al extremo lejano de una banda; los dormitorios en bandas con
    fachada; húmedos y closet donde quepan. Devuelve (rects, sobrante, fallas)."""
    suite = [r for r in recintos if r.clase == "suite"]
    principal = next((r for r in suite if r.tipo == "dorm_principal"), suite[0] if suite else None)
    sats = [r for r in suite if r is not principal]
    demas = [r for r in recintos if r.clase != "suite"]
    rects: dict = {}
    fallas: list = []
    sobrante = list(resto)
    zonas = []
    for rb, puerta, fondo, eje in bandas:
        L = (rb[2] - rb[0]) if eje == "x" else (rb[3] - rb[1])
        lejos = [s for s in _lados(rb) if not _borde_comun_seg(s, puerta)]
        fach = max((_exterior(s, otros) for s in lejos), default=0.0)
        c = ((rb[0] + rb[2]) / 2, (rb[1] + rb[3]) / 2)
        zonas.append({"tipo": "banda", "rect": rb, "eje": eje, "fondo": fondo, "L": L, "fachada": fach,
                      "dist": abs(c[0] - entra[0]) + abs(c[1] - entra[1]), "rec": [], "suite": False})
    rem = None
    if remate:
        otro = "y" if eje_f == "x" else "x"
        fondo_r = (remate[2] - remate[0]) if eje_f == "x" else (remate[3] - remate[1])
        a, b = _orden_largo(remate, otro)
        pa, pb = _orden_largo(tramos[-1], otro)
        rem = {"rect": remate, "eje": otro, "fondo": fondo_r, "a": a, "b": b, "pa": pa, "pb": pb}

    def tira(zona_rect, eje, desde, largos_orden):
        cur = desde
        for r, l in largos_orden:
            rr = _rect(cur, zona_rect[1], cur + l, zona_rect[3]) if eje == "x" else \
                _rect(zona_rect[0], cur, zona_rect[2], cur + l)
            rects[r.id] = rr
            cur += l
        return cur

    # 1. la suite
    puesta = False
    if principal and rem:
        fondo = rem["fondo"]
        rng = {r.id: _rango_largo(r, fondo, None) for r in suite}
        if all(rng.values()):
            objs = {r.id: min(max(r.area / fondo, rng[r.id][0]), rng[r.id][1]) for r in suite}
            izq_cap, der_cap = rem["pa"] - rem["a"], rem["b"] - rem["pb"]
            izq, der = [], []
            for s_ in sorted(sats, key=lambda r: -objs[r.id]):
                si = sum(objs[x.id] for x in izq) + objs[s_.id]
                sd = sum(objs[x.id] for x in der) + objs[s_.id]
                if si <= izq_cap + 1e-6 and (si <= sd or sd > der_cap + 1e-6):
                    izq.append(s_)
                elif sd <= der_cap + 1e-6:
                    der.append(s_)
                else:
                    izq = None
                    break
            if izq is not None:
                total = rem["b"] - rem["a"]
                lp = total - sum(objs[r.id] for r in sats)
                lo, hi = rng[principal.id]
                if lp >= lo - 1e-6:
                    extra = max(0.0, lp - hi)
                    lp = min(lp, hi)
                    orden = [(r, objs[r.id]) for r in izq] + [(principal, lp)] + [(r, objs[r.id]) for r in der]
                    if extra > 1e-3:   # lo que el principal no toma sobra del lado sin pasillo
                        if rem["b"] - rem["pb"] >= rem["pa"] - rem["a"]:
                            fin = tira(rem["rect"], rem["eje"], rem["a"], orden)
                            sobrante.append(_rect(fin, remate[1], rem["b"], remate[3]) if rem["eje"] == "x"
                                            else _rect(remate[0], fin, remate[2], rem["b"]))
                        else:
                            tira(rem["rect"], rem["eje"], rem["a"] + extra, orden)
                            sobrante.append(_rect(rem["a"], remate[1], rem["a"] + extra, remate[3]) if rem["eje"] == "x"
                                            else _rect(remate[0], rem["a"], remate[2], rem["a"] + extra))
                    else:
                        tira(rem["rect"], rem["eje"], rem["a"], orden)
                    puesta = True
    if principal and not puesta:   # al extremo lejano de la banda más lejana que la contenga
        for z in sorted(zonas, key=lambda z: (-z["dist"])):
            rng = {r.id: _rango_largo(r, z["fondo"], dz["puerta_lado"] if r is principal else None) for r in suite}
            if not all(rng.values()) or sum(v[0] for v in rng.values()) > z["L"] + 1e-6:
                continue
            z["suite"] = True
            z["rec"] = [principal] + sats
            puesta = True
            break
    if principal and not puesta:
        fallas.append("la suite no cabe ni en el remate ni en una banda")
    # 2. si el remate quedó libre, un recinto que cubra la llegada del pasillo (el mayor que quepa)
    if rem and not puesta_en_remate(rects, principal):
        for r in sorted(demas, key=lambda r: (r.clase != "dormitorio", -r.area)):
            ancho = rem["b"] - rem["a"]
            rng = _rango_largo(r, rem["fondo"], None)
            if rng is None or rng[0] > ancho + 1e-6:
                continue
            l = min(ancho, rng[1])
            a0 = min(max(rem["pa"], rem["a"]), rem["b"] - l) if l < ancho else rem["a"]
            a0 = max(rem["a"], min(a0, rem["pb"] - l)) if l >= rem["pb"] - rem["pa"] else a0
            tira(rem["rect"], rem["eje"], a0, [(r, l)])
            for lo_, hi_ in ((rem["a"], a0), (a0 + l, rem["b"])):
                if hi_ - lo_ > 1e-3:
                    sobrante.append(_rect(lo_, remate[1], hi_, remate[3]) if rem["eje"] == "x"
                                    else _rect(remate[0], lo_, remate[2], hi_))
            demas = [x for x in demas if x is not r]
            break
        else:
            sobrante.append(remate)
    # 3. los demás en las bandas
    for r in sorted(demas, key=lambda r: ({"dormitorio": 0, "humedo": 1, "otro": 2}[r.clase], -r.area)):
        mejor = None
        for i, z in enumerate(zonas):
            rng = _rango_largo(r, z["fondo"], dz["puerta_lado"])
            if rng is None:
                continue
            usado = sum(_rango_largo(x, z["fondo"], dz["puerta_lado"] if x.clase != "suite" or x is principal
                                     else None)[0] for x in z["rec"])
            if usado + rng[0] > z["L"] + 1e-6:
                continue
            fach = r.clase == "dormitorio"
            clave = (fach and z["fachada"] < dz["fachada_min"] - 1e-6, -z["fachada"] if fach else z["fachada"],
                     z["dist"], i)
            if mejor is None or clave < mejor[0]:
                mejor = (clave, i)
        if mejor is None:
            fallas.append(f"{r.id} no cabe en ninguna banda")
            continue
        zonas[mejor[1]]["rec"].append(r)
    for z in zonas:
        rb, eje, fondo = z["rect"], z["eje"], z["fondo"]
        a, b = _orden_largo(rb, eje)
        if not z["rec"]:
            sobrante.append(rb)
            continue
        recs = z["rec"]
        rngs = [_rango_largo(r, fondo, None if (r.clase == "suite" and r is not principal) else dz["puerta_lado"])
                for r in recs]
        objs = [min(max(r.area / fondo, lo), hi) for r, (lo, hi) in zip(recs, rngs)]
        largos = _ajustar(objs, rngs, z["L"])
        clase_orden = {"humedo": 0, "otro": 1, "dormitorio": 2, "suite": 3}
        idx = sorted(range(len(recs)), key=lambda k: (clase_orden[recs[k].clase],
                                                       0 if recs[k] is principal else -1))
        if not _lejos_alto(rb, eje, entra):
            idx = list(reversed(idx))
        fin = tira(rb, eje, a, [(recs[k], largos[k]) for k in idx])
        if b - fin > 1e-3:
            sobrante.append(_rect(fin, rb[1], b, rb[3]) if eje == "x" else _rect(rb[0], fin, rb[2], b))
    return rects, sobrante, fallas


def puesta_en_remate(rects, principal) -> bool:
    return principal is not None and principal.id in rects


def _borde_comun_seg(s, t):
    """True si el segmento s está sobre la misma línea que t (lado de la puerta)."""
    (sx0, sy0), (sx1, sy1) = s
    (tx0, ty0), (tx1, ty1) = t
    if abs(sy0 - sy1) < 1e-6 and abs(ty0 - ty1) < 1e-6:
        return abs(sy0 - ty0) < 1e-6
    if abs(sx0 - sx1) < 1e-6 and abs(tx0 - tx1) < 1e-6:
        return abs(sx0 - tx0) < 1e-6
    return False


def _lejos_alto(rb, eje, entra) -> bool:
    a, b = _orden_largo(rb, eje)
    p = entra[0] if eje == "x" else entra[1]
    return abs(b - p) > abs(a - p)


def _ajustar(objs, rngs, L):
    largos = list(objs)
    for _ in range(50):
        dif = L - sum(largos)
        if abs(dif) < 1e-4:
            break
        libres = [k for k in range(len(largos)) if (dif > 0 and largos[k] < rngs[k][1] - 1e-6) or
                  (dif < 0 and largos[k] > rngs[k][0] + 1e-6)]
        if not libres:
            break
        tot = sum(largos[k] for k in libres) or 1.0
        for k in libres:
            nuevo = largos[k] + dif * largos[k] / tot
            largos[k] = min(max(nuevo, rngs[k][0]), rngs[k][1])
    return [_r(x) for x in largos]


# --- puertas, medidas y elección ----------------------------------------------------------------------------------

def _puerta(r, t, ancho: float, cerca: tuple, marco: float = 0.10):
    """Puerta de `ancho` sobre el borde común de r y t, pegada (con su marco) a la punta más cercana a `cerca`."""
    b = _borde_comun(r, t)
    if b is None or _largo_tramo(b) < ancho + 2 * marco - 1e-6:
        return None
    (x0, y0), (x1, y1) = b
    hor = abs(y0 - y1) < 1e-6
    a, z = (min(x0, x1), max(x0, x1)) if hor else (min(y0, y1), max(y0, y1))
    p = cerca[0] if hor else cerca[1]
    s = a + marco if abs(a - p) <= abs(z - p) else z - marco - ancho
    return (((_r(s), y0), (_r(s + ancho), y0)) if hor else ((x0, _r(s)), (x0, _r(s + ancho))))


def _centro_tramo(t):
    (x0, y0), (x1, y1) = t
    return ((x0 + x1) / 2, (y0 + y1) / 2)


def _evaluar(c, bloque, recintos, dz, entra, otros, ctx, ejes, abajo_humedos):
    res = ResultadoZona("privado", bloque.piso)
    fallas = list(c["fallas"])
    rects, tramos = c["rects"], c["tramos"]
    por_id = {r.id: r for r in recintos}
    faltan = [r.id for r in recintos if r.id not in rects]
    if faltan and not any("no cabe" in f for f in fallas):
        fallas.append(f"faltan {faltan}")
    puerta_ancho = 0.81
    puertas = []
    principal = next((r.id for r in recintos if r.tipo == "dorm_principal"), None)
    for rid, rr in rects.items():
        rec = por_id[rid]
        if rec.clase == "suite" and rid != principal:
            pr = rects.get(principal)
            t = _puerta(rr, pr, 0.71, _centro_tramo(tramos[-1] and ((tramos[-1][0], tramos[-1][1]), (tramos[-1][2], tramos[-1][3])))) if pr else None
            if t is None:   # el vestier puede entrar por el baño de la suite
                otro = next((x for x in rects if x != rid and por_id[x].clase == "suite" and x != principal), None)
                t = _puerta(rr, rects[otro], 0.71, entra) if otro else None
                destino = otro
            else:
                destino = principal
            if t is None:
                fallas.append(f"{rid} sin puerta a la suite")
            else:
                puertas.append({"entre": [rid, destino], "tramo": t, "abre_hacia": rid})
            continue
        t = None
        for tr in tramos:
            t = _puerta(rr, tr, puerta_ancho, entra)
            if t:
                break
        if t is None:
            fallas.append(f"{rid} sin puerta al pasillo")
        else:
            puertas.append({"entre": [rid, "pasillo"], "tramo": t, "abre_hacia": rid})
    # medidas
    largo_pas = sum(max(t[2] - t[0], t[3] - t[1]) for t in tramos) - (dz["pasillo"] if len(tramos) > 1 else 0)
    circ_m2 = sum(_area(t) for t in tramos) - (dz["pasillo"] ** 2 if len(tramos) > 1 else 0)
    area_bloque = sum(_area(r) for r in bloque.rects)
    circ_pct = 100 * circ_m2 / area_bloque
    sob_m2 = sum(_area(r) for r in c["sobrante"])
    dif = sum(abs(_area(rects[r.id]) - r.area) for r in recintos if r.id in rects)
    prog = sum(r.area for r in recintos) or 1.0
    sin_fachada = [r.id for r in recintos if r.clase == "dormitorio" or r.tipo == "dorm_principal"
                   if r.id in rects and _fachada(rects[r.id], otros) < dz["fachada_min"] - 1e-6]
    # suite: la fachada que pide el 04 (Z3-6)
    if principal and principal in rects:
        e = ctx.espacios[principal]
        f04 = ctx.fachada_04(e) or dict(ctx.fachadas).get(principal)
        todos = bloque.rects + otros
        lim = (min(q[0] for q in todos), min(q[1] for q in todos), max(q[2] for q in todos), max(q[3] for q in todos))
        rr = rects[principal]
        toca = {"fondo": abs(rr[3] - lim[3]) < 1e-6, "via": abs(rr[1] - lim[1]) < 1e-6,
                "lateral": abs(rr[0] - lim[0]) < 1e-6 or abs(rr[2] - lim[2]) < 1e-6}
        if f04 in toca and not toca[f04]:
            fallas.append(f"suite sin fachada {f04} (04)")
    # baño compartido y blancos cerca de los dormitorios (Z3-5)
    pdoor = {p["entre"][0]: _centro_tramo(p["tramo"]) for p in puertas}
    dorms = [pdoor[r.id] for r in recintos if r.clase == "dormitorio" and r.id in pdoor]
    lejos = 0
    for r in recintos:
        if r.tipo in ("bano", "closet_blancos") and r.id in pdoor and dorms:
            d = min(abs(pdoor[r.id][0] - q[0]) + abs(pdoor[r.id][1] - q[1]) for q in dorms)
            lejos += d > dz["bano_dist_max"] + 1e-6
    # lavandería contra un dormitorio (Z3-7)
    lav_dorm = sum(1 for r in recintos if r.tipo == "lavanderia" and r.id in rects
                   for q in recintos if q.clase in ("dormitorio",) and q.id in rects
                   if _borde_comun(rects[r.id], rects[q.id]))
    # estructura (Z3-8): un muro del pasillo sobre un eje; baños sobre húmedos de abajo
    en_eje = 0
    if bloque.piso > 1 and ejes:
        t0 = tramos[0]
        lados = (t0[1], t0[3]) if (t0[2] - t0[0]) >= (t0[3] - t0[1]) else (t0[0], t0[2])
        dir_ = "y" if (t0[2] - t0[0]) >= (t0[3] - t0[1]) else "x"
        en_eje = int(any(e.dir == dir_ and min(abs(e.pos - v) for v in lados) <= dz["eje_tol"] + 1e-6 for e in ejes))
    apilados = sum(1 for r in recintos if r.clase in ("humedo",) or r.tipo in ("bano_principal", "bano_vestier")
                   if r.id in rects and any((_inter(rects[r.id], h) and _area(_inter(rects[r.id], h)) >= 0.6)
                                            for h in abajo_humedos))
    if largo_pas > dz["pasillo_max"] + 1e-6:
        fallas.append(f"pasillo {largo_pas:.1f} m > {dz['pasillo_max']:g}")
    if circ_pct > dz["circ_max_pct"] + 1e-6:
        fallas.append(f"circulación del ala {circ_pct:.1f} % > {dz['circ_max_pct']:g}")
    p = dz["pesos"]
    puntaje = (100 - p.get("area_pct", 1) * 100 * dif / prog - p.get("sobrante_m2", 2) * sob_m2
               - p.get("circulacion_pct", 1) * circ_pct - p.get("sin_fachada", 10) * len(sin_fachada)
               - p.get("bano_lejos", 5) * lejos - p.get("lavanderia_dorm", 5) * lav_dorm
               + p.get("pasillo_en_eje", 3) * en_eje + p.get("apilado", 2) * apilados)
    res.recintos = [{"id": rid, "rect_m": list(rr)} for rid, rr in sorted(rects.items())]
    res.circulacion = [list(t) for t in tramos]
    res.sobrante = [list(r) for r in c["sobrante"]]
    res.puertas = [{"entre": p_["entre"], "tramo": [list(p_["tramo"][0]), list(p_["tramo"][1])],
                    "abre_hacia": p_["abre_hacia"]} for p_ in puertas]
    res.fallas = fallas
    res.puntaje = round(puntaje, 2)
    res.medido = {"pasillo_largo_m": round(largo_pas, 2), "circulacion_m2": round(circ_m2, 2),
                  "circulacion_pct": round(circ_pct, 1), "sobrante_m2": round(sob_m2, 2),
                  "area_dif_pct": round(100 * dif / prog, 1), "dormitorios_sin_fachada": sin_fachada,
                  "humedos_lejos": lejos, "lavanderia_contra_dormitorio": lav_dorm, "pasillo_en_eje": en_eje,
                  "humedos_apilados": apilados, "tramos": len(tramos)}
    return res


def _opciones(inicio, signo, coords, w, maximo, paso, fondos=()):
    """Largos de tramo: cada `paso`, hasta cada borde del polígono, y los que dejan entre el pasillo y un borde
    exactamente uno de los `fondos` (lados de los recintos), entre w y maximo."""
    vals = {round(w + k * paso, 3) for k in range(int((maximo - w) / paso) + 1)}
    for c in coords:
        d = (c - inicio) * signo
        vals.add(round(d, 3))
        for f in fondos:
            vals.add(round(d - f, 3))          # el tramo termina a `f` del borde (remate de ese fondo)
            vals.add(round(d - f - w, 3))      # el giro deja `f` entre el pasillo que sigue y el borde
    return sorted(v for v in vals if w - 1e-6 <= v <= maximo + 1e-6)


def llenar_privado(esq, piso: int, ctx, dz: dict) -> ResultadoZona | None:
    """La mejor zona privada del piso `piso` del esquema (o None si el piso no tiene bloque privado)."""
    bloque = esq.bloque(piso, "privado")
    if bloque is None:
        return None
    acc = next((a for a in esq.accesos if a.piso == piso and "privado" in a.entre and a.tramo), None)
    res_vacio = ResultadoZona("privado", piso)
    if acc is None:
        res_vacio.fallas.append("sin acceso al ala")
        return res_vacio
    poli = [_rect(*r) for r in bloque.rects]
    otros = [r for b in esq.bloques.get(piso, []) if b.nombre != "privado" for r in b.rects]
    recintos = _recintos(bloque, ctx, dz)
    ejes = esq.ejes
    abajo = [r for b in esq.bloques.get(piso - 1, []) if b.nombre in ("servicio", "entrada", "garaje") for r in b.rects]
    clave_cache = (piso, tuple(poli), tuple(map(tuple, otros)), tuple(map(tuple, acc.tramo)), tuple(bloque.espacios),
                   tuple(map(tuple, abajo)), repr(ejes), id(ctx), id(dz))
    if clave_cache in _CACHE:   # el mismo privado sale en varios anchos y filas de Z1
        return copy.deepcopy(_CACHE[clave_cache])
    res = _llenar(bloque, poli, otros, recintos, ejes, abajo, acc, ctx, dz, res_vacio)
    if len(_CACHE) > 2000:
        _CACHE.clear()
    _CACHE[clave_cache] = copy.deepcopy(res)
    return res


_CACHE: dict = {}


def _llenar(bloque, poli, otros, recintos, ejes, abajo, acc, ctx, dz, res_vacio):
    (ax0, ay0), (ax1, ay1) = acc.tramo
    hor = abs(ay0 - ay1) < 1e-6
    from programa_34.m5_distribucion.esquema.accesos import _lado
    s1 = _lado(poli, acc.tramo)
    if s1 == 0:
        res_vacio.fallas.append("el acceso no toca el bloque")
        return res_vacio
    eje1 = "y" if hor else "x"
    w = dz["pasillo"]
    t0, t1 = (min(ax0, ax1), max(ax0, ax1)) if hor else (min(ay0, ay1), max(ay0, ay1))
    cruces = sorted({(_r(t0), _r(t0 + w)), (_r(t1 - w), _r(t1))})
    inicio = ay0 if hor else ax0
    entra = ((ax0 + ax1) / 2, (ay0 + ay1) / 2)
    coords1 = sorted({v for q in poli for v in ((q[1], q[3]) if eje1 == "y" else (q[0], q[2]))})
    eje2 = "x" if eje1 == "y" else "y"
    coords2 = sorted({v for q in poli for v in ((q[1], q[3]) if eje2 == "y" else (q[0], q[2]))})
    mejor = None
    vistos = 0
    for cruce in cruces:
        fondos = sorted({x for r in recintos for x in (r.corto, r.largo)})
        for l1 in _opciones(inicio, s1, coords1, w, dz["pasillo_max"], 0.6, fondos):
            planes = [[(eje1, s1, cruce, l1)]]
            fin = inicio + s1 * l1
            for s2 in (-1, 1):
                lado = cruce[1] if s2 > 0 else cruce[0]
                for l2 in _opciones(lado, s2, coords2, w, dz["pasillo_max"] - l1 + w, 0.6, fondos):
                    planes.append([(eje1, s1, cruce, l1), (eje2, s2, None, l2)])
            for legs in planes:
                c = _candidato(poli, otros, acc.tramo, entra, recintos, dz, legs, ctx, None, ejes)
                if c is None:
                    continue
                vistos += 1
                r = _evaluar(c, bloque, recintos, dz, entra, otros, ctx, ejes, abajo)
                clave = (not r.valida, len(r.fallas), -r.puntaje, str(legs))
                if mejor is None or clave < mejor[0]:
                    mejor = (clave, r)
    if mejor is None:
        res_vacio.fallas.append("ningún pasillo cabe en el bloque")
        return res_vacio
    mejor[1].medido["candidatos"] = vistos
    return mejor[1]
