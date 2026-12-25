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
# usuario (2026-12-23): el closet de blancos es un mueble empotrado en el muro del pasillo, no un recinto con puerta
EMPOTRADOS = ("closet_blancos",)
FONDO_EMPOTRADO = 0.6
HOLGURA_HOJA = 0.15   # distancia mínima entre el barrido de una hoja y el vano de otra puerta (criterio)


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
        "suite_atras": bool(z.get("suite_atras", True)),
        "circ_meta": float(z.get("circulacion_meta_pct", 100.0)),
        "principal_tope": float((z.get("suite") or {}).get("principal_tope_pct", 1000.0)) / 100,
        "vestier_prop": tuple(float(v) for v in (z.get("suite") or {}).get("vestier_proporcion", (0.0, 99.0))),
        "suite": dict(z.get("suite") or {}),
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
        if t in EMPOTRADOS:
            clase = "empotrado"
        elif t == "dorm_principal" or t in SUITE:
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


def _extender_banda(rb, eje, poli, ocupado, paso):
    """Alarga la banda `rb` a lo largo de `eje` hacia ambos lados mientras quepa con todo su fondo."""
    for signo in (-1, 1):
        if eje == "x":
            base = (rb[1], rb[3], rb[0] if signo < 0 else rb[2])
        else:
            base = (rb[0], rb[2], rb[1] if signo < 0 else rb[3])
        ext = _franja_max(base, eje, signo, poli, ocupado, paso)
        if ext:
            e = ext[0]
            rb = _rect(min(rb[0], e[0]), min(rb[1], e[1]), max(rb[2], e[2]), max(rb[3], e[3]))
    return rb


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
                # E5 (referencias, G9): la banda sigue más allá de las puntas del pasillo (sobre la escalera, el
                # rincón del hall) con su mismo fondo; el recinto de la punta abre al pasillo por lo que toca
                if dz.get("banda_extendida", True):
                    rb = _extender_banda(rb, eje, poli, ocupado, dz["paso"])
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
    demas = [r for r in recintos if r.clase not in ("suite", "empotrado")]
    empotrados = [r for r in recintos if r.clase == "empotrado"]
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
    if principal and dz.get("suite_atras", True):
        # usuario (2026-12-23): la suite entera (principal, vestier y baño) atrás, en la banda que da a la fachada que
        # pide el 04; el remate queda para otro dormitorio
        f04 = ctx.fachada_04(ctx.espacios[principal.id]) or dict(ctx.fachadas).get(principal.id)
        todos = ([remate] if remate else []) + [b[0] for b in bandas] + list(tramos) + list(resto) + list(otros)
        lim = (min(q[0] for q in todos), min(q[1] for q in todos), max(q[2] for q in todos), max(q[3] for q in todos))
        for z in sorted(zonas, key=lambda z: -z["L"]):
            if _toca_fachada(z["rect"], f04, lim) is not True:
                continue
            rng = {r.id: _rango_largo(r, z["fondo"], dz["puerta_lado"] if r is principal else None) for r in suite}
            if not all(rng.values()) or sum(v[0] for v in rng.values()) > z["L"] + 1e-6:
                continue
            z["suite"] = True
            z["rec"] = [principal] + sats
            puesta = True
            break
        if not puesta and rem and sats:
            # si no cabe entera: el principal toma el remate (cubre la llegada del pasillo) y el vestier y el baño van
            # en la banda de atrás, en su punta pegada al remate (vestier junto al principal)
            L_r = rem["b"] - rem["a"]
            rngp = _rango_largo(principal, rem["fondo"], None)
            if rngp and rngp[0] - 1e-6 <= L_r <= rngp[1] + 1e-6:
                for z in sorted(zonas, key=lambda z: -z["L"]):
                    if _toca_fachada(z["rect"], f04, lim) is not True or not _borde_comun(z["rect"], remate):
                        continue
                    rng = [_rango_largo(r, z["fondo"], None) for r in sats]
                    if not all(rng) or sum(v[0] for v in rng) > z["L"] + 1e-6:
                        continue
                    rects[principal.id] = remate
                    z["suite"] = True
                    z["rec"] = list(sats)
                    puesta = True
                    break
    if principal and rem and not puesta:
        planes = [p for p in (_suite_lado(rem, principal, sats), _suite_fila(rem, principal, sats, eje_f, -1),
                              _suite_fila(rem, principal, sats, eje_f, 1)) if p]
        if planes:
            f04 = ctx.fachada_04(ctx.espacios[principal.id]) or dict(ctx.fachadas).get(principal.id)
            todos = [remate] + [b[0] for b in bandas] + list(tramos) + list(resto) + list(otros)
            lim = (min(q[0] for q in todos), min(q[1] for q in todos),
                   max(q[2] for q in todos), max(q[3] for q in todos))
            # E5 (referencias): gana el primero que deja al principal en la fachada que pide el 04
            plan = next((p for p in planes if _toca_fachada(p[0][principal.id], f04, lim) is not False), planes[0])
            rects.update(plan[0])
            sobrante.extend(plan[1])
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
    en_remate = None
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
            en_remate = r
            break
        else:
            sobrante.append(remate)
    # 3. los demás en las bandas (usuario, 2026-12-23: el baño compartido va entre dos dormitorios, así que busca
    #    primero la banda que ya tiene dos)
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
            dorms_z = sum(1 for x in z["rec"] if x.clase == "dormitorio")
            entre = r.tipo == "bano" and dorms_z < 2
            clave = (fach and z["fachada"] < dz["fachada_min"] - 1e-6, entre,
                     -z["fachada"] if fach else z["fachada"], z["dist"], i)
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
        idx = sorted(range(len(recs)), key=lambda k: (clase_orden[recs[k].clase],   # baño, vestier, principal
                                                       0 if recs[k] is principal else
                                                       -1 if recs[k].tipo == "vestier" else -2))
        dorms_i = [k for k in idx if recs[k].clase == "dormitorio"]
        banos_i = [k for k in idx if recs[k].tipo == "bano"]
        if len(dorms_i) >= 2 and banos_i:   # dormitorio, baño compartido, dormitorio (usuario, 2026-12-23)
            b = banos_i[0]
            resto_i = [k for k in idx if k != b]
            pos = resto_i.index(dorms_i[0]) + 1
            idx = resto_i[:pos] + [b] + resto_i[pos:]
        elif len(dorms_i) == 1 and banos_i and en_remate is not None and en_remate.clase == "dormitorio":
            # el otro dormitorio está en el remate: el baño al extremo lejano, pegado a él
            idx = [k for k in idx if k != banos_i[0]] + [banos_i[0]]
        if not _lejos_alto(rb, eje, entra):
            idx = list(reversed(idx))
        fin = tira(rb, eje, a, [(recs[k], largos[k]) for k in idx])
        if b - fin > 1e-3:
            sobrante.append(_rect(fin, rb[1], b, rb[3]) if eje == "x" else _rect(rb[0], fin, rb[2], b))
    # 4. empotrados (blancos): en un sobrante que toque el pasillo, con su fondo de mueble; si no hay, en la punta
    #    libre de una banda
    for r in empotrados:
        hecho = False
        for k, sb in enumerate(sorted(sobrante, key=_area, reverse=True)):
            for t in tramos:
                b = _borde_comun(sb, t)
                if b is None or _largo_tramo(b) < 0.9 - 1e-6:
                    continue
                rr = _nicho(sb, b, min(_largo_tramo(b), max(r.area / FONDO_EMPOTRADO, 0.9)))
                if rr:
                    rects[r.id] = rr
                    sobrante.remove(sb)
                    sobrante.extend(x for x in _menos(sb, rr) if _area(x) > 1e-3)
                    hecho = True
                    break
            if hecho:
                break
        if not hecho:
            fallas.append(f"{r.id} (empotrado) sin lugar junto al pasillo")
    return rects, sobrante, fallas


def _nicho(sb, borde, largo):
    """Rectángulo de `largo` × FONDO_EMPOTRADO dentro de `sb`, pegado al `borde` que comparte con el pasillo."""
    (x0, y0), (x1, y1) = borde
    if abs(y0 - y1) < 1e-6:
        a = min(x0, x1)
        fondo = min(FONDO_EMPOTRADO, sb[3] - sb[1])
        if fondo < FONDO_EMPOTRADO - 1e-6:
            return None
        return _rect(a, y0, a + largo, y0 + fondo) if abs(sb[1] - y0) < 1e-6 else _rect(a, y0 - fondo, a + largo, y0)
    a = min(y0, y1)
    fondo = min(FONDO_EMPOTRADO, sb[2] - sb[0])
    if fondo < FONDO_EMPOTRADO - 1e-6:
        return None
    return _rect(x0, a, x0 + fondo, a + largo) if abs(sb[0] - x0) < 1e-6 else _rect(x0 - fondo, a, x0, a + largo)


def _menos(r, q):
    return restar_rect([r], q)


def _toca_fachada(rr, f04, lim):
    """True/False si `rr` toca la fachada `f04` (fondo, via, lateral) de la caja `lim`; None si no aplica."""
    toca = {"fondo": abs(rr[3] - lim[3]) < 1e-6, "via": abs(rr[1] - lim[1]) < 1e-6,
            "lateral": abs(rr[0] - lim[0]) < 1e-6 or abs(rr[2] - lim[2]) < 1e-6}
    return toca.get(f04)


def _en(rect, eje, a, b):
    """El rect con su tramo en `eje` cambiado a [a, b]."""
    return _rect(a, rect[1], b, rect[3]) if eje == "x" else _rect(rect[0], a, rect[2], b)


def _tirar(zona_rect, eje, desde, largos_orden) -> dict:
    out, cur = {}, desde
    for r, l in largos_orden:
        out[r.id] = _en(zona_rect, eje, cur, cur + l)
        cur += l
    return out


def _suite_lado(rem, principal, sats):
    """La suite a lo ancho del remate: el principal cubre la llegada del pasillo y los satélites a sus costados.
    Devuelve ({id: rect}, sobrante) o None."""
    fondo, remate = rem["fondo"], rem["rect"]
    suite = [principal] + sats
    rng = {r.id: _rango_largo(r, fondo, None) for r in suite}
    if not all(rng.values()):
        return None
    objs = {r.id: min(max(r.area / fondo, rng[r.id][0]), rng[r.id][1]) for r in suite}
    izq_cap, der_cap = rem["pa"] - rem["a"], rem["b"] - rem["pb"]
    # usuario (2026-12-23): la suite es dormitorio → vestier → baño; los satélites van en cadena de un solo costado,
    # el vestier junto al principal
    cadena = _cadena(sats)
    largo_c = sum(objs[r.id] for r in cadena)
    if largo_c <= izq_cap + 1e-6 and (izq_cap >= der_cap or largo_c > der_cap + 1e-6):
        izq, der = list(reversed(cadena)), []
    elif largo_c <= der_cap + 1e-6:
        izq, der = [], cadena
    else:
        return None
    total = rem["b"] - rem["a"]
    lp = total - sum(objs[r.id] for r in sats)
    lo, hi = rng[principal.id]
    if lp < lo - 1e-6:
        return None
    extra = max(0.0, lp - hi)
    lp = min(lp, hi)
    orden = [(r, objs[r.id]) for r in izq] + [(principal, lp)] + [(r, objs[r.id]) for r in der]
    if extra <= 1e-3:
        return _tirar(remate, rem["eje"], rem["a"], orden), []
    # lo que el principal no toma sobra del lado sin pasillo
    if rem["b"] - rem["pb"] >= rem["pa"] - rem["a"]:
        out = _tirar(remate, rem["eje"], rem["a"], orden)
        return out, [_en(remate, rem["eje"], rem["b"] - extra, rem["b"])]
    return _tirar(remate, rem["eje"], rem["a"] + extra, orden), [_en(remate, rem["eje"], rem["a"], rem["a"] + extra)]


def _cadena(sats) -> list:
    """Los satélites de la suite desde el principal hacia afuera: vestier, luego el baño (dormitorio → vestier → baño)."""
    return sorted(sats, key=lambda r: (0 if r.tipo == "vestier" else 1, r.id))


def _suite_fila(rem, principal, sats, eje_f, lado):
    """E5 (referencias): baño y vestier en fila a un costado del pasillo (lado -1: el de `a`, 1: el de `b`), cada uno
    abre al principal, que toma el resto del remate desde la llegada del pasillo hasta la fachada opuesta."""
    if not sats:
        return None
    # usuario (2026-12-23): el baño junto a la llegada del pasillo y el vestier al fondo, para que la puerta del
    # vestier no choque con la de entrada al dormitorio (el baño igual se entra por el vestier)
    sats = list(reversed(_cadena(sats)))
    remate, fondo = rem["rect"], rem["fondo"]
    a, b, pa, pb = rem["a"], rem["b"], rem["pa"], rem["pb"]
    s0, s1 = (a, pa) if lado < 0 else (pb, b)
    p0, p1 = (pa, b) if lado < 0 else (a, pb)
    d = s1 - s0
    if d < 0.6:
        return None
    rng = [_rango_largo(r, d, None) for r in sats]
    if not all(rng) or sum(x[0] for x in rng) > fondo + 1e-6:
        return None
    rngp = _rango_largo(principal, fondo, None)
    if rngp is None or not rngp[0] - 1e-6 <= p1 - p0 <= rngp[1] + 1e-6:
        return None
    franja = _en(remate, rem["eje"], s0, s1)
    objs = [min(max(r.area / d, lo), hi) for r, (lo, hi) in zip(sats, rng)]
    largos = _ajustar(objs, rng, fondo)
    if abs(sum(largos) - fondo) > 1e-3:
        return None
    c0 = remate[0] if eje_f == "x" else remate[1]
    out = _tirar(franja, eje_f, c0, list(zip(sats, largos)))
    out[principal.id] = _en(remate, rem["eje"], p0, p1)
    return out, []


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
    largos = [_r(x) for x in largos]
    exceso = _r(sum(largos) - L)
    if 0 < exceso < 0.01:   # el redondeo no puede pasarse del largo de la banda (solape de 1 mm)
        k = max(range(len(largos)), key=lambda i: largos[i])
        largos[k] = _r(largos[k] - exceso)
    return largos


# --- puertas, medidas y elección ----------------------------------------------------------------------------------

def _puerta(r, t, ancho: float, cerca: tuple, marco: float = 0.10, invertir: bool = False):
    """Puerta de `ancho` sobre el borde común de r y t, pegada (con su marco) a la punta más cercana a `cerca`."""
    b = _borde_comun(r, t)
    if b is None or _largo_tramo(b) < ancho + 2 * marco - 1e-6:
        return None
    (x0, y0), (x1, y1) = b
    hor = abs(y0 - y1) < 1e-6
    a, z = (min(x0, x1), max(x0, x1)) if hor else (min(y0, y1), max(y0, y1))
    p = cerca[0] if hor else cerca[1]
    # usuario (2026-12-23): la hoja abre contra un muro del recinto, así que la puerta va a una punta del borde que
    # sea esquina de `r` (si las dos lo son, la más cerca de `cerca`; si ninguna, la más cerca, como antes)
    lo_r, hi_r = (r[0], r[2]) if hor else (r[1], r[3])
    esquinas = [e for e, ok in (("a", abs(a - lo_r) < 1e-6), ("z", abs(z - hi_r) < 1e-6)) if ok]
    if len(esquinas) == 1:
        lado = esquinas[0]
    else:
        lado = "a" if abs(a - p) <= abs(z - p) else "z"
    if invertir:   # la otra punta, cuando la preferida choca con otra puerta
        lado = "z" if lado == "a" else "a"
    s = a + marco if lado == "a" else z - marco - ancho
    return (((_r(s), y0), (_r(s + ancho), y0)) if hor else ((x0, _r(s)), (x0, _r(s + ancho))))


def _puerta_en_pasillo(r, t, guardado, ancho: float):
    """V9 (usuario, 2026-12-24): puerta de `ancho` en el borde común de r y t, centrada en el tramo que no ocupan las
    barras o estantes de `guardado` (el pasillo del vestier). None si el pasillo no le da el ancho con su marco."""
    b = _borde_comun(r, t)
    if b is None or not guardado:
        return None
    (x0, y0), (x1, y1) = b
    hor = abs(y0 - y1) < 1e-6
    a, z = (min(x0, x1), max(x0, x1)) if hor else (min(y0, y1), max(y0, y1))
    ocup = sorted(((g["rect_m"][0], g["rect_m"][2]) if hor else (g["rect_m"][1], g["rect_m"][3]))
                  for g in guardado if g["tipo"] in ("barra", "estantes")
                  and _inter(tuple(g["rect_m"]), _rect(x0 - 0.01, y0 - 0.01, x1 + 0.01, y1 + 0.01)))
    libres, cur = [], a
    for o0, o1 in ocup:
        if o0 > cur + 1e-6:
            libres.append((cur, min(o0, z)))
        cur = max(cur, o1)
    if cur < z - 1e-6:
        libres.append((cur, z))
    if not libres:
        return None
    l0, l1 = max(libres, key=lambda t_: t_[1] - t_[0])
    if l1 - l0 < ancho + 0.05:
        return None
    m = (l0 + l1) / 2
    s0, s1 = _r(m - ancho / 2), _r(m + ancho / 2)
    return ((s0, y0), (s1, y0)) if hor else ((x0, s0), (x0, s1))


def _bisagra(tramo, r, t):
    """La jamba de las bisagras de la puerta `tramo` en el borde común de r y t: la que queda junto a la punta (la
    hoja abre contra el muro de la esquina, usuario 2026-12-23)."""
    (x0, y0), (x1, y1) = _borde_comun(r, t)
    (p0, q0), (p1, q1) = tramo
    hor = abs(y0 - y1) < 1e-6
    a, z = (min(x0, x1), max(x0, x1)) if hor else (min(y0, y1), max(y0, y1))
    s0, s1 = (min(p0, p1), max(p0, p1)) if hor else (min(q0, q1), max(q0, q1))
    lo_r, hi_r = (r[0], r[2]) if hor else (r[1], r[3])
    if abs(a - lo_r) < 1e-6 and not abs(z - hi_r) < 1e-6:
        v = s0
    elif abs(z - hi_r) < 1e-6 and not abs(a - lo_r) < 1e-6:
        v = s1
    else:
        v = s0 if s0 - a <= z - s1 else s1
    return (v, y0) if hor else (x0, v)


def _barrido(tramo, r) -> tuple:
    """El cuadrado que barre la hoja de la puerta `tramo` al abrir hacia el recinto `r`."""
    (x0, y0), (x1, y1) = tramo
    if abs(y0 - y1) < 1e-6:
        w = abs(x1 - x0)
        lo, hi = min(x0, x1), max(x0, x1)
        return (lo, y0, hi, y0 + w) if r[3] > y0 + 1e-6 and r[1] >= y0 - 1e-6 else (lo, y0 - w, hi, y0)
    w = abs(y1 - y0)
    lo, hi = min(y0, y1), max(y0, y1)
    return (x0, lo, x0 + w, hi) if r[2] > x0 + 1e-6 and r[0] >= x0 - 1e-6 else (x0 - w, lo, x0, hi)


def _seg_en(seg, q) -> bool:
    """True si el segmento (puerta) entra con largo positivo en el rectángulo q (con borde)."""
    (x0, y0), (x1, y1) = seg
    if abs(y0 - y1) < 1e-6:
        if not q[1] - 1e-6 <= y0 <= q[3] + 1e-6:
            return False
        return min(max(x0, x1), q[2]) - max(min(x0, x1), q[0]) > 1e-3
    if not q[0] - 1e-6 <= x0 <= q[2] + 1e-6:
        return False
    return min(max(y0, y1), q[3]) - max(min(y0, y1), q[1]) > 1e-3


def _choca(p, otras, rects) -> bool:
    """usuario (2026-12-23): ninguna hoja abate sobre otra puerta. La puerta `p` choca si su barrido toca el vano de
    otra, o si los dos barridos se cruzan."""
    bp = _barrido(p["tramo"], rects[p["abre_hacia"]])
    g = HOLGURA_HOJA
    for o in otras:
        bo = _barrido(o["tramo"], rects[o["abre_hacia"]])
        cruce = _inter(bp, bo)
        # la hoja abierta queda contra el muro de la esquina: si el vano del otro está a menos de la holgura, la tapa
        if (_seg_en(o["tramo"], (bp[0] - g, bp[1] - g, bp[2] + g, bp[3] + g))
                or _seg_en(p["tramo"], (bo[0] - g, bo[1] - g, bo[2] + g, bo[3] + g)) or (cruce and _area(cruce) > 1e-3)):
            return True
    return False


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
    pend = []
    principal = next((r.id for r in recintos if r.tipo == "dorm_principal"), None)
    for rid, rr in rects.items():
        rec = por_id[rid]
        if rec.clase == "suite" and rid != principal:
            # usuario (2026-12-23): dormitorio → vestier → baño. El vestier abre al principal; el baño, al vestier
            # (al principal solo si la suite no tiene vestier)
            vest = next((x for x in rects if por_id[x].tipo == "vestier" and x != rid), None)
            destino = vest if (rec.tipo != "vestier" and vest) else principal
            dr = rects.get(destino)
            cerca_s = entra
            if rec.tipo != "vestier" and destino == vest and c.get("suite_lejos_x") is not None and dr:
                cerca_s = (c["suite_lejos_x"], (dr[1] + dr[3]) / 2)   # V9: el baño en la punta lejana del vestier
            ops = [(_puerta(rr, dr, 0.71, cerca_s, invertir=v), dr) for v in (False, True)] if dr else []
            pas_v = _puerta_en_pasillo(rr, dr, (c.get("suite") or {}).get("guardado", ()), 0.71) \
                if rec.tipo == "vestier" and dr is not None else None
            if pas_v:   # V9: la puerta del dormitorio al vestier en el eje de su pasillo, fuera de las barras
                ops = [(pas_v, dr)] + ops
            ops = [{"entre": [rid, destino], "tramo": t, "abre_hacia": rid, "bisagra": _bisagra(t, rr, d_)}
                   for t, d_ in ops if t]
            if not ops:
                fallas.append(f"{rid} sin puerta a {'el vestier' if destino == vest else 'el principal'}")
            else:
                pend.append(ops)
            continue
        if rec.clase == "empotrado":   # mueble en el muro del pasillo: frente abierto, sin puerta
            continue
        cerca = c.get("cerca", {}).get(rid, entra)
        ops = [{"entre": [rid, "pasillo"], "tramo": t, "abre_hacia": rid, "bisagra": _bisagra(t, rr, tr)}
               for tr in tramos for v in (False, True) for t in [_puerta(rr, tr, puerta_ancho, cerca, invertir=v)] if t]
        if not ops:
            fallas.append(f"{rid} sin puerta al pasillo")
        else:
            pend.append(ops)
    # usuario (2026-12-23): sin hojas que abatan sobre otra puerta; cada puerta toma la primera opción (punta
    # preferida, luego la otra) que no choca con las ya puestas
    # (las del pasillo primero: las de dentro de la suite se acomodan a ellas)
    chocan = 0
    for ops in sorted(pend, key=lambda ops: ops[0]["entre"][1] != "pasillo"):
        k = next((i for i, o in enumerate(ops) if not _choca(o, puertas, rects)), None)
        if k is None:
            chocan += 1
            k = 0
        p_ = dict(ops[k])
        if k:
            p_["por_choque"] = True   # dejó su punta preferida para no chocar
        puertas.append(p_)
    # medidas
    largo_pas = c.get("largo_pasillo", sum(max(t[2] - t[0], t[3] - t[1]) for t in tramos)
                      - (dz["pasillo"] if len(tramos) > 1 else 0))
    circ_m2 = c.get("circ_m2", sum(_area(t) for t in tramos) - (dz["pasillo"] ** 2 if len(tramos) > 1 else 0))
    area_bloque = sum(_area(r) for r in bloque.rects)
    circ_pct = 100 * circ_m2 / area_bloque
    sob_m2 = sum(_area(r) for r in c["sobrante"])
    anexos = c.get("anexos", {})
    dif = sum(abs(_area(rects[r.id]) + sum(_area(a) for a in anexos.get(r.id, [])) - r.area)
              for r in recintos if r.id in rects)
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
    # usuario (2026-12-23): el baño compartido entre los dos dormitorios (pegado a dos)
    dorm_ids = [r.id for r in recintos if r.clase == "dormitorio" and r.id in rects]
    fuera_entre = 0
    if len(dorm_ids) >= 2:
        for r in recintos:
            if r.tipo == "bano" and r.id in rects:
                junto = sum(1 for d in dorm_ids if _borde_comun(rects[r.id], rects[d]))
                fuera_entre += junto < 2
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
    # usuario (2026-12-23, noche): la planta de referencia del piso alto (puntúa). Frente (vía): los dormitorios;
    # el principal atrás, en la punta lejos de la escalera (de la llegada `entra`)
    ref = 0
    if bloque.piso > 1:
        todos_ = bloque.rects + otros
        lim = (min(q[0] for q in todos_), min(q[1] for q in todos_), max(q[2] for q in todos_),
               max(q[3] for q in todos_))
        lejos_x = lim[0] if abs(entra[0] - lim[0]) >= abs(entra[0] - lim[2]) else lim[2]
        if principal and principal in rects:
            rp = rects[principal]
            ref += abs(rp[3] - lim[3]) > 1e-6
            # usuario (2026-12-24): suite invertida, el principal lejos de la punta lejana (junto a la ranura)
            ref += abs(rp[0] - lejos_x) < 1e-6 or abs(rp[2] - lejos_x) < 1e-6
        ref += sum(1 for r in recintos if r.clase == "dormitorio" and r.id in rects
                   and abs(rects[r.id][1] - lim[1]) > 1e-6)
    # V3 y V5 (usuario, 2026-12-24): el principal sin inflarse y el vestier proporcionado a él (puntos de % fuera)
    suite_fuera = 0.0
    if principal and principal in rects:
        a_de = lambda rid: _area(rects[rid]) + sum(_area(a) for a in anexos.get(rid, []))   # noqa: E731
        rp_ = rects[principal]
        a_p = a_de(principal)
        tope = max(por_id[principal].area * (1 + dz.get("principal_tope", 10.0)),
                   por_id[principal].corto * max(rp_[2] - rp_[0], rp_[3] - rp_[1]))
        suite_fuera += max(0.0, 100 * (a_p - tope) / por_id[principal].area)
        vid_ = next((r.id for r in recintos if r.tipo == "vestier" and r.id in rects), None)
        lo_v, hi_v = dz.get("vestier_prop", (0.0, 99.0))
        if vid_ and a_p:
            ratio = a_de(vid_) / a_p
            suite_fuera += 100 * max(0.0, lo_v - ratio)   # bajo el 20 % resta; sobre el 35 %, aviso (2026-12-24)
            if ratio > hi_v + 1e-6:
                c.setdefault("suite", {}).setdefault("avisos", []).append(
                    f"vestier {100 * ratio:.0f} % del principal (> {100 * hi_v:.0f} %): lo corrige la etapa 4")
    sobra = c.get("pasillo_sobra_m", 0.0)
    alta = max(0.0, circ_pct - dz.get("circ_meta", 100.0))
    if largo_pas > dz["pasillo_max"] + 1e-6:
        fallas.append(f"pasillo {largo_pas:.1f} m > {dz['pasillo_max']:g}")
    if circ_pct > dz["circ_max_pct"] + 1e-6:
        fallas.append(f"circulación del ala {circ_pct:.1f} % > {dz['circ_max_pct']:g}")
    p = dz["pesos"]
    puntaje = (100 - p.get("area_pct", 1) * 100 * dif / prog - p.get("sobrante_m2", 2) * sob_m2
               - p.get("circulacion_pct", 1) * circ_pct - p.get("sin_fachada", 10) * len(sin_fachada)
               - p.get("bano_lejos", 5) * lejos - p.get("lavanderia_dorm", 5) * lav_dorm
               + p.get("pasillo_en_eje", 3) * en_eje + p.get("apilado", 2) * apilados
               - p.get("bano_entre", 8) * fuera_entre - p.get("puertas_chocan", 20) * chocan
               - p.get("pasillo_sobra_m", 0) * sobra - p.get("circulacion_alta_pct", 0) * alta
               - p.get("referencia", 0) * ref - p.get("suite", 0) * suite_fuera)
    # los anexos (la punta del pasillo o el resto junto al nicho, usuario 2026-12-24) van antes que el rect principal
    # de su recinto: quien arme {id: rect} se queda con el principal
    res.recintos = [{"id": rid, "rect_m": list(a), "anexo": True} for rid, v in sorted(anexos.items()) for a in v] + \
                   [{"id": rid, "rect_m": list(rr)} for rid, rr in sorted(rects.items())]
    res.circulacion = [list(t) for t in tramos]
    res.sobrante = [list(r) for r in c["sobrante"]]
    res.puertas = [{"entre": p_["entre"], "tramo": [list(p_["tramo"][0]), list(p_["tramo"][1])],
                    "abre_hacia": p_["abre_hacia"], "bisagra": list(p_["bisagra"]),
                    **({"por_choque": True} if p_.get("por_choque") else {})} for p_ in puertas]
    res.fallas = fallas
    res.puntaje = round(puntaje, 2)
    res.medido = {"pasillo_largo_m": round(largo_pas, 2), "circulacion_m2": round(circ_m2, 2),
                  "circulacion_pct": round(circ_pct, 1), "sobrante_m2": round(sob_m2, 2),
                  "area_dif_pct": round(100 * dif / prog, 1), "dormitorios_sin_fachada": sin_fachada,
                  "humedos_lejos": lejos, "lavanderia_contra_dormitorio": lav_dorm, "pasillo_en_eje": en_eje,
                  "humedos_apilados": apilados, "tramos": len(tramos), "bano_fuera_de_dormitorios": fuera_entre,
                  "puertas_que_chocan": chocan, "pasillo_sobra_m": round(sobra, 2), "fuera_de_referencia": ref,
                  "suite_fuera_pct": round(suite_fuera, 1),
                  **({"suite": {k: v for k, v in c["suite"].items() if k not in ("avisos", "guardado")}}
                     if c.get("suite") else {}),
                  **({"guardado": c["suite"].get("guardado", [])} if (c.get("suite") or {}).get("guardado") else {}),
                  **({"avisos": list(c["suite"]["avisos"])} if (c.get("suite") or {}).get("avisos") else {}),
                  "patron": c["legs"][0][1] if c["legs"] and c["legs"][0][0] == "referencia" else "tramos"}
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
    esc = esq.bloque(piso, "escalera")
    res = _llenar(bloque, poli, otros, recintos, ejes, abajo, acc, ctx, dz, res_vacio,
                  _rect(*esc.rects[0]) if esc else None)
    if len(_CACHE) > 2000:
        _CACHE.clear()
    _CACHE[clave_cache] = copy.deepcopy(res)
    return res


_CACHE: dict = {}


def _llenar(bloque, poli, otros, recintos, ejes, abajo, acc, ctx, dz, res_vacio, escalera=None):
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
    if escalera is not None:   # usuario (2026-12-23, noche): la planta de referencia, desde la llegada de la U
        import re
        m_ = re.search(r"-(min|opt|max)(?:-|$)", ctx.id)
        for c in _dos_bandas(poli, recintos, {**dz, "nivel": m_.group(1) if m_ else "opt"}, acc.tramo, escalera):
            vistos += 1
            r = _evaluar(c, bloque, recintos, dz, entra, otros, ctx, ejes, abajo)
            clave = (not r.valida, len(r.fallas), -r.puntaje, str(c["legs"]))
            if mejor is None or clave < mejor[0]:
                mejor = (clave, r)
    if mejor is None:
        res_vacio.fallas.append("ningún pasillo cabe en el bloque")
        return res_vacio
    mejor[1].medido["candidatos"] = vistos
    return mejor[1]


# --- referencia del usuario: dos bandas a lo largo desde la llegada de la U ----------------------------------------

def _dos_bandas(poli, recintos, dz, acc_tramo, escalera) -> list:
    """Usuario (2026-12-23, noche): candidatos con la planta de referencia del piso alto. El pasillo nace en la
    llegada de la escalera (su lado corto) y corre a lo largo, pegado a ella; delante (del lado de la escalera, hacia
    la vía) la banda de los dormitorios con el baño compartido en medio; detrás la suite, con el principal en la
    esquina lejos de la escalera y luego vestier y baño principal. Se buscan el ancho del recinto de cada punta y
    dónde termina el pasillo: en la última puerta (lo que sigue lo absorbe el recinto de una punta, o un closet
    empotrado), o hasta el fondo. Devuelve dicts de candidato (los de `_candidato`)."""
    (ax0, ay0), (ax1, ay1) = acc_tramo
    if abs(ax0 - ax1) < 1e-6:   # llegada en un lado vertical: se trabaja traspuesto y se vuelve al final
        t = lambda r: (r[1], r[0], r[3], r[2])   # noqa: E731
        poli_t = [t(r) for r in poli]
        acc_t = ((ay0, ax0), (ay1, ax1))
        salida = _dos_bandas(poli_t, recintos, dz, acc_t, t(escalera))
        for c in salida:
            c["rects"] = {k: t(v) for k, v in c["rects"].items()}
            c["tramos"] = [t(r) for r in c["tramos"]]
            c["sobrante"] = [t(r) for r in c["sobrante"]]
            for g in (c.get("suite") or {}).get("guardado", []):
                g["rect_m"] = t(g["rect_m"])
            if c.get("suite_cerca"):
                c["suite_cerca"] = (c["suite_cerca"][1], c["suite_cerca"][0])
        return salida
    w, pl = dz["pasillo"], dz["puerta_lado"]
    e = ay0
    sx0, sy0, sx1, sy1 = escalera
    if abs(e - sy1) < 1e-6:
        s = 1
    elif abs(e - sy0) < 1e-6:
        s = -1
    else:
        return []
    X0, Y0 = min(r[0] for r in poli), min(r[1] for r in poli)
    X1, Y1 = max(r[2] for r in poli), max(r[3] for r in poli)
    d = -1 if (sx0 - X0) >= (X1 - sx1) else 1
    x_far = X0 if d < 0 else X1
    x_in, x_out = (sx0, sx1) if d < 0 else (sx1, sx0)
    ux = lambda u: _r(x_far - d * u)   # noqa: E731   (u: distancia desde la punta lejana hacia la escalera)
    u_in, u_out = abs(x_in - x_far), abs(x_out - x_far)
    c0, c1 = sorted((e, e + s * w))
    y_front = Y0 if s > 0 else Y1
    y_back0 = c1 if s > 0 else c0
    y_back = Y1 if s > 0 else Y0
    D_f, D_b = abs(e - y_front), abs(y_back - y_back0)
    frente = _rect(ux(0), y_front, ux(u_in), e)
    if D_f < 0.6 or not _dentro(frente, poli):
        return []
    # la banda de atrás: hasta donde llegue dentro del polígono (la ranura o el borde)
    xs = sorted({v for q in poli for v in (q[0], q[2])}, key=lambda v: abs(v - x_far))
    u_b = 0.0
    for v in xs:
        u = abs(v - x_far)
        if u > 1e-6 and _dentro(_rect(ux(0), y_back0, ux(u), y_back), poli):
            u_b = u
    if D_b < 0.6 or u_b < 1.0:
        return []
    principal = next((r for r in recintos if r.tipo == "dorm_principal"), None)
    sats = _cadena([r for r in recintos if r.clase == "suite" and r is not principal])
    dorms = sorted([r for r in recintos if r.clase == "dormitorio"], key=lambda r: (-r.area, r.id))
    banos = [r for r in recintos if r.tipo == "bano"]
    empotrados = [r for r in recintos if r.clase == "empotrado"]
    extras = [r for r in recintos if r.clase in ("humedo", "otro") and r not in banos]
    if len(dorms) >= 2:
        fila_f = [dorms[0]] + banos + [dorms[1]]
        sobran_d = dorms[2:]
    else:
        fila_f = dorms + banos
        sobran_d = []
    # usuario (2026-12-24): suite invertida: vestier y baño principal en la punta lejana, el principal junto a la
    # ranura (cerca de la llegada), para que su puerta no quede frente a las de los dormitorios
    fila_b = sats + ([principal] if principal else [])
    # la de antes (principal en la punta lejana) queda de respaldo: la usa la variante cuyo 04 pide el principal a
    # una fachada lateral; `referencia` en el puntaje prefiere la invertida
    fila_v = ([principal] if principal else []) + sats
    planes = [(fila_f + sobran_d, fila_b + extras), (fila_f + sobran_d + extras, fila_b),
              (fila_f, fila_b + sobran_d + extras), (fila_f + sobran_d, fila_v + extras),
              (fila_f + sobran_d + extras, fila_v)]
    col = None
    if principal and len(sats) >= 2:
        # E5 (referencias): vestier y baño principal en una columna junto al principal, uno detrás del otro (el
        # vestier contra el pasillo, el baño al fondo); la banda de atrás no les da todo su fondo a cada uno
        col = Recinto("__columna_suite", "columna_suite", sum(r.area for r in sats), max(r.corto for r in sats),
                      max(r.corto for r in sats), 99.0, "suite")
        planes += [(fila_f + sobran_d, [col, principal] + extras), (fila_f + sobran_d + extras, [col, principal]),
                   (fila_f + sobran_d, [principal, col] + extras)]
        sats = sats + [col]
    salida, vistos = [], set()
    for ff, fb in planes:
        clave = (tuple(r.id for r in ff), tuple(r.id for r in fb))
        if clave in vistos:
            continue
        vistos.add(clave)
        vf = _anchos(ff, D_f, u_in, dz, sats)
        vf = _iguales(ff, vf, D_f, u_in, dz)
        vb = _anchos(fb, D_b, u_b, dz, sats)
        for af in vf:
            for ab in vb:
                for c in _cerrar(ff, af, fb, ab, u_in, u_b, u_out, D_f, D_b, ux, y_front, e, c0, c1, y_back0,
                                 y_back, s, poli, dz, empotrados, sats):
                    c["vestier_meta"] = sum(dz["vestier_prop"]) / 2 if dz["vestier_prop"][1] < 9 else None
                    if col is not None and col.id in c["rects"] and principal and principal.id in c["rects"]:
                        qc, qp = c["rects"][col.id], c["rects"][principal.id]
                        c["suite_lejos_x"] = qc[2] if (qc[0] + qc[2]) / 2 > (qp[0] + qp[2]) / 2 else qc[0]
                    if col is not None and col.id in c["rects"] and not _partir_columna(c, col, sats, s, dz):
                        continue
                    salida.append(c)
    return salida


def _suite_v6(c, piezas, q, s, dz):
    """V10 (usuario, 2026-12-24; reemplaza V6–V8): largos (vestier, baño) de la columna `q` a lo hondo, o None si
    no aplica. El baño fija su fondo mínimo según el nivel; el vestier toma el mayor paso que lo deja (dos closets
    2,20, uno 1,60): el ancho manda sobre la proporción. El baño se queda con el resto; si el vestier queda fuera de
    `vestier_columna` (meta ≈ 1/3 de la columna), aviso."""
    su = dz.get("suite") or {}
    pasos = sorted(float(v) for v in su.get("vestier_pasos_m") or ())
    if not pasos or len(piezas) != 2:
        return None
    iv = next((i for i, r in enumerate(piezas) if r.tipo == "vestier"), None)
    ib = next((i for i, r in enumerate(piezas) if r.tipo in ("bano_principal", "bano_vestier")), None)
    if iv is None or ib is None:
        return None
    nivel = dz.get("nivel", "opt")
    ancho, fondo = q[2] - q[0], q[3] - q[1]
    b_lo = float(((su.get("bano_fondo_m") or {}).get(nivel) or (2.4,))[0])
    b_lo = max(b_lo, piezas[ib].corto if ancho >= piezas[ib].largo - 1e-6 else piezas[ib].largo)
    cabe = [v for v in pasos if fondo - v >= b_lo - 1e-6]
    if not cabe:   # V10: el ancho del vestier manda; el baño baja de tipo si conserva su lado mínimo
        lado_b = piezas[ib].corto if ancho >= piezas[ib].largo - 1e-6 else piezas[ib].largo
        cabe = [pasos[0]] if fondo - pasos[0] >= lado_b - 1e-6 else []
    if not cabe:
        return None
    lv = cabe[-1]
    lb = _r(fondo - lv)
    info = {"vestier_m": lv, "bano_m": lb, "nivel": nivel, "avisos": [], "guardado": [],
            "vestier_columna_pct": round(100 * lv / fondo, 1)}
    info["bano_tipo"] = "lineal" if lb < 2.2 - 1e-6 else ("bañera" if (nivel == "max" and lb >= 2.8 - 1e-6)
                                                          else "dos bandas")
    info["cubiculo_inodoro"] = nivel in ("opt", "max") and lb >= 2.4 - 1e-6
    lo, hi = (float(v) for v in su.get("vestier_columna", (0.0, 1.0)))
    if not lo - 1e-6 <= lv / fondo <= hi + 1e-6:
        info["avisos"].append(f"vestier {100 * lv / fondo:.0f} % de la columna de la suite (meta ≈ 33 %, "
                              f"{100 * lo:.0f}–{100 * hi:.0f} %)")
    return (lv, lb, iv, ib, info)


def _partir_columna(c, col, sats, s, dz=None) -> bool:
    """Reparte la columna de la suite (`_dos_bandas`) a lo hondo: el vestier del lado del pasillo y el baño al fondo,
    cada uno con su lado mínimo. False si no caben."""
    q = c["rects"].pop(col.id)
    piezas = [r for r in sats if r is not col]   # vestier, baño (orden de la cadena)
    ancho = q[2] - q[0]
    fondo = q[3] - q[1]
    rngs = [_rango_largo(r, ancho, None) for r in piezas]
    if not all(rngs) or sum(x[0] for x in rngs) > fondo + 1e-6:
        return False
    objs = [min(max(r.area / ancho, lo), hi) for r, (lo, hi) in zip(piezas, rngs)]
    largos = _ajustar(objs, rngs, fondo)
    iv = next((i for i, r in enumerate(piezas) if r.tipo == "vestier"), None)
    pr = next((v for k, v in c["rects"].items() if k.startswith("dorm_principal")), None)
    if iv is not None and len(piezas) == 2 and pr is not None and c.get("vestier_meta"):
        # V5 (usuario, 2026-12-24): lo que sobra en la columna va primero al vestier (hasta su proporción con el
        # principal) y luego al baño
        ib = 1 - iv
        lv = min(max(c["vestier_meta"] * _area(pr) / ancho, rngs[iv][0], objs[iv]), rngs[iv][1])
        lb = fondo - lv
        if lb < rngs[ib][0] - 1e-6:
            lb = rngs[ib][0]
            lv = fondo - lb
        elif lb > rngs[ib][1] + 1e-6:
            lb = rngs[ib][1]
            lv = fondo - lb
        if rngs[iv][0] - 1e-6 <= lv <= rngs[iv][1] + 1e-6:
            largos = [_r(lv), _r(lb)] if iv == 0 else [_r(lb), _r(lv)]
    v6 = _suite_v6(c, piezas, q, s, dz or {})
    if v6 is not None:
        lv, lb, iv, ib, info = v6
        largos = [0.0, 0.0]
        largos[iv], largos[ib] = lv, lb
        c["suite"] = info
    if abs(sum(largos) - fondo) > 1e-3:
        return False
    y = q[1] if s > 0 else q[3]   # desde el pasillo
    for r, l in zip(piezas, largos):
        y1 = y + s * l
        c["rects"][r.id] = _rect(q[0], y, q[2], y1)
        y = y1
    if v6 is not None:   # barras del vestier (0,60) y blancos en la punta exterior del baño
        rv, rb = c["rects"][piezas[iv].id], c["rects"][piezas[ib].id]
        dos = info["vestier_m"] >= 2.1 - 1e-6
        ya, yb = rv[1], rv[3]
        lado_banio = yb if s > 0 else ya   # muro vestier–baño
        lado_pas = ya if s > 0 else yb     # muro vestier–pasillo
        sg = 1 if lado_pas == ya else -1
        info["guardado"].append({"tipo": "barra", "rect_m": _rect(rv[0], lado_pas, rv[2], lado_pas + sg * 0.6)})
        if dos or info["vestier_m"] >= 1.9 - 1e-6:   # V9: la puerta al baño en la punta lejana (fuera de la barra)
            prof = 0.6 if dos else 0.4
            lejos_x = rv[0] if c.get("suite_lejos_x") == rv[0] else rv[2]
            if lejos_x == rv[2]:
                info["guardado"].append({"tipo": "barra" if dos else "estantes",
                                         "rect_m": _rect(rv[0], lado_banio - sg * prof, rv[2] - 1.0, lado_banio)})
            else:
                info["guardado"].append({"tipo": "barra" if dos else "estantes",
                                         "rect_m": _rect(rv[0] + 1.0, lado_banio - sg * prof, rv[2], lado_banio)})
        if info.get("blancos"):
            bf = float((dz or {}).get("suite", {}).get("blancos_fondo_m", 0.6))
            ext = rb[2] if c.get("suite_lejos_x") != rb[0] else rb[0]
            info["guardado"].append({"tipo": "blancos", "rect_m": _rect(ext - bf, rb[1], ext, rb[3]) if ext == rb[2]
                                     else _rect(ext, rb[1], ext + bf, rb[3])})
    return True


def _anchos(fila, D, L, dz, sats) -> list:
    """Repartos del largo `L` de una banda de fondo `D` entre los recintos de `fila` (desde la punta lejana): el
    proporcional a las áreas y variantes con otro ancho para el recinto de la punta (de 0,3 en 0,3 m)."""
    if not fila:
        return [[]]
    rngs = [_rango_largo(r, D, None if r in sats else dz["puerta_lado"]) for r in fila]
    if not all(rngs) or sum(x[0] for x in rngs) > L + 1e-6:
        return []
    objs = [min(max(r.area / D, lo), hi) for r, (lo, hi) in zip(fila, rngs)]
    salida = [_ajustar(objs, rngs, L)]
    lo0, hi0 = rngs[0]
    k = 0
    while lo0 + k * 0.3 <= min(hi0, L - sum(x[0] for x in rngs[1:])) + 1e-6 and k < 12:
        a0 = _r(lo0 + k * 0.3)
        resto = _ajustar(objs[1:], rngs[1:], L - a0) if len(fila) > 1 else []
        cand = [a0] + resto
        if cand not in salida:
            salida.append(cand)
        k += 1
    return salida


def _iguales(fila, variantes, D, L, dz) -> list:
    """Usuario (2026-12-24): en la banda del frente (dormitorio, baño, dormitorio) los dos dormitorios tienen el
    mismo ancho. Deja solo los repartos iguales (y agrega el igual con el baño a su ancho de área); si la fila no es
    esa o no cabe, devuelve las variantes como venían."""
    dorms = [i for i, r in enumerate(fila) if r.clase == "dormitorio"]
    banos = [i for i, r in enumerate(fila) if r.tipo == "bano"]
    if len(fila) != 3 or len(dorms) != 2 or len(banos) != 1:
        return variantes
    b = fila[banos[0]]
    rb = _rango_largo(b, D, dz["puerta_lado"])
    rd = [_rango_largo(fila[i], D, dz["puerta_lado"]) for i in dorms]
    if not rb or not all(rd):
        return variantes
    ab = _r(min(max(b.area / D, rb[0]), rb[1]))
    ad = _r((L - ab) / 2)
    if any(ad < lo - 1e-6 for lo, _ in rd):
        return variantes
    igual = [ad if i in dorms else _r(L - 2 * ad) for i in range(3)]
    iguales = [v for v in variantes if abs(v[dorms[0]] - v[dorms[1]]) <= 0.05 + 1e-9]
    return [igual] + [v for v in iguales if v != igual]


def _cerrar(ff, af, fb, ab, u_in, u_b, u_out, D_f, D_b, ux, y_front, e, c0, c1, y_back0, y_back, s, poli, dz,
            empotrados, sats) -> list:
    """Los candidatos de un reparto: dónde termina el pasillo y quién absorbe la punta (ver `_dos_bandas`)."""
    pl = dz["puerta_lado"]

    def tramos_u(fila, anchos):
        out, u = [], 0.0
        for r, a in zip(fila, anchos):
            out.append((r, u, _r(u + a)))
            u = _r(u + a)
        return out, u
    tf, fin_f = tramos_u(ff, af)
    tb, fin_b = tramos_u(fb, ab)
    puertas = [(r, u0, u1) for r, u0, u1 in tf + tb if r not in sats]
    if not puertas:
        return []
    u_fin = min(min(u1, u_out) - pl for _, u0, u1 in puertas)   # el pasillo tiene que llegar hasta aquí
    if u_fin < -1e-6:
        return []
    u_fin = max(0.0, _r(u_fin))
    # usuario (2026-12-24): el pasillo no va de lado a lado ni deja bolsillos: termina en la última puerta y lo que
    # sigue lo absorbe el dormitorio de la punta (anexo, en `puerta`, o todo su ancho, en `absorbe_*`); sin `fondo`
    opciones = [("puerta", u_fin)]
    for punta, t_ in (("absorbe_frente", tf), ("absorbe_atras", tb)):
        if t_ and t_[0][0] not in sats:
            opciones.append((punta, t_[0][2]))
    salida = []
    for modo, u_end in opciones:
        if u_end > u_fin + 1e-6 and modo.startswith("absorbe"):
            # las demás puertas tienen que seguir sobre el pasillo más corto
            if any(min(u1, u_out) - max(u0, u_end) < pl - 1e-6 for r, u0, u1 in puertas
                   if not (modo == "absorbe_frente" and r is ff[0]) and not (modo == "absorbe_atras" and r is fb[0])):
                continue
        rects = {}
        for r, u0, u1 in tf:
            rects[r.id] = _rect(ux(u0), y_front, ux(u1), e)
        for r, u0, u1 in tb:
            rects[r.id] = _rect(ux(u0), y_back0, ux(u1), y_back)
        if modo == "absorbe_frente":
            r0 = rects[ff[0].id]
            rects[ff[0].id] = _rect(min(r0[0], ux(0), ux(u_end)), min(r0[1], c0), max(r0[2], ux(0), ux(u_end)),
                                    max(r0[3], c1))
        elif modo == "absorbe_atras":
            r0 = rects[fb[0].id]
            rects[fb[0].id] = _rect(min(r0[0], ux(0), ux(u_end)), min(r0[1], c0), max(r0[2], ux(0), ux(u_end)),
                                    max(r0[3], c1))
        pasillo = _rect(ux(u_end), c0, ux(u_out), c1)
        if not _dentro(pasillo, poli):
            continue
        anexos: dict = {}
        if modo == "puerta" and u_end > 0.3:   # la punta del pasillo es del dormitorio de la punta (anexo)
            duenno = next((f[0] for f in (ff, fb) if f and f[0].clase == "dormitorio"), None)
            if duenno is None:
                continue
            anexos.setdefault(duenno.id, []).append(_rect(ux(0), c0, ux(u_end), c1))
        cerca = {}
        bano_f = next((r for r, _, _ in tf if r.tipo == "bano"), None)
        if bano_f is not None:   # usuario (2026-12-24): las puertas de los dormitorios, junto al baño del medio
            q = rects[bano_f.id]
            cerca = {r.id: ((q[0] + q[2]) / 2, (q[1] + q[3]) / 2) for r, _, _ in tf if r.clase == "dormitorio"}
        tramos = [pasillo]
        ocupado = list(rects.values()) + [pasillo] + [a for v in anexos.values() for a in v]
        resto = list(poli)
        for o in ocupado:
            resto = restar_rect(resto, o)
        resto = [r for r in fusionar([_rect(*r) for r in resto]) if _area(r) > 1e-3]
        sobrante = []
        for q in resto:   # las astillas junto al pasillo (el hall frente a la ranura) son circulación
            if min(q[2] - q[0], q[3] - q[1]) < 0.35 and _borde_comun(q, pasillo):
                tramos.append(q)
            else:
                sobrante.append(q)
        fallas = []
        rr = {}
        for r in empotrados:
            hecho = False
            # usuario (2026-12-24, opción b): blancos en un nicho del muro del pasillo, sacado del dormitorio junto a
            # la escalera en su punta lejos del baño (su puerta queda junto al baño), a ≥ 0,6 m de su puerta
            cerca_esc = tf[-1] if tf and tf[-1][0].clase == "dormitorio" else None
            if cerca_esc is not None:
                rd, u0, u1 = cerca_esc
                ln = _r(max(0.9, min(1.2, r.area / FONDO_EMPOTRADO)))   # crítico: 0,9 a 1,2 de frente
                if (u1 - ln) - u0 >= pl + 0.6 - 1e-6 and D_f - FONDO_EMPOTRADO >= 1.5:
                    y_n = e - s * FONDO_EMPOTRADO
                    rr[r.id] = _rect(ux(u1 - ln), y_n, ux(u1), e)
                    rects[rd.id] = _rect(ux(u0), y_front, ux(u1 - ln), e)
                    anexos.setdefault(rd.id, []).append(_rect(ux(u1 - ln), y_front, ux(u1), y_n))
                    continue
            # si no: del lado del pasillo del baño principal o del vestier (que se entran por la suite y tienen fondo
            # de sobra), o de un sobrante junto al pasillo
            for t_r, u0, u1 in tb:
                if t_r not in sats or u1 - u0 < 0.9 - 1e-6:
                    continue
                rect_s = rects[t_r.id]
                prof = abs(rect_s[3] - rect_s[1])
                if prof - FONDO_EMPOTRADO < t_r.largo - 1e-6 and prof - FONDO_EMPOTRADO < t_r.corto - 1e-6:
                    continue
                y_n = (y_back0, y_back0 + s * FONDO_EMPOTRADO)
                n_ = _rect(ux(u0), y_n[0], ux(u1), y_n[1])
                rr[r.id] = n_
                rects[t_r.id] = _rect(ux(u0), y_n[1], ux(u1), y_back)
                hecho = True
                break
            if hecho:
                continue
            for sb in sorted(sobrante, key=_area, reverse=True):
                b = _borde_comun(sb, pasillo)
                if b is None or _largo_tramo(b) < 0.9 - 1e-6:
                    continue
                n_ = _nicho(sb, b, min(_largo_tramo(b), max(r.area / FONDO_EMPOTRADO, 0.9)))
                if n_:
                    rr[r.id] = n_
                    sobrante.remove(sb)
                    sobrante.extend(x for x in _menos(sb, n_) if _area(x) > 1e-3)
                    hecho = True
                    break
            if not hecho:
                fallas.append(f"{r.id} (empotrado) sin lugar junto al pasillo")
        rects.update(rr)
        largo = max(0.0, u_in - u_end)   # el hall frente a la escalera no es largo de pasillo
        salida.append({"tramos": tramos, "remate": None, "rects": rects, "sobrante": sobrante, "fallas": fallas,
                       "anexos": anexos, "cerca": cerca,
                       "legs": [("referencia", modo, round(u_end, 2), tuple(af), tuple(ab))],
                       "largo_pasillo": largo, "circ_m2": sum(_area(t) for t in tramos),
                       "pasillo_sobra_m": round(max(0.0, (u_fin - u_end) if modo != "fondo" else
                                                    (u_fin - (FONDO_EMPOTRADO if rr else 0.0))), 2)})
    return salida
