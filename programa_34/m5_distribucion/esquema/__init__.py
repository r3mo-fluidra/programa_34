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

from programa_34.m5_distribucion.esquema import reglas
from programa_34.m5_distribucion.esquema.accesos import Acceso, ancla_cocina, datos_accesos
from programa_34.m5_distribucion.esquema.accesos import accesos as calcular_accesos
from programa_34.m5_distribucion.esquema.dimensionar import demandas, forma_escalera, pasillo_m2
from programa_34.m5_distribucion.esquema.ejes import contornos, trazar
from programa_34.m5_distribucion.esquema.modelos import (Bloque, Conexion, ConfigEsquema, Eje, Esquema, Semilla,
                                                         config_esquema)
from programa_34.m5_distribucion.esquema.tipologias import (CON_PRIVADO, SIN_PRIVADO, VACIOS, NoCabe, _minimo, celdas,
                                                            espejo, expandir, hojas, huella_alta, piso_1)

__all__ = ["Acceso", "ConfigEsquema", "Esquema", "Semilla", "config_esquema", "datos_accesos", "esquemas"]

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


def _un_esquema(ctx, dem, ce, nombre, arbol, espejar, ancho, ancho_lote, fondo_max, mins, escalera, permitir_garaje,
                origen, huella_max, lote, extra_privado: int = 0, semilla: Semilla | None = None) -> Esquema | None:
    """Un esquema de la tipología `arbol` con la huella de `ancho` celdas, pegada al lateral del garaje (el otro
    retiro queda para la circulación exterior, E1). None si la tipología no cabe."""
    g = ce.grilla_m
    c2 = g * g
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
    piso1: dict = {}
    entrantes = [_xyxy(hs.pop(v)) for v in VACIOS if v in hs]   # escalón: antejardín que entra en la huella
    for h, r in hs.items():
        piso1.setdefault(h.rstrip("*^!"), []).append(_xyxy(r))
    huella1 = (hx, 0, hx + ancho, fondo)
    pisos = {1: piso1}
    sobre_garaje = False
    pas_alto = {}
    if len(ctx.pisos) > 1:
        humedos = [r for n, rs in piso1.items() for r in rs
                   if any(t in ce.apilar_sobre for e in dem[(1, n)].espacios for t in ctx.espacios[e].tipos)]
        muros1 = contornos(piso1)
        alto = None
        for _ in range(2):
            objetivo = sum(d.objetivo(ce, pas_alto.get(n, 0.0)) for (p, n), d in dem.items() if p == 2) / c2
            objetivo += extra_privado * ancho   # Z3 en el bucle: filas de más para el privado alto
            alto = huella_alta(piso1, piso1["escalera"][0], objetivo, muros1, permitir_garaje, humedos, ce.puntaje, g,
                               celdas(ce.brazo_min_m, g), int(ce.brazo_tolerancia_m2 / c2 + 1e-9),
                               semilla.alto if semilla else ())
            if alto is None:
                return None
            privado = alto[1]
            pas_alto["privado"] = pasillo_m2(ce, "privado", (privado[0][2] - privado[0][0]) * g,
                                             (privado[0][3] - privado[0][1]) * g)
        forma_alta, privado, _ = alto
        pisos[2] = {"escalera": list(piso1["escalera"]), "privado": privado}
        sobre_garaje = reglas.sobre(forma_alta, piso1.get("garaje", []))
    ejes, medidas = trazar(piso1, pisos.get(2, {}), int(ce.luz_max_m / g + 1e-9), int(ce.luz_garaje_m / g + 1e-9),
                           int(ce.arriostramiento_max_m / g + 1e-9), huella1)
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
            avisos = reglas.forma(rs, d.lado_min_m if n != "escalera" else min(escalera), ce, n)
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
        eles = [b.nombre for b in lista if len(b.rects) >= 2]
        formas += max(0, len(eles) - 1)   # S3: a lo más una L por piso
        formas_det += [(p, n, f"otra L en el piso ({', '.join(eles)})") for n in eles[1:]]
        tres = [b.nombre for b in lista if len(b.rects) >= 3]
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
    vigas, sin_apoyo = [], []
    for (dir_, pos), (a, b) in medidas["tramos_altos_sin_muro"]:
        tramo = {"dir": dir_, "pos_m": round((ox if dir_ == "x" else oy) + pos * g, 3),
                 "desde_m": round((oy if dir_ == "x" else ox) + a * g, 3),
                 "hasta_m": round((oy if dir_ == "x" else ox) + b * g, 3), "largo_m": round((b - a) * g, 3)}
        (vigas if (b - a) * g <= ce.viga_max_m + 1e-6 else sin_apoyo).append(tramo)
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
        "circulacion": {**{k: round(v, 2) for k, v in circ.items()}, "pct": circ_pct, "meta_pct": [lo, hi],
                        "holgura_pct": round(100 * circ["holgura_m2"] / real_tot, 1) if real_tot else 0.0},
        "crujia_max_con_piso_m": round(max((c for c, _ in crujias), default=0.0), 2),
        "ejes_sin_muro": sum(1 for e in ejes_m if e.sin_muro),
        "ejes_sin_muro_m": round(sum(b - a for e in ejes_m for a, b in e.sin_muro), 2),
        "vigas_declaradas": vigas, "muro_alto_sin_apoyo": sin_apoyo,
        "patio_lado_m": round(patio_lado, 2), "social_toca": [k for k, v in toca.items() if v],
        "s12": "sin dato de movilidad reducida en el 04: no aplica",
        "descartes": list(motivos), "penalizaciones": partes,
        "formas_detalle": [{"piso": p, "bloque": n, "motivo": a} for p, n, a in formas_det],
    }
    fijos = tuple((n, piso1[n][0]) for n in ("garaje", "escalera") if n in piso1)
    propia = Semilla(ctx.id, nombre, espejar, ancho, fijos, tuple(forma_alta) if 2 in pisos else ())
    if semilla is not None:   # E2-D8: lo que se movió respecto del min es conflicto de la mutación (se reporta)
        antes = dict(semilla.fijos)
        conflictos = [f"{n} se movió o cambió de medida respecto del min" for n, r in fijos
                      if n in antes and tuple(antes[n]) != tuple(r)]
        medido["mutacion"] = {"semilla": semilla.variante, "tipologia": semilla.tipologia,
                              "conflictos": conflictos}
    nombre_t = f"{nombre}-{'der' if espejar else 'izq'}-{ancho * g:.1f}m" + ("-sobre_garaje" if sobre_garaje else "")
    return Esquema(ctx.id, nombre_t, ejes_m, bloques, exteriores, envolvente, conex_m(conex, ox, oy, g), anclas,
                   medido, motivos, reglas.puntaje(partes, ce), semilla=propia)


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
    dem = demandas(ctx, ce)
    escalera = forma_escalera(ctx)
    x0, y0, x1, y1 = _caja(poligonos[1])
    ancho, fondo_max = int((x1 - x0) / g + 1e-9), int((y1 - y0) / g + 1e-9)
    bloques1 = {n for (p, n) in dem if p == 1}
    grupo = ["entrada"] + (["flex"] if "flex" in bloques1 else []) + (["escalera"] if "escalera" in bloques1 else [])
    # en 2 pisos la escalera va en el grupo de la entrada salvo que la tipología la ponga en otro lado
    arboles = CON_PRIVADO if "privado" in bloques1 else SIN_PRIVADO
    mins = _mins(dem, ce, escalera)
    lista = [(n, expandir(a, grupo), e) for n, a in arboles.items() for e in (False, True)
             if "escalera" in bloques1 or "escalera" not in hojas(a)][:ce.max_tipologias]
    anchos_mutados, pedida = None, semilla
    if semilla is not None:
        mutada = [t for t in lista if t[0] == semilla.tipologia and t[2] == semilla.espejar]
        if mutada:   # el ancho del min primero (crecer en fondo, como las referencias); si no, más ancho
            lista, anchos_mutados = mutada, [semilla.ancho] + list(range(ancho, semilla.ancho, -1))
        else:
            semilla = None   # la tipología del min no existe en este nivel: conflicto (abajo)
    def corto(s):   # al privado de arriba le falta más de lo admitido aun envolviendo el garaje
        return s.medido["privado_alto_faltante_pct"] > ce.faltante_alto_max_pct

    zona = bool(accesos_datos and accesos_datos.get("zona_privada"))

    def orden(s):
        mut = len(s.medido.get("mutacion", {}).get("conflictos", ()))   # E2-D8: la que respeta el min, primero
        return (not s.valido, corto(s), zona and _zona_falla(s), mut, -s.puntaje, s.tipologia)

    salida = []
    for permitir in (True,):   # E2-D1 (referencias): sobre el garaje en la misma pasada (era E4: última opción)
        for nombre, arbol, espejar in lista:
            # el ancho de la huella se dimensiona con las áreas: del ancho edificable hacia abajo, el mejor
            hechos = [_un_esquema(ctx, dem, ce, nombre, arbol, espejar, w, ancho, fondo_max, mins, escalera, permitir,
                                  (x0, y0), huella_max_m2, lote, k, semilla)
                      for w in (anchos_mutados or range(ancho, _minimo(arbol, "x", mins) - 1, -1))
                      for k in (range(ce.filas_privado_extra + 1) if zona else (0,))]
            hechos = sorted((s for s in hechos if s is not None), key=orden)
            if hechos and zona:   # Z3 en el bucle: de los mejores anchos, el primero cuya zona privada se llena
                for s in hechos[:ce.anchos_zona]:
                    _detallar(s, ctx, accesos_datos)
                    if not _zona_falla(s):
                        hechos.insert(0, hechos.pop(hechos.index(s)))
                        break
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
    fallan = [a.id for a in s.accesos if a.obligatoria and not a.cabe]
    s.medido["accesos"] = {"n": len(s.accesos), "fallan": fallan,
                           "avisos": [a.id for a in s.accesos if not a.obligatoria and not a.cabe]}
    if accesos_datos.get("zona_privada"):
        from programa_34.m5_distribucion.esquema.zona_privada import llenar_privado
        for p in sorted(s.bloques):
            z = llenar_privado(s, p, ctx, accesos_datos["zona_privada"])
            if z is not None:
                s.zonas[(p, "privado")] = z


def _zona_falla(s: Esquema) -> bool:
    acc = s.medido.get("accesos")
    return acc is None or bool(acc["fallan"]) or any(z.fallas for z in s.zonas.values())
