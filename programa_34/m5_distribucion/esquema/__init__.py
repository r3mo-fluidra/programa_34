"""Esquema de zonas y ejes del m5 (etapa Z1 de doc/plan_m5_zonas_ejes.md): bloques por zona alineados a ejes
comunes a los pisos, con sus conexiones, antes de distribuir los recintos.

`esquemas(ctx, poligonos, frente, config, lote=None)` devuelve los `max_candidatos` mejores esquemas de una variante
(los válidos primero). Sin azar. En Z1 no escribe en el 05 (decisión E2): lo usan la herramienta
`herramientas/dibujar_esquema.py` y las pruebas.

Decisiones del usuario que fija este módulo: el patio va siempre al fondo y el retiro lateral del lado sin garaje es
la circulación exterior de la vía al patio (E1); los baños de arriba buscan apilarse sobre mudroom, lavandería o medio
baño, y `apilar` del 04 solo puntúa (E3); habitable sobre el garaje solo si ninguna otra tipología pasa los descartes,
con viga declarada (E4); la cocina va en el bloque social, con borde servicio–social ≥ 2,7 m (S1) y el ancla «cocina
toca el acceso servicio–social» para Z3.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from programa_34.m5_distribucion.esquema import reglas
from programa_34.m5_distribucion.esquema.accesos import Acceso, ancla_cocina, datos_accesos
from programa_34.m5_distribucion.esquema.accesos import accesos as calcular_accesos
from programa_34.m5_distribucion.esquema.dimensionar import Demanda, demandas, forma_escalera, pasillo_m2
from programa_34.m5_distribucion.esquema.ejes import contornos, restar, trazar, unir
from programa_34.m5_distribucion.esquema.modelos import (Bloque, Conexion, ConfigEsquema, Eje, Esquema, Semilla,
                                                         config_esquema)
from programa_34.m5_distribucion.esquema.tipologias import (CON_PRIVADO, SIN_PRIVADO, VACIOS, NoCabe, _minimo, celdas,
                                                            apoyo_envolvente, espejo, expandir, hojas, huella_alta,
                                                            piso_1, ranura_de)

__all__ = ["Acceso", "ConfigEsquema", "Esquema", "PisoUno", "Semilla", "bloques_piso_1", "config_esquema",
           "datos_accesos", "esquemas", "reparto_inicial"]

COCINA = ("cocina",)
MUDROOM = ("mudroom", "lavanderia")
PARTE_L = 0.3       # estimación inicial de la parte en L de un bloque (luego, lo que toma de verdad)


def _caja(p):
    """(x0, y0, x1, y1) de un polígono del 02: la lista de vértices o el (x, y, ancho, largo) de `poligonos_por_piso`."""
    if len(p) == 4 and all(isinstance(v, (int, float)) for v in p):
        return p[0], p[1], p[0] + p[2], p[1] + p[3]
    xs, ys = [v[0] for v in p], [v[1] for v in p]
    return min(xs), min(ys), max(xs), max(ys)


def _xyxy(r):
    x, y, w, h = r
    return (x, y, x + w, y + h)


def _area(rs) -> int:
    return sum((r[2] - r[0]) * (r[3] - r[1]) for r in rs)


def _mins(dem: dict, ce: ConfigEsquema, escalera) -> dict:
    """Lado mínimo (celdas en x, en y) de cada hoja del piso 1."""
    g = ce.grilla_m
    mins = {}
    for (p, n), d in dem.items():
        if p != 1:
            continue
        lado = celdas(d.lado_min_m, g)
        if n == "garaje":
            mins[n] = (celdas(ce.garaje_frente_min_m, g), lado)
            d.programa_m2 = max(d.programa_m2, mins[n][0] * mins[n][1] * g * g)   # el portón con sus márgenes (S4)
        elif n == "escalera":
            mins[n] = (celdas(escalera[0], g), celdas(escalera[1], g))
        elif n == "privado":
            lado = max(lado, celdas(ce.privado_ancho_min_m, g))
            mins[n] = (lado, lado)
        elif n == "entrada":
            lado = max(lado, celdas(ce.entrada_lado_min_m, g))
            mins[n] = (lado, lado)
        else:
            mins[n] = (lado, lado)
        mins[n + "*"] = (celdas(ce.conexion_min["interior"], g),) * 2
    mins["entrante"] = (1, celdas(ce.entrante_lado_min_m, g))   # el escalón: su fondo mínimo; el ancho, la columna
    if "servicio" in mins:   # `servicio!`: su lado contra lo social da el borde servicio–social (S1)
        s = mins["servicio"]
        mins["servicio!"] = (s[0], max(s[1], celdas(ce.conexion_min["servicio_social"], g)))
    if "privado" in mins and "garaje" in mins:   # `privado!`: pasa la columna del garaje con una puerta
        mins["privado!"] = (max(mins["privado"][0], mins["garaje"][0] + celdas(ce.conexion_min["interior"], g)),
                            mins["privado"][1])
    if "garaje" in mins and "social" in mins:   # `social^`: lo social al fondo, más ancho que la columna del garaje
        mins["social^"] = (mins["garaje"][0] + celdas(ce.conexion_min["interior"], g), mins["social"][1])
    return mins


@dataclass(frozen=True)
class PisoUno:
    """Lo que el piso 1 de una variante necesita para probar tipologías (cabida y `esquemas`)."""
    dem: dict          # {(piso, bloque): Demanda}
    escalera: tuple | None
    mins: dict         # {hoja: (celdas en x, en y)}
    grupo: list        # el grupo de la entrada (EG)
    arboles: list      # [(nombre, árbol expandido)] de la familia que aplica, en el orden de tipologias.py


def bloques_piso_1(ctx, ce: ConfigEsquema) -> PisoUno:
    """Demandas, mínimos y tipologías del piso 1 de la variante `ctx` (lo que `esquemas` calcula antes de probar)."""
    dem = demandas(ctx, ce)
    escalera = forma_escalera(ctx)
    bloques1 = {n for (p, n) in dem if p == 1}
    grupo = ["entrada"] + (["flex"] if "flex" in bloques1 else []) + (["escalera"] if "escalera" in bloques1 else [])
    # en 2 pisos la escalera va en el grupo de la entrada salvo que la tipología la ponga en otro lado
    arboles = CON_PRIVADO if "privado" in bloques1 else SIN_PRIVADO
    mins = _mins(dem, ce, escalera)
    lista = [(n, expandir(a, grupo)) for n, a in arboles.items() if "escalera" in bloques1 or "escalera" not in hojas(a)]
    return PisoUno(dem, escalera, mins, grupo, lista)


def reparto_inicial(ctx, pu: PisoUno, ce: ConfigEsquema, arbol) -> tuple[dict, dict]:
    """(mínimos, objetivos en celdas) con los que `_un_esquema` hace su primer reparto del piso 1 (sin las vueltas
    del punto fijo: la parte en L con su estimación `PARTE_L` y sin el pasillo del privado). Lo usa la cabida."""
    g = ce.grilla_m
    c2 = g * g
    mins, dem = pu.mins, pu.dem
    if ce.social_fondo_l_min_m and len(ctx.pisos) > 1 and "social*" in hojas(arbol) and "social" in mins:
        mins = {**mins, "social": (mins["social"][0], min(mins["social"][1], celdas(ce.social_fondo_l_min_m, g)))}
    relleno = {h[:-1] for h in hojas(arbol) if h.endswith("*")}
    extra = {n: PARTE_L * dem[(1, n)].objetivo(ce) / c2 for n in relleno}
    obj = {n: dem[(1, n)].objetivo(ce) / c2 - extra.get(n, 0) for (p, n) in dem if p == 1}
    obj["entrante"] = max(ce.entrante_area_min_m2 / c2, 1.0)
    obj.update({n + "*": extra[n] for n in relleno})
    obj.update({h: obj[h[:-1]] for h in hojas(arbol) if h.endswith(("^", "!"))})
    return mins, obj


def _un_esquema(ctx, dem, ce, nombre, arbol, espejar, ancho, ancho_lote, fondo_max, mins, escalera, permitir_garaje,
                origen, huella_max, lote, extra_privado: int = 0, semilla: Semilla | None = None) -> Esquema | None:
    """Un esquema de la tipología `arbol` con la huella de `ancho` celdas, pegada al lateral del garaje (el otro
    retiro queda para la circulación exterior, E1). None si la tipología no cabe."""
    g = ce.grilla_m
    c2 = g * g
    # etapa 4, 1a (B1 opción a, usuario 2026-12-24): con lo social en L, su franja del fondo puede bajar a
    # `social_fondo_l_min_m` (el comedor detrás del servicio); el muro trasero de los dos pisos avanza (solo en 2 pisos)
    b1 = bool(ce.social_fondo_l_min_m and len(ctx.pisos) > 1 and "social*" in hojas(arbol) and "social" in mins)
    if b1:
        mins = {**mins, "social": (mins["social"][0], min(mins["social"][1], celdas(ce.social_fondo_l_min_m, g)))}
    relleno = {h[:-1] for h in hojas(arbol) if h.endswith("*")}
    pas1 = {}
    extra = {n: PARTE_L * dem[(1, n)].objetivo(ce) / c2 for n in relleno}
    for _ in range(3):   # punto fijo: lo que toma la parte en L y el pasillo del privado cambian los objetivos
        obj = {n: dem[(1, n)].objetivo(ce, pas1.get(n, 0.0)) / c2 - extra.get(n, 0) for (p, n) in dem if p == 1}
        obj["entrante"] = max(ce.entrante_area_min_m2 / c2, 1.0)
        if "privado" in obj:   # Z3 en el bucle: filas de más para el privado, hasta que la zona se llene
            obj["privado"] += extra_privado * ancho
        obj.update({n + "*": extra[n] for n in relleno})
        obj.update({h: obj[h[:-1]] for h in hojas(arbol) if h.endswith(("^", "!"))})
        try:
            hs, fondo = piso_1(arbol, ancho, fondo_max, mins, obj)
        except NoCabe:
            return None
        extra = {n: hs[n + "*"][2] * hs[n + "*"][3] for n in relleno}
        if "privado" in hs:   # el pasillo, por el lado largo de la parte principal
            pas1["privado"] = pasillo_m2(ce, "privado", hs["privado"][2] * g, hs["privado"][3] * g)
    if espejar:
        corrida = ancho_lote - ancho
        hs = {k: (x + corrida, y, w, h) for k, (x, y, w, h) in espejo(hs, ancho).items()}
    hx = ancho_lote - ancho if espejar else 0
    banda = _xyxy(hs["social"]) if b1 and "social" in hs else None   # 1a: la franja social del fondo
    if banda and banda[3] - banda[1] >= celdas(dem[(1, "social")].lado_min_m, g):
        banda = None   # tiene su lado mínimo de siempre: no es la franja de B1
    piso1: dict = {}
    entrantes = [_xyxy(hs.pop(v)) for v in VACIOS if v in hs]   # escalón: antejardín que entra en la huella
    for h, r in hs.items():
        piso1.setdefault(h.rstrip("*^!"), []).append(_xyxy(r))
    if escalera and "escalera" in piso1 and len(ctx.pisos) > 1:
        _escalera_justa(piso1, celdas(escalera[0], g), celdas(escalera[1], g), celdas(ce.entrada_lado_min_m, g))
    pie = None
    if escalera and "escalera" in piso1 and len(ctx.pisos) > 1 and ce.pie_escalera_m:
        pie = _pie_escalera(piso1, celdas(ce.pie_escalera_m, g))
        if pie:   # el vestíbulo detrás de la U es circulación de la entrada (su objetivo lo incluye)
            pas1["entrada"] = _area([pie]) * c2
    resto = None
    if ce.servicio.get("justo") and "servicio" in piso1:
        resto = _servicio_justo(piso1, ctx, dem, ce, hx, hx + ancho)
    huella1 = (hx, 0, hx + ancho, fondo)
    pisos = {1: piso1}
    muros_nuevos: dict = {}   # etapa 4 (machones): muros del piso 1 que no son borde de bloque, bajo una viga alta
    sobre_garaje = False
    pas_alto = {}
    ranura = None
    if len(ctx.pisos) > 1:
        humedos = [r for n, rs in piso1.items() for r in rs
                   if any(t in ce.apilar_sobre for e in dem[(1, n)].espacios for t in ctx.espacios[e].tipos)]
        muros1 = contornos(piso1)
        alto = None
        # R2-A (usuario, 2026-12-23, noche): el rincón detrás de la escalera; si el programa trae un loft (lo social
        # de arriba) va ahí, siempre
        celdas_r = (celdas(ce.ranura_ancho_m, g) if ce.ranura_ancho_m else 0, celdas(ce.ranura_hall_m, g))
        loft = (2, "social") in dem
        # en el min la ranura es techo (usuario, 2026-12-23, noche): el estudio sale en las mutaciones (opt, max)
        celdas_r = celdas_r if (loft or _nivel(ctx.id) != "min") else (celdas_r[0], celdas_r[1], False)
        if ce.muro_alto_descarte:   # A4 (usuario, 2026-12-24): el borde de la ranura llega a la punta de un muro
            celdas_r = _ranura_en_muro(piso1["escalera"][0], celdas_r, muros1, fondo, hx)
        for _ in range(2):
            objetivo = sum(d.objetivo(ce, pas_alto.get(n, 0.0)) for (p, n), d in dem.items() if p == 2) / c2
            objetivo += extra_privado * ancho   # Z3 en el bucle: filas de más para el privado alto
            alto = huella_alta(piso1, piso1["escalera"][0], objetivo, muros1, permitir_garaje, humedos, ce.puntaje, g,
                               celdas(ce.brazo_min_m, g), int(ce.brazo_tolerancia_m2 / c2 + 1e-9),
                               semilla.alto if semilla else (), celdas_r, loft,
                               int(ce.viga_max_m / g + 1e-9) if ce.muro_alto_descarte else 0,
                               celdas(ce.un_piso_fondo_min_m, g) if ce.un_piso_fondo_min_m else 0,
                               int(ce.machon_max_m / g + 1e-9))
            if alto is None:
                return None
            privado = alto[1]
            pas_alto["privado"] = pasillo_m2(ce, "privado", (privado[0][2] - privado[0][0]) * g,
                                             (privado[0][3] - privado[0][1]) * g)
        forma_alta, privado, _, tomada = alto
        pisos[2] = {"escalera": list(piso1["escalera"]), "privado": privado}
        caja = (min(r[0] for r in forma_alta), min(r[1] for r in forma_alta),
                max(r[2] for r in forma_alta), max(r[3] for r in forma_alta))
        rn = tomada or ranura_de(piso1["escalera"][0], caja, celdas_r[0], celdas_r[1])
        if tomada:
            nombre_r = "social" if loft else "estudio"
            pisos[2][nombre_r] = [tomada]
            if not loft:   # estudio abierto con el área que el alto pide de más (sin programa propio)
                dem = dict(dem)
                dem[(2, "estudio")] = Demanda("estudio", 2, [], _area([tomada]) * c2, 3.0)
            ranura = {"uso": "loft" if loft else "estudio", "bloque": nombre_r}
        elif rn:
            ranura = {"uso": "techo"}
        if rn:
            ranura["rect"] = rn
        sobre_garaje = reglas.sobre(forma_alta, piso1.get("garaje", []))
    # A1–A3 (usuario, 2026-12-24): cómo se apoya cada tramo del envolvente del alto que no cae sobre un borde de bloque
    apoyos = []
    if 2 in pisos:
        env2 = contornos({"alto": [r for rs in pisos[2].values() for r in rs]})
        un_piso = celdas(ce.un_piso_fondo_min_m, g) if ce.un_piso_fondo_min_m else 0
        for k, ts in sorted(env2.items()):
            for a, b in restar(ts, muros1.get(k, [])):
                ap = apoyo_envolvente(k, a, b, piso1.get("garaje", []), piso1.get("social", []), fondo,
                                      int(ce.viga_max_m / g + 1e-9), un_piso, muros1, int(ce.machon_max_m / g + 1e-9))
                apoyos.append((k, (a, b), ap))
                for d_, p_, m0, m1 in (ap or {}).get("machones", []):
                    muros_nuevos[(d_, p_)] = unir(muros_nuevos.get((d_, p_), []) + [(m0, m1)])
    ejes, medidas = trazar(piso1, pisos.get(2, {}), int(ce.luz_max_m / g + 1e-9), int(ce.luz_garaje_m / g + 1e-9),
                           int(ce.arriostramiento_max_m / g + 1e-9), huella1, muros_nuevos)
    conex = reglas.conexiones(pisos, huella1, ce, Conexion, entrantes)
    motivos = reglas.descartes(pisos, conex, ce, huella1, huella_max, entrantes)
    # bloques en metros
    ox, oy = origen
    m = lambda r: (round(ox + r[0] * g, 3), round(oy + r[1] * g, 3), round(ox + r[2] * g, 3), round(oy + r[3] * g, 3))  # noqa: E731
    bloques, formas, area_dif, prog_tot, real_tot = {}, 0, 0.0, 0.0, 0.0
    faltante = 0.0   # opción (a): puntos de % que le faltan a cada bloque habitable sobre un 3 % tolerado
    formas_det = []  # [(piso, bloque, motivo)] de cada penalización de forma, para explicar el puntaje
    circ = {"escalera_m2": 0.0, "pasillo_m2": 0.0, "holgura_m2": 0.0}
    for p, bs in pisos.items():
        lista = []
        pas = pas1 if p == 1 else pas_alto
        for n, rs in bs.items():
            d = dem[(p, n)]
            objetivo = d.objetivo(ce, pas.get(n, 0.0))
            b = Bloque(n, p, [m(r) for r in rs], objetivo, list(d.espacios), d.programa_m2, pas.get(n, 0.0))
            lista.append(b)
            # el pie de la U es un paso (fondo del vestíbulo), no un lado del programa de la entrada
            rs_forma = [r for r in rs if r != pie] if (p == 1 and n == "entrada" and pie) else rs
            if p == 1 and n == "social" and resto:   # el sobrante del servicio: la cocina avanza sobre la franja
                rs_forma = [r for r in rs_forma if r != resto]
            lado_de = {banda: ce.social_fondo_l_min_m} if (p == 1 and n == "social" and banda) else None
            avisos = reglas.forma(rs_forma, d.lado_min_m if n != "escalera" else min(escalera), ce, n, lado_de)
            formas += len(avisos)
            formas_det += [(p, n, a) for a in avisos]
            area_dif += abs(b.area_m2 - objetivo)
            if n not in ("garaje", "escalera") and objetivo:
                faltante += max(0.0, 100 * (objetivo - b.area_m2) / objetivo - 3)
            if n != "garaje":
                real_tot += b.area_m2
                if n == "escalera":
                    circ["escalera_m2"] += b.area_m2
                else:
                    prog_tot += d.programa_m2
                    circ["pasillo_m2"] += b.pasillo_m2
                    circ["holgura_m2"] += max(0.0, b.area_m2 - d.programa_m2 - b.pasillo_m2)
        def piezas(b):   # el pie de la U (entrada) y el sobrante del servicio (social) no cuentan como pieza
            extra = (p == 1 and b.nombre == "entrada" and pie) or (p == 1 and b.nombre == "social" and resto)
            return len(b.rects) - (1 if extra else 0)
        eles = [b.nombre for b in lista if piezas(b) >= 2]
        formas += max(0, len(eles) - 1)   # S3: a lo más una L por piso
        formas_det += [(p, n, f"otra L en el piso ({', '.join(eles)})") for n in eles[1:]]
        tres = [b.nombre for b in lista if piezas(b) >= 3]
        formas += len(tres)               # privado alto que envuelve el garaje: más de una L
        formas_det += [(p, n, "más de una L (3 piezas)") for n in tres]
        bloques[p] = sorted(lista, key=lambda b: b.nombre)
    obj_tot = sum(b.area_objetivo_m2 for bs in bloques.values() for b in bs)
    # E2-D2: circulación = escalera + pasillos; la holgura de los bloques se mide aparte (no es circulación)
    circ_pct = round(100 * (circ["escalera_m2"] + circ["pasillo_m2"]) / real_tot, 1) if real_tot else 0.0
    lo, hi = ce.circ_meta_pisos.get(len(ctx.pisos), ce.circ_meta)
    # crujías y muros altos
    crujias = [(c * g, n) for c, n, _ in medidas["crujias"]]
    exceso = sum(max(0.0, c - (ce.luz_garaje_m if n == "garaje" else ce.luz_max_m)) for c, n in crujias)
    def tramo_m(dir_, pos, a, b):
        base_o = oy if dir_ == "x" else ox
        return {"dir": dir_, "pos_m": round((ox if dir_ == "x" else oy) + pos * g, 3),
                "desde_m": round(base_o + a * g, 3), "hasta_m": round(base_o + b * g, 3),
                "largo_m": round((b - a) * g, 3)}
    vigas, sin_apoyo = [], []
    if ce.muro_alto_descarte:   # A1–A5: solo el envolvente carga; los muros interiores del alto no (cerchas)
        for (dir_, pos), (a, b), ap in apoyos:
            if ap is None:
                sin_apoyo.append(tramo_m(dir_, pos, a, b))
                continue
            v = {**tramo_m(dir_, pos, a, b), "tipo": ap["tipo"]}
            if ap["tipo"] == "viga":
                base_o = oy if dir_ == "x" else ox
                v["apoyos_m"] = [round(base_o + t * g, 3) for t in ap["apoyos"]]
                v["tramo_max_m"] = round(max(q - p for p, q in zip(ap["apoyos"], ap["apoyos"][1:])) * g, 3)
            vigas.append(v)
        if sin_apoyo:
            motivos.append(f"envolvente del alto sin muro debajo {sum(t['largo_m'] for t in sin_apoyo):.1f} m")
    else:
        for (dir_, pos), (a, b) in medidas["tramos_altos_sin_muro"]:
            t = tramo_m(dir_, pos, a, b)
            (vigas if (b - a) * g <= ce.viga_max_m + 1e-6 else sin_apoyo).append(t)
    interiores = sum(b - a for (k, (a, b)) in medidas["tramos_altos_sin_muro"]
                     if not any(k == k2 and a < b2 and b > a2 for k2, (a2, b2), _ in apoyos)) * g
    nuevos_m = [tramo_m(d, p, a, b) for (d, p), ts in sorted(muros_nuevos.items()) for a, b in ts]
    columnas = _columnas(ejes, piso1, ce, ox, oy) if ce.columnas_sep_max_m else []
    # implantación, apilar (E3), patio y exteriores
    hacia = ctx.implantacion.get("social_hacia")
    soc = piso1.get("social", [])
    toca = {"via": any(r[1] == 0 for r in soc),
            "fondo": any(r[3] == fondo for r in soc),
            "lateral": any(r[0] == hx or r[2] == hx + ancho for r in soc)}
    # `social_hacia: via`: lo social toca el patio (E1) y mira a la vía por la franja delantera; no tiene que tocarla
    # (decisión del usuario del 2026-12-22)
    impl = 0 if toca.get(hacia, True) or (hacia == "via" and toca["fondo"]) else 1
    apilar_mal = 0
    for arriba, abajo in ctx.apilar:
        hum = [r for n, rs in piso1.items() for r in rs
               if any(t in ce.apilar_sobre or e in abajo for e in dem[(1, n)].espacios
                      for t in ctx.espacios[e].tipos if t not in COCINA)]
        alto_rs = pisos.get(ctx.espacios[arriba].planta, {}).get("privado", []) if arriba in ctx.espacios else []
        apilar_mal += not any(reglas.sobre([a], [h]) for a in alto_rs for h in hum)
    hx0, hy0, hx1, hy1 = m(huella1)
    lx0, ly0, lx1, ly1 = lote if lote else (hx0, hy0, hx1, hy1)
    garaje_izq = not espejar
    if entrantes:
        envolvente_entrante = [m(e) for e in entrantes]
    exteriores = {"antejardin": (lx0, ly0, lx1, hy0), "patio": (lx0, hy1, lx1, ly1),
                  "circulacion_exterior": (hx1, hy0, lx1, hy1) if garaje_izq else (lx0, hy0, hx0, hy1)}
    for k, e in enumerate(entrantes):
        exteriores["antejardin_entrada" if k == 0 else f"antejardin_entrada_{k}"] = m(e)
    patio_lado = min(lx1 - lx0, ly1 - hy1)
    partes = {"area_pct": round(100 * area_dif / obj_tot, 2), "faltante_bloque_pct": round(faltante, 1),
              "crujia_exceso_m": round(exceso, 2),
              "muro_alto_sin_apoyo_m": round(sum(t["largo_m"] for t in sin_apoyo), 2),
              "conexiones_cortas": sum(1 for c in conex if not c.obligatoria and not c.cumple),
              "formas": formas, "implantacion": impl, "apilar": apilar_mal, "sobre_garaje": int(sobre_garaje),
              "circulacion_fuera_pct": round(max(0.0, lo - circ_pct, circ_pct - hi), 1),
              "patio": int(patio_lado < ce.patio_lado_min_m - 1e-6)}
    # envolvente
    huellas = {1: m(huella1)}
    envolvente = {"tipo": "escalonada" if entrantes else "rectangular", "huellas_m": huellas, "recorte": []}
    if entrantes:
        envolvente["entrante_m"] = [m(e) for e in entrantes]
        envolvente["nota"] = ("el garaje sale al frente; el escalón es antejardín delante de la entrada; muro del "
                              "escalón: línea de arriostramiento; esquina entrante con poste lleno")
    if 2 in pisos:
        rect = (min(r[0] for rs in pisos[2].values() for r in rs), min(r[1] for rs in pisos[2].values() for r in rs),
                max(r[2] for rs in pisos[2].values() for r in rs), max(r[3] for rs in pisos[2].values() for r in rs))
        huellas[2] = m(rect)
        pct = 100 * _area(forma_alta) / _area([huella1])
        envolvente["alto_sobre_bajo_pct"] = round(pct, 1)
        if pct < ce.rectangular_min_pct:
            envolvente["tipo"] = "escalonada"
        envolvente["recorte"] = ([{"dir": "y", "pos_m": huellas[2][1]}] if rect[1] > 0 else []) + \
            ([{"dir": "y", "pos_m": huellas[2][3]}] if rect[3] < fondo else []) + \
            ([{"dir": "x", "pos_m": huellas[2][0]}] if rect[0] > hx else []) + \
            ([{"dir": "x", "pos_m": huellas[2][2]}] if rect[2] < hx + ancho else [])
        if sobre_garaje:
            envolvente["viga_garaje"] = ("habitable sobre el garaje (E2-D1): viga declarada (R2); cielo del garaje con "
                                         "yeso tipo X de 5/8 in (CRC R302.6)")
    # anclas para Z3: la cocina (o el fusionado que la cubre) toca el acceso servicio–social; el mudroom, el mismo
    cocina = [e for e in dem.get((1, "social"), dem[(1, "entrada")]).espacios
              if any(t in COCINA for t in ctx.espacios[e].tipos)]
    mud = [e for e in dem.get((1, "servicio"), dem[(1, "entrada")]).espacios
           if any(t in MUDROOM for t in ctx.espacios[e].tipos)]
    anclas = [{"recinto": e, "toca": "servicio-social", "bloque": "social"} for e in cocina[:1]] + \
             [{"recinto": e, "toca": "servicio-social", "bloque": "servicio"} for e in mud[:1]]
    ejes_m = []
    for i, ((dir_, pos), e) in enumerate(ejes.items()):
        base, otro = (ox, oy) if dir_ == "x" else (oy, ox)
        conv = lambda ts: [(round(otro + a * g, 3), round(otro + b * g, 3)) for a, b in ts]  # noqa: E731
        ejes_m.append(Eje(f"{'L' if dir_ == 'x' else 'T'}{i}", dir_, round(base + pos * g, 3), e["origen"],
                          conv(e["tramos"]), conv(e["sin_muro"])))
    alto_priv = [b for b in bloques.get(2, []) if b.nombre == "privado"]
    faltante = round(100 * (1 - alto_priv[0].area_m2 / alto_priv[0].area_objetivo_m2), 1) if alto_priv else 0.0
    medido = {
        "privado_alto_faltante_pct": faltante,
        "ranura": None if ranura is None else {**{k: v for k, v in ranura.items() if k != "rect"},
                                               **({"rect_m": m(ranura["rect"])} if "rect" in ranura else {})},
        "circulacion": {**{k: round(v, 2) for k, v in circ.items()}, "pct": circ_pct, "meta_pct": [lo, hi],
                        "holgura_pct": round(100 * circ["holgura_m2"] / real_tot, 1) if real_tot else 0.0},
        "crujia_max_con_piso_m": round(max((c for c, _ in crujias), default=0.0), 2),
        "ejes_sin_muro": sum(1 for e in ejes_m if e.sin_muro),
        "ejes_sin_muro_m": round(sum(b - a for e in ejes_m for a, b in e.sin_muro), 2),
        "vigas_declaradas": vigas, "muro_alto_sin_apoyo": sin_apoyo,
        "machones_p1": nuevos_m, "ejes_columnas": columnas,
        "muros_interiores_alto_sin_carga_m": round(interiores, 2),
        "patio_lado_m": round(patio_lado, 2), "social_toca": [k for k, v in toca.items() if v],
        "s12": "sin dato de movilidad reducida en el 04: no aplica",
        "descartes": list(motivos), "penalizaciones": partes,
        "formas_detalle": [{"piso": p, "bloque": n, "motivo": a} for p, n, a in formas_det],
    }
    if resto:
        medido["servicio_sobrante_a_social_m"] = m(resto)
    if ce.sin_mudroom:
        medido["sin_mudroom"] = True
    fijos = tuple((n, piso1[n][0]) for n in ("garaje", "escalera") if n in piso1)
    areas = tuple((p, b.nombre, round(b.area_m2, 2)) for p, bs in bloques.items() for b in bs
                  if b.nombre not in ("garaje", "escalera"))
    propia = Semilla(ctx.id, nombre, espejar, ancho, fijos, tuple(forma_alta) if 2 in pisos else (), areas)
    if semilla is not None:   # E2-D8: lo que se movió respecto del min es conflicto de la mutación (se reporta)
        antes = dict(semilla.fijos)
        def corre(n, a, r):   # 1c (usuario, 2026-12-24): la escalera se corre solo por el ensanche del max
            return (ce.max_crece_en_ancho and n == "escalera" and (a[1], a[3]) == (r[1], r[3])
                    and a[2] - a[0] == r[2] - r[0] and 0 < abs(r[0] - a[0]) <= ancho - semilla.ancho)
        conflictos = [f"{n} se movió o cambió de medida respecto del min" for n, r in fijos
                      if n in antes and tuple(antes[n]) != tuple(r) and not corre(n, tuple(antes[n]), r)]
        if ce.mutacion_areas_crecen:   # etapa 4, 1d: área(min) ≤ área(opt) ≤ área(max) en cada bloque
            ahora = {(p, n): a for p, n, a in areas}
            conflictos += [f"{n} p{p} {ahora[(p, n)]:.1f} m2 < {a:.1f} del min" for p, n, a in semilla.areas
                           if (p, n) in ahora and ahora[(p, n)] < a - 0.05]
        medido["mutacion"] = {"semilla": semilla.variante, "tipologia": semilla.tipologia,
                              "conflictos": conflictos}
    nombre_t = f"{nombre}-{'der' if espejar else 'izq'}-{ancho * g:.1f}m" + ("-sobre_garaje" if sobre_garaje else "")
    return Esquema(ctx.id, nombre_t, ejes_m, bloques, exteriores, envolvente, conex_m(conex, ox, oy, g), anclas,
                   medido, motivos, reglas.puntaje(partes, ce), semilla=propia)


def _ranura_en_muro(escalera, celdas_r, muros1, fondo, hx):
    """A4 (usuario, 2026-12-24): el borde interior de la ranura arranca en la punta de un muro del piso 1. Se agranda
    la ranura (hasta 3 celdas) hasta la primera línea con un muro que llega a su frente; ese borde va sobre una viga
    entre la punta del muro y el muro del fondo (sin muro nuevo que corte lo social). Devuelve celdas_r."""
    ancho, hall = celdas_r[0], celdas_r[1]
    ex0, ey0, ex1, ey1 = escalera
    if not ancho or ey1 - ey0 < ex1 - ex0:
        return celdas_r
    y0 = ey1 + hall
    for w in range(ancho, ancho + 4):
        x = ex0 + w if ex0 == hx else ex1 - w   # la ranura va del lado de adentro de la escalera
        if any(c < y0 <= d for c, d in muros1.get(("x", x), [])) and y0 < fondo:
            return (w,) + tuple(celdas_r[1:])
    return celdas_r


def _columnas(ejes: dict, piso1: dict, ce, ox, oy) -> list:
    """A5 (usuario, 2026-12-24): los ejes de luz (viguetas de más de `luz_max_m` entre apoyos) que no caen sobre muro
    llevan columnas a no más de `columnas_sep_max_m`, solo en lo social; fuera de lo social quedan sin columnas."""
    import math
    g = ce.grilla_m
    sep = int(ce.columnas_sep_max_m / g + 1e-9)
    salida = []
    for (dir_, pos), e in ejes.items():
        if e["origen"] != "luz":
            continue
        for a, b in e["sin_muro"]:
            n = max(0, math.ceil((b - a) / sep) - 1)
            puntos = [a + round(k * (b - a) / (n + 1)) for k in range(1, n + 1)]
            base_o = oy if dir_ == "x" else ox
            from programa_34.m5_distribucion.esquema.ejes import sobre_rects
            salida.append({"dir": dir_, "pos_m": round((ox if dir_ == "x" else oy) + pos * g, 3),
                           "desde_m": round(base_o + a * g, 3), "hasta_m": round(base_o + b * g, 3),
                           "columnas_m": [round(base_o + t * g, 3) for t in puntos],
                           "en_social": sobre_rects(dir_, pos, a, b, piso1.get("social", []))})
    return salida


def _escalera_justa(piso1: dict, corto: int, largo: int, lado_entrada: int) -> None:
    """Usuario (2026-12-23, noche): la escalera es la U, de su medida. Si la columna de la tipología le dio más largo
    (la entrada de al lado pedía más fondo), se recorta por el lado del fondo y lo que sobra es el pie de la escalera:
    pasa a la entrada si la toca y tiene su lado mínimo (vestíbulo en L); si no, a lo social (el lado de la cocina)."""
    x0, y0, x1, y1 = piso1["escalera"][0]
    if x1 - x0 != corto or y1 - y0 <= largo:
        return
    piso1["escalera"] = [(x0, y0, x1, y0 + largo)]
    pie = (x0, y0 + largo, x1, y1)
    orden = ("entrada", "social") if y1 - y0 - largo >= lado_entrada else ("social", "entrada")
    for nombre in orden:
        if nombre in piso1 and reglas.compartido(piso1[nombre], [pie])[0] > 0:
            piso1[nombre].append(pie)
            return
    piso1.setdefault("entrada", []).append(pie)


def _pie_escalera(piso1: dict, fondo: int):
    """Etapa 1 (usuario, 2026-12-23, noche): la U se sube desde la entrada. Si la escalera y la entrada van lado a
    lado con el mismo borde del fondo y detrás de las dos hay una pieza de lo social de su mismo ancho (la cocina),
    el vestíbulo gira detrás de la escalera: esa franja de `fondo` celdas pasa de lo social a la entrada (L). Abierta
    a la cocina (sin muro). Devuelve el rect de la franja o None si la tipología no lo permite."""
    if "entrada" not in piso1 or "social" not in piso1:
        return None
    ex0, ey0, ex1, ey1 = piso1["escalera"][0]
    ent = [r for r in piso1["entrada"] if r[3] == ey1 and r[1] < ey1 and (r[0] == ex1 or r[2] == ex0)]
    if not ent:
        return None
    a = min(ex0, ent[0][0])
    b = max(ex1, ent[0][2])
    for i, r in enumerate(piso1["social"]):
        if r[1] == ey1 and r[0] == a and r[2] == b and r[3] - r[1] >= fondo:
            if r[3] - r[1] == fondo and len(piso1["social"]) == 1:
                return None
            franja = (a, ey1, b, ey1 + fondo)
            if r[3] - r[1] == fondo:
                piso1["social"].pop(i)
            else:
                piso1["social"][i] = (a, ey1 + fondo, b, r[3])
            piso1["entrada"].append(franja)
            return franja
    return None


def _servicio_justo(piso1: dict, ctx, dem: dict, ce: ConfigEsquema, hx: int, hx1: int):
    """Usuario (2026-12-24, S5 y M4-a de las referencias): la franja detrás del garaje no es toda servicio. Se corta al
    largo de mudroom + lavandería, del lado exterior (la lavandería ventilada en la punta); lo que sobra del lado de
    la casa pasa a lo social (la cocina avanza sobre la franja). Solo con el garaje al frente, el servicio detrás con
    su mismo ancho y lo social tocando todo su borde del fondo. Devuelve el rect del sobrante (celdas) o None."""
    from programa_34.m5_distribucion.esquema.zona_baja import largo_servicio
    if len(piso1["servicio"]) != 1 or "social" not in piso1 or "garaje" not in piso1:
        return None
    x0, y0, x1, y1 = piso1["servicio"][0]
    gx0, _, gx1, gy1 = piso1["garaje"][0]
    if (gx0, gx1, gy1) != (x0, x1, y0) or not any(r[1] == y1 and r[0] <= x0 and r[2] >= x1 for r in piso1["social"]):
        return None
    if (x1 - x0) < 2 * (y1 - y0):   # solo la franja (S5): un servicio en columna honda no se corta
        return None
    g = ce.grilla_m
    largo = largo_servicio(ctx, dem[(1, "servicio")].espacios, (y1 - y0) * g, ce.servicio, ce.sin_mudroom)
    tol = float(ce.servicio.get("tolerancia_m", 0.1))   # a la grilla: si falta poco, el mudroom cede esa punta
    n = int((largo - tol) / g - 1e-9) + 1
    if n >= x1 - x0 or n <= 0:
        return None
    if x1 == hx1:
        piso1["servicio"], resto = [(x1 - n, y0, x1, y1)], (x0, y0, x1 - n, y1)
    elif x0 == hx:
        piso1["servicio"], resto = [(x0, y0, x0 + n, y1)], (x0 + n, y0, x1, y1)
    else:
        return None
    piso1["social"].append(resto)
    return resto


def _nivel(variante: str) -> str | None:
    """min, opt o max del id de la variante (`<brief>-p<n>-<nivel>-v<k>` del 03 y el 04), o None."""
    m = re.search(r"-(min|opt|max)(?:-|$)", variante)
    return m.group(1) if m else None


def conex_m(conex: list, ox: float, oy: float, g: float) -> list:
    for c in conex:
        if c.borde is not None:
            c.borde = tuple((round(ox + p[0] * g, 3), round(oy + p[1] * g, 3)) for p in c.borde)
    return conex


def esquemas(ctx, poligonos: dict, frente: dict | None, config: ConfigEsquema, lote: tuple | None = None,
             huella_max_m2: float | None = None, accesos_datos: dict | None = None,
             semilla: Semilla | None = None) -> list[Esquema]:
    """Los `max_candidatos` mejores esquemas de la variante `ctx` (Contexto del m5), válidos primero.

    `poligonos`: {piso: [[x, y], ...]} del 02 (rectangulares); `frente`: el del 02 (el m5 supone la vía en y mínima);
    `lote`: (x0, y0, x1, y1) del 01, para el antejardín, el patio y la circulación exterior (opcional);
    `accesos_datos`: `accesos.datos_accesos(aberturas, distribucion["esquema"])`; si se da, cada esquema lleva sus
    accesos (Z2).
    `semilla` (mutación, E2-D8): la del esquema del min de la misma casa. El opt y el max usan su tipología y su
    espejo, un ancho igual o mayor y un alto que contiene el del min; si así no sale ninguno, se resuelve como siempre
    y `medido.mutacion.conflictos` lo dice."""
    ce = config
    g = ce.grilla_m
    pu = bloques_piso_1(ctx, ce)
    dem, escalera, mins = pu.dem, pu.escalera, pu.mins
    x0, y0, x1, y1 = _caja(poligonos[1])
    if accesos_datos is not None:   # los porches se miden contra el polígono edificable (retiros del 02)
        accesos_datos = {**accesos_datos, "edificable": (x0, y0, x1, y1)}
    ancho, fondo_max = int((x1 - x0) / g + 1e-9), int((y1 - y0) / g + 1e-9)
    lista = [(n, a, e) for n, a in pu.arboles for e in (False, True)][:ce.max_tipologias]
    anchos_mutados, pedida = None, semilla
    if semilla is not None:
        mutada = [t for t in lista if t[0] == semilla.tipologia and t[2] == semilla.espejar]
        if mutada and ce.max_crece_en_ancho and _nivel(ctx.id) == "max":   # 1c: del ancho útil hacia el del min
            lista, anchos_mutados = mutada, list(range(ancho, semilla.ancho - 1, -1))
        elif mutada:   # el ancho del min primero (crecer en fondo, como las referencias); si no, más ancho
            lista, anchos_mutados = mutada, [semilla.ancho] + list(range(ancho, semilla.ancho, -1))
        else:
            semilla = None   # la tipología del min no existe en este nivel: conflicto (abajo)
    def corto(s):   # al privado de arriba le falta más de lo admitido aun envolviendo el garaje
        return s.medido["privado_alto_faltante_pct"] > ce.faltante_alto_max_pct

    zona = bool(accesos_datos and accesos_datos.get("zona_privada"))
    ancho_primero = semilla is not None and ce.max_crece_en_ancho and _nivel(ctx.id) == "max"

    def orden(s):
        mut = len(s.medido.get("mutacion", {}).get("conflictos", ()))   # E2-D8: la que respeta el min, primero
        ancho_s = -s.semilla.ancho if (ancho_primero and s.semilla) else 0   # 1c: el max, el más ancho válido
        return (not s.valido, corto(s), zona and _zona_falla(s), mut, ancho_s, -s.puntaje, s.tipologia)

    salida = []
    for permitir in (True,):   # E2-D1 (referencias): sobre el garaje en la misma pasada (era E4: última opción)
        for nombre, arbol, espejar in lista:
            # el ancho de la huella se dimensiona con las áreas: del ancho edificable hacia abajo, el mejor
            hechos = [_un_esquema(ctx, dem, ce, nombre, arbol, espejar, w, ancho, fondo_max, mins, escalera, permitir,
                                  (x0, y0), huella_max_m2, lote, k, semilla)
                      for w in (anchos_mutados or range(ancho, _minimo(arbol, "x", mins) - 1, -1))
                      for k in (range(ce.filas_privado_extra + 1) if zona else (0,))]
            hechos = sorted((s for s in hechos if s is not None), key=orden)
            if hechos and zona:   # Z3 en el bucle: de los mejores anchos, los que llenan su zona privada; gana la
                #                    mejor suma de puntajes del esquema y de la zona (usuario, 2026-12-23, noche:
                #                    sin bolsillos ni área de más arriba), sin pasar sobre la mutación ni la validez
                for s in hechos[:ce.anchos_zona]:
                    _detallar(s, ctx, accesos_datos)
                llenos = [s for s in hechos[:ce.anchos_zona] if not _zona_falla(s)]
                if llenos:
                    s = min(llenos, key=lambda s: orden(s)[:5] + (-(s.puntaje + _puntaje_zonas(s)), s.tipologia))
                    hechos.insert(0, hechos.pop(hechos.index(s)))
            if hechos:
                salida.append(hechos[0])
    salida.sort(key=orden)
    distintos, vistos = [], set()   # un esquema por tipología (su espejo con el mismo puntaje no suma variedad)
    for s in salida:
        base = s.tipologia.split("-")[0]
        if base not in vistos:
            vistos.add(base)
            distintos.append(s)
    distintos = distintos[:ce.max_candidatos]
    if pedida is not None and (semilla is None or not any(s.valido for s in distintos)):
        # E2-D8: la mutación no sale; se resuelve desde cero y queda como conflicto a revisar
        distintos = esquemas(ctx, poligonos, frente, config, lote, huella_max_m2, accesos_datos)
        for s in distintos:
            s.medido["mutacion"] = {"semilla": pedida.variante, "tipologia": pedida.tipologia, "conflictos": [
                f"la tipología del min ({pedida.tipologia}) no da un esquema válido en este nivel: se resolvió desde cero"]}
        return distintos
    if accesos_datos is not None:
        for s in distintos:
            _detallar(s, ctx, accesos_datos)
    return distintos


def _detallar(s: Esquema, ctx, accesos_datos: dict) -> None:
    """Z2: accesos concretos y el tipo de paso cocina–social en el ancla de la cocina; Z3: la zona privada de cada
    piso (si los datos la traen). Una sola vez por esquema."""
    if s.medido.get("accesos") is not None:
        return
    s.accesos = calcular_accesos(s, ctx, accesos_datos)
    paso = ancla_cocina(s, ctx, accesos_datos.get("cocina_abierta", True))
    for a in s.anclas:
        if a["bloque"] == "social":
            a["cocina_social"] = paso
    # usuario (2026-12-24, reemplaza E1): el retiro lateral es circulación exterior solo si hay una salida lateral
    s.medido["circulacion_exterior"] = any(a.entre[1] == "lateral" and a.tramo for a in s.accesos)
    fallan = [a.id for a in s.accesos if a.obligatoria and not a.cabe]
    s.medido["accesos"] = {"n": len(s.accesos), "fallan": fallan,
                           "avisos": [a.id for a in s.accesos if not a.obligatoria and not a.cabe]}
    # etapa 1 (usuario, 2026-12-23, noche): servicio partido por la cortafuego y medio baño bajo la U
    from programa_34.m5_distribucion.esquema.zona_baja import llenar_bajo_escalera, llenar_servicio, nicho_despensa
    from programa_34.m5_distribucion.esquema.zona_baja import llenar_garaje, llenar_social, closet_abrigos
    serv_cfg = accesos_datos.get("servicio_cfg", {})
    social = llenar_social(s, ctx, accesos_datos.get("puertas_tipo", {}),
                           {**accesos_datos.get("social_cfg", {}),
                            "lavanderia_lado_min_m": serv_cfg.get("lavanderia_lado_min_m", 1.6)}) \
        if accesos_datos.get("social_cfg", {}).get("activo") else None
    if social is not None and social.medido.get("mudroom_hasta_m") is not None:
        serv_cfg = {**serv_cfg, "mudroom_hasta_m": social.medido["mudroom_hasta_m"]}
    for clave, z in (((1, "servicio"), llenar_servicio(s, ctx, accesos_datos.get("puertas_tipo", {}), serv_cfg)),
                     ((1, "garaje"), llenar_garaje(s, ctx, accesos_datos.get("en_garaje_cfg", {}))),
                     ((1, "social"), social or nicho_despensa(s, ctx)),
                     ((1, "entrada"), closet_abrigos(s, ctx, accesos_datos.get("puertas_tipo", {}),
                                                     accesos_datos.get("social_cfg", {})) if social else None),
                     ((1, "escalera"), llenar_bajo_escalera(s, ctx, accesos_datos.get("puertas_tipo", {}),
                                                            accesos_datos.get("bajo_escalera_cfg", {})))):
        if z is not None:
            s.zonas[clave] = z
    if accesos_datos.get("zona_privada"):
        from programa_34.m5_distribucion.esquema.zona_privada import llenar_privado
        for p in sorted(s.bloques):
            z = llenar_privado(s, p, ctx, accesos_datos["zona_privada"])
            if z is not None:
                s.zonas[(p, "privado")] = z
        if accesos_datos.get("unir_ejes_m"):   # usuario (2026-12-25): ejes a ≤ 0,30 m se vuelven uno
            from programa_34.m5_distribucion.esquema.unir_ejes import unir_ejes
            unir_ejes(s, ctx, accesos_datos["zona_privada"].get("minimos", {}), accesos_datos["unir_ejes_m"])
        if accesos_datos.get("closets_dormitorios"):   # usuario (2026-12-25): closets como en el vestier
            from programa_34.m5_distribucion.esquema.closets import closets_dormitorios
            closets_dormitorios(s, ctx)
    if accesos_datos.get("porches_cfg"):   # usuario (2026-12-25): porche delantero y trasero (referencias)
        from programa_34.m5_distribucion.esquema.porches import porches
        porches(s, ctx, accesos_datos["porches_cfg"], _nivel(ctx.id), accesos_datos.get("edificable"))


def _puntaje_zonas(s: Esquema) -> float:
    return sum(z.puntaje for z in s.zonas.values())


def _zona_falla(s: Esquema) -> bool:
    acc = s.medido.get("accesos")
    return acc is None or bool(acc["fallan"]) or any(z.fallas for z in s.zonas.values())
