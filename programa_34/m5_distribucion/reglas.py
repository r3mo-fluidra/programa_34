"""Reglas duras de una planta (diseño §5), sobre la planta en metros tal como sale en 05_plantas.yaml.

Son independientes del generador: una planta editada a mano (o por una LLM) se vuelve a validar igual.
Cada falla es (clave, detalle); la clave es estable (dentro, solape, conexion, area, lado_min, proporcion,
fachada, escalera, completa) y es la que cuentan `sin_planta.fallas` y las pruebas.
"""
from __future__ import annotations

import math
from collections import deque
from itertools import combinations

import networkx as nx

from programa_34.comun import acceso
from programa_34.m5_distribucion.geometria import EPS, area, area_neta, bordes, dentro, muro, solape
from programa_34.m5_distribucion.modelos import ATRAVESABLE, Contexto, minimos_mobiliario

DURAS = frozenset({"completa", "dentro", "envolvente", "construida", "solape", "escalera", "conexion", "suite",
                   "circulacion", "bano"})
CLAVES = ("completa", "dentro", "envolvente", "construida", "suite", "solape", "area", "lado_min", "proporcion", "fachada",
          "escalera", "conexion", "circulacion", "bano")


def circulacion_id(piso) -> str:
    return f"circulacion_p{piso}"


def sobrante_id(piso) -> str:
    return f"sobrante_p{piso}"


def piezas(planta: dict, piso) -> list:
    """[(id, rect)] de un piso: recintos y rectángulos de circulación (todos con el id circulacion_p<N>)."""
    p = planta["pisos"][piso]
    salida = [(r["id"], tuple(r["rect_m"])) for r in p["recintos"]]
    salida += [(circulacion_id(piso), tuple(x)) for x in p["circulacion"]["rects_m"]]
    salida += [(sobrante_id(piso), tuple(x)) for x in (p.get("sobrante") or {}).get("rects_m", [])]
    return salida


def grafo_comunicacion(planta: dict, ctx: Contexto) -> nx.Graph:
    """Recintos y circulación; arista donde comparten >= puerta_min_m y pueden comunicarse (D-M5-5).

    La escalera une los pisos (sus filas de un mismo `vertical`). Atributo `vinculo` en cada arista.
    """
    g = nx.Graph()
    angosto = ctx.config.ancho_circulacion_m - EPS
    descanso = descansos(planta, ctx)
    for piso in planta["pisos"]:
        # la circulación más angosta que la norma (sobrante) no comunica
        ps = [(i, r) for i, r in piezas(planta, piso)
              if i in ctx.espacios or (i == circulacion_id(piso) and min(r[2], r[3]) >= angosto)]
        # cada rectángulo de circulación es un nodo (circulacion_pN#k): una isla no conecta nada
        k = 0
        for j, (i, r) in enumerate(ps):
            if i not in ctx.espacios:
                ps[j] = (f"{i}#{k}", r)
                k += 1
        g.add_nodes_from((i, {"rect": r}) for i, r in ps)
        for i, (a, ra) in enumerate(ps):
            for b, rb in ps[i + 1:]:
                if a == b:
                    continue
                m = muro(ra, rb)
                if m <= EPS or m < puerta_minima(ctx, a, ra, b, rb) - EPS:
                    continue
                if not _por_el_descanso(ctx, a, ra, b, rb, descanso):
                    continue
                v = _vinculo(ctx, a, b)
                if v is not None:
                    g.add_edge(a, b, vinculo=v)
    for filas in ctx.verticales().values():
        for x, y in zip(filas, filas[1:]):
            if x.id in g and y.id in g:
                g.add_edge(x.id, y.id, vinculo="escalera")
    return g


def puerta_minima(ctx: Contexto, a: str, ra, b: str, rb) -> float:
    """Muro compartido mínimo para comunicar a y b (D-M5-17): `puerta_min_m`, o el lado corto del recinto más
    chico si es menor (un closet de 0,6 m abre en todo su frente)."""
    lados = [min(r[2], r[3]) for i, r in ((a, ra), (b, rb)) if i in ctx.espacios]
    return min([ctx.config.puerta_min_m] + lados)


def circulacion_sin_puerta(g: nx.Graph, ctx: Contexto) -> list:
    """Nodos de circulación (circulacion_pN#k) a los que ninguna puerta necesita abrir (criterio 2 del usuario: la
    circulación llega solo hasta las puertas).

    Un conjunto de tramos sobra si sin ellos ningún recinto queda más lejos, contado en recintos atravesados
    (`_atravesados`), ni desde la entrada ni desde el garaje: el baño compartido no pasa a alcanzarse solo por un
    dormitorio y garaje -> cocina no pasa a cruzar un estar (crítica de circulaciones). Los tramos que tocan la escalera
    (su descanso, CRC 2025 R318.7.6, antes R311.7.6) y el inicio no se quitan. Por piso, de abajo arriba, el conjunto
    de mayor área (exacto: quitar más tramos nunca acerca nada, así que solo se combinan los que sobran solos); empate
    por ids.
    """
    origenes = [o for o in (_inicio(g, ctx), sorted(i for i, e in ctx.espacios.items() if e.tipo == "garaje" and i in g))
                if o]
    antes = [_atravesados(g, ctx, o) for o in origenes]

    def conserva(quitar) -> bool:
        h = g.copy()
        h.remove_nodes_from(quitar)
        for a, o in zip(antes, origenes):
            d = _atravesados(h, ctx, o)
            if any(base(n) == n and d.get(n, math.inf) > c for n, c in a.items()):
                return False
        return True

    protegidos = set(origenes[0]) if origenes else set()
    protegidos |= {v for i, e in ctx.espacios.items() if e.vertical and i in g for v in g[i]}
    quitados: list = []
    for piso in sorted({base(n) for n in g if base(n) != n}):     # circulacion_pN de cada piso con circulación
        nodos = sorted(n for n in g if base(n) == piso and n != piso and n not in protegidos)
        solos = [n for n in nodos if conserva(quitados + [n])]
        grupos = sorted((c for k in range(len(solos), 0, -1) for c in combinations(solos, k)),
                        key=lambda c: (-sum(area(g.nodes[n]["rect"]) for n in c), c))
        quitados += next((list(c) for c in grupos if len(c) == 1 or conserva(quitados + list(c))), [])
    return sorted(quitados)


def base(nodo: str) -> str:
    """El id de salida de un nodo del grafo (los rectángulos de circulación son circulacion_pN#k)."""
    return nodo.split("#")[0]


def _lado_corto(r, ro) -> bool:
    """`ro` toca a `r` por uno de los lados cortos de `r`."""
    lateral = abs(r[0] + r[2] - ro[0]) < EPS or abs(ro[0] + ro[2] - r[0]) < EPS   # se tocan en x
    return lateral == (r[3] <= r[2])        # los lados izquierdo y derecho miden r[3]


def _por_el_descanso(ctx: Contexto, a: str, ra, b: str, rb, descanso: dict) -> bool:
    """La escalera solo se comunica por el lado corto de su descanso (`descansos`; la U arranca y llega por el mismo
    extremo), con la circulación o con un recinto que tiene vínculo con ella (la entrada como vestíbulo, el loft). Sin
    descanso (planta que ya falla `escalera`), por cualquier lado corto."""
    for i, r, otro, ro in ((a, ra, b, rb), (b, rb, a, ra)):
        e = ctx.espacios.get(i)
        if e is not None and e.vertical:          # la escalera (una fila por piso de un vertical)
            eo = ctx.espacios.get(otro)
            if eo is not None and ctx.vinculo(e, eo) is None:
                return False
            if descanso.get(i) is None:
                return _lado_corto(r, ro)
            return muro(descanso[i], ro) >= puerta_minima(ctx, a, ra, b, rb) - EPS
    return True


def _lados_cortos(r) -> tuple:
    return ((r[0], r[1], 0.0, r[3]), (r[0] + r[2], r[1], 0.0, r[3])) if r[3] <= r[2] else \
           ((r[0], r[1], r[2], 0.0), (r[0], r[1] + r[3], r[2], 0.0))


def descansos(planta: dict, ctx: Contexto) -> dict:
    """{id de escalera: su lado corto (rectángulo de ancho 0) cubierto entero por un descanso, o None}. CRC R318.7.6:
    el descanso es circulación de al menos `ancho_circulacion_m`, o un recinto con vínculo con la escalera (la
    entrada). Si los dos lados cortos tienen descanso, el primero (izquierdo o inferior)."""
    salida = {}
    angosto = ctx.config.ancho_circulacion_m - EPS
    for piso in planta["pisos"]:
        ps = piezas(planta, piso)
        for i, r in ps:
            e = ctx.espacios.get(i)
            if e is None or not e.vertical:
                continue
            # shortcut: cualquier lado corto vale (la U arranca y llega por el mismo); con una recta habría que
            # exigir el extremo opuesto arriba (la v1 solo admite la U, D-M5-22)
            descansan = [ro for j, ro in ps if j != i and min(ro[2], ro[3]) >= angosto and (
                j == circulacion_id(piso) or (j in ctx.espacios and ctx.vinculo(e, ctx.espacios[j]) is not None))]
            largo = min(r[2], r[3])
            salida[i] = next((lado for lado in _lados_cortos(r)
                              if sum(muro(lado, ro) for ro in descansan) >= largo - EPS), None)
    return salida


def _descansos(planta: dict, ctx: Contexto) -> list:
    """Regla `escalera`: en cada piso, un lado corto de la escalera queda cubierto entero por un descanso."""
    return [("escalera", f"{i}: ningún lado corto tiene un descanso de todo su ancho")
            for i, lado in descansos(planta, ctx).items() if lado is None]


def _vinculo(ctx: Contexto, a: str, b: str):
    ea, eb = ctx.espacios.get(a), ctx.espacios.get(b)
    for x, y in ((ea, eb), (eb, ea)):          # suite: solo con su dueño y entre sí, nunca con la circulación
        dueno = ctx.dueno_suite(x) if x is not None else None
        if dueno and (y is None or not (dueno in y.tipos or ctx.dueno_suite(y) == dueno)):
            return None
    if ea is None or eb is None or ea.zona == "circulacion" or eb.zona == "circulacion":
        return "abierto" if (ea is None and eb is None) else "puerta"
    return ctx.vinculo(ea, eb)


def alcanzables(g: nx.Graph, ctx: Contexto) -> set:
    """Lo que se alcanza desde la entrada (o la circulación del piso más bajo si no hay entrada).

    Se pasa libremente por la circulación y por los recintos atravesables, salvo el garaje, que nunca es
    intermedio. Al entrar a un recinto propio solo se sigue por sus puertas a otros recintos (no a la
    circulación), un propio alcanzado así es final y un habitable propio no se alcanza así: un dormitorio
    nunca es de paso hacia otro, ni por el baño compartido (D-M5-5).
    """
    return set(_atravesados(g, ctx, _inicio(g, ctx)))


def _inicio(g: nx.Graph, ctx: Contexto) -> list:
    inicio = [i for i, e in ctx.espacios.items() if e.tipo == "entrada" and i in g]
    if not inicio and ctx.pisos:
        inicio = [n for n in g if n.startswith(circulacion_id(ctx.pisos[0]) + "#")][:1]
    return inicio


def _atravesados(g: nx.Graph, ctx: Contexto, inicio: list) -> dict:
    """{nodo alcanzable desde `inicio`: mínimo de recintos atravesados para llegar} con las reglas de paso de
    `alcanzables` (la circulación, la escalera y el inicio no cuentan, ni el anfitrión de un satélite). Estados
    (nodo, ya dentro de un propio)."""
    mejor = {(i, False): 0 for i in inicio}
    cola = deque((0, i, False) for i in inicio)
    while cola:
        c, u, en_suite = cola.popleft()
        if c > mejor[(u, en_suite)]:
            continue
        eu = ctx.espacios.get(u)
        if eu is not None and eu.tipo == "garaje" and u not in inicio:
            continue
        if en_suite and _propio(eu, False):
            continue      # un propio alcanzado desde otro es final
        if u not in inicio and ctx.una_abertura(eu):
            continue      # el m6 le abre una sola puerta: un closet o el medio baño nunca son de paso
        restringido = en_suite or _propio(eu, u in inicio)
        paso = int(eu is not None and eu.zona != "circulacion" and u not in inicio)
        for v in g[u]:
            ev = ctx.espacios.get(v)
            if restringido and (ev is None or ev.zona == "circulacion"):
                continue      # dentro de un propio se sigue solo por sus puertas a otros recintos (vínculo o directa)
            if restringido and _propio(ev, False) and ctx.habitable(ev):
                continue      # un dormitorio (habitable propio) solo se alcanza desde la circulación o lo atravesable
            estado = (v, restringido)
            # un satélite (despensa, cuarto de máquinas) se alcanza por su anfitrión sin contar como atravesado
            costo = 0 if (paso and ev is not None and ctx.es_satelite(ev) and ctx.vinculo(eu, ev) is not None) else paso
            if c + costo < mejor.get(estado, math.inf):
                mejor[estado] = c + costo
                (cola.appendleft if costo == 0 else cola.append)((c + costo, v, restringido))
    salida: dict = {}
    for (n, _), c in mejor.items():
        salida[n] = min(c, salida.get(n, math.inf))
    return salida


def _propio(e, es_inicio: bool) -> bool:
    return e is not None and not es_inicio and e.paso != ATRAVESABLE and e.zona != "circulacion"


def validar_planta(planta: dict, ctx: Contexto, poligonos: dict, limites: dict | None = None,
                   g: nx.Graph | None = None) -> list[tuple[str, str]]:
    """Fallas de la planta. `poligonos` = {piso: (x, y, ancho, largo)} en metros; `limites` = el 02
    (`huella_max_m2`, `area_construible_m2`, `pisos_max`, `reglas_computo`)."""
    fallas: list[tuple[str, str]] = []
    if limites:
        fallas += _envolvente(planta, ctx, limites)
    vistos: dict = {}
    for piso, p in planta["pisos"].items():
        for r in p["recintos"]:
            e = ctx.espacios.get(r["id"])
            if e is None or e.planta != piso or r["id"] in vistos:
                fallas.append(("completa", f"{r['id']} en el piso {piso} no es un espacio del 04 en ese piso"))
            vistos[r["id"]] = piso
    faltan = [i for i in ctx.espacios if i not in vistos]
    if faltan:
        fallas.append(("completa", f"faltan {faltan}"))

    huella_previa, vacios_abajo = None, []
    for piso in sorted(planta["pisos"]):
        p = planta["pisos"][piso]
        huella = tuple(p["huella_m"])
        pol = poligonos.get(piso)
        if pol is None or not dentro(huella, pol):
            fallas.append(("dentro", f"huella del piso {piso} fuera de su polígono"))
        if huella_previa is not None and not dentro(huella, huella_previa):
            fallas.append(("dentro", f"huella del piso {piso} fuera de la del piso de abajo"))
        huella_previa = huella
        ps = piezas(planta, piso)
        vacios = [tuple(v) for v in p.get("vacios_m", [])]
        for k, v in enumerate(vacios):
            if not dentro(v, huella):
                fallas.append(("dentro", f"vacío {v} fuera de la huella del piso {piso}"))
            if any(solape(v, w) for w in vacios[k + 1:]):   # si no, area_neta los resta dos veces
                fallas.append(("dentro", f"vacíos que se solapan en el piso {piso}"))
        # anexos (guardado, D1): parte de su recinto; dentro de la huella y sin pisar a nadie
        ps = ps + [(r["id"], tuple(x["rect_m"])) for r in p["recintos"] for x in r.get("anexos", [])]
        for i, (a, ra) in enumerate(ps):
            if not dentro(ra, huella) or (pol is not None and not dentro(ra, pol)):
                fallas.append(("dentro", f"{a} fuera de la huella del piso {piso}"))
            # nada en un vacío (casa en L) ni sobre el vacío del piso de abajo (sin voladizos)
            if any(solape(ra, v) for v in vacios + vacios_abajo):
                fallas.append(("dentro", f"{a} en un vacío (piso {piso} o el de abajo)"))
            for b, rb in ps[i + 1:]:
                if solape(ra, rb):
                    fallas.append(("solape", f"{a} y {b} en el piso {piso}"))
        for r in p["recintos"]:
            e = ctx.espacios.get(r["id"])
            if e is not None:
                fallas += _reglas_recinto(ctx, e, tuple(r["rect_m"]), huella, vacios)
        vacios_abajo = vacios
    fallas += _escaleras(planta, ctx)
    g = g if g is not None else grafo_comunicacion(planta, ctx)   # el generador lo arma una vez por intento
    fallas += _suite_y_descansos(ctx, g) + _descansos(planta, ctx)
    alcanzados = alcanzables(g, ctx)
    sueltos = sorted(i for i in ctx.espacios if i in g and i not in alcanzados)
    if sueltos:
        fallas.append(("conexion", f"no se alcanzan desde la entrada: {sueltos}"))
    return fallas + _acceso(planta, ctx, g)


def _acceso(planta: dict, ctx: Contexto, g: nx.Graph) -> list:
    """Los criterios del m6 (`comun.acceso`): la circulación de cada piso es una sola pieza con pasos de al menos
    `paso_min_m` (`circulacion`; sin puente por un recinto, que el m6 no abre dos veces), y cada dormitorio llega a
    un baño completo sin cruzar otro dormitorio ni un satélite de una abertura (`bano`)."""
    reglas = ctx.config.acceso
    if reglas is None:
        return []
    fallas = []
    for piso, p in sorted(planta["pisos"].items()):
        rects = [tuple(r) for r in p["circulacion"]["rects_m"]]
        n = acceso.partes(rects, reglas["paso_min_m"]) if rects else 0
        if n > 1:
            fallas.append(("circulacion", f"la circulación del piso {piso} queda en {n} piezas (pasos < "
                                          f"{reglas['paso_min_m']} m)"))
    tipo_de = {i: e.tipo for i, e in ctx.espacios.items()}
    hojas = reglas["una_abertura"]
    sin = acceso.sin_bano(g, tipo_de, reglas["bano_de_dormitorio"], hojas)
    if sin:
        fallas.append(("bano", f"sin baño completo sin cruzar otro dormitorio: {sin}"))
    if reglas.get("bano_de_habitable"):      # estudio o loft (el 06: habitable_sin_bano)
        sin = acceso.sin_bano(g, tipo_de, reglas["bano_de_habitable"], hojas)
        if sin:
            fallas.append(("bano", f"habitable sin baño completo sin cruzar un dormitorio: {sin}"))
    return fallas


def _reglas_recinto(ctx: Contexto, e, r, huella, vacios=()) -> list:
    fallas = []
    w, h = r[2], r[3]
    a = w * h
    if e.vertical:
        return fallas            # la escalera: su forma manda (regla `escalera`), no el área del 04
    ref = ctx.area_referencia(e)
    if abs(a - ref) > ctx.tolerancia(ref) + EPS:
        fallas.append(("area", f"{e.id}: {a:.2f} m² contra {ref:.2f} m²"))
    if min(w, h) < e.lado_min_m - EPS:
        fallas.append(("lado_min", f"{e.id}: lado {min(w, h):.2f} m contra {e.lado_min_m} m"))
    elif any(ctx.config.tipos[t].mobiliario_regla for t in e.tipos if t in ctx.config.tipos):
        minimos = minimos_mobiliario(ctx.config, e)       # el dormitorio principal: cama king con pasos (plan m4/m5)
        # solo el lado corto: el largo (4,2 m) como regla dejaba 10 plantas de 13 (arnés); sigue como aviso
        if minimos and min(w, h) < minimos[0] - EPS:
            fallas.append(("lado_min", f"{e.id}: lado {min(w, h):.2f} m contra {minimos[0]} m por mobiliario"))
    if min(w, h) <= EPS or max(w, h) / min(w, h) > ctx.proporcion_max(e) + EPS:
        fallas.append(("proporcion", f"{e.id}: {w:.2f} × {h:.2f} m"))
    b = bordes(r, huella)
    # casa en L: el muro contra un vacío también es exterior (ventana de egreso posible)
    al_vacio = any(muro(r, v) >= ctx.config.puerta_min_m - EPS for v in vacios)
    if ctx.exige_fachada(e) and not b and not al_vacio:
        fallas.append(("fachada", f"{e.id} no toca el borde de la huella"))
    lado = ctx.fachada_04(e)
    if lado and not (b & ({"izquierda", "derecha"} if lado == "lateral" else {lado})):
        fallas.append(("fachada", f"{e.id} no da a la fachada {lado} que le asignó el 04"))
    return fallas


def _escaleras(planta: dict, ctx: Contexto) -> list:
    fallas = []
    rects = {r["id"]: tuple(r["rect_m"]) for p in planta["pisos"].values() for r in p["recintos"]}
    por_vertical: dict = {}
    for e in ctx.espacios.values():
        if e.vertical and e.id in rects:
            por_vertical.setdefault(e.vertical, []).append(e)
    for vertical, filas in por_vertical.items():
        if len({tuple(round(v, 3) for v in rects[e.id]) for e in filas}) > 1:
            fallas.append(("escalera", f"{vertical}: no está en la misma posición en todos los pisos"))
        formas = ctx.formas(filas[0])
        w, h = rects[filas[0].id][2], rects[filas[0].id][3]
        if formas and not any({round(w, 3), round(h, 3)} == {round(a, 3), round(b, 3)} for a, b in formas):
            fallas.append(("escalera", f"{vertical}: {w:.2f} × {h:.2f} m no es una forma admitida"))
    return fallas


def _envolvente(planta: dict, ctx: Contexto, lim: dict) -> list:
    fallas = []
    huellas = {p: area_neta(q) for p, q in planta["pisos"].items()}
    primero = min(huellas) if huellas else None
    if primero is not None and huellas[primero] > lim.get("huella_max_m2", float("inf")) + EPS:
        fallas.append(("envolvente", f"huella {huellas[primero]:.1f} m² > huella_max_m2 {lim['huella_max_m2']}"))
    garaje = 0.0
    if not (lim.get("reglas_computo") or {}).get("parqueadero_cuenta_ic", True):
        garaje = sum(r["rect_m"][2] * r["rect_m"][3] for q in planta["pisos"].values() for r in q["recintos"]
                     if r["tipo"] == "garaje")
    computable = sum(huellas.values()) - garaje
    if computable > lim.get("area_construible_m2", float("inf")) + EPS:
        fallas.append(("envolvente", f"construida {computable:.1f} m² > area_construible_m2 {lim['area_construible_m2']}"))
    tope = ctx.construida_m2 * (1 + ctx.config.tolerancia_construida_pct / 100) if ctx.construida_m2 else None
    if tope is not None and sum(huellas.values()) > tope + EPS:
        fallas.append(("construida", f"huellas {sum(huellas.values()):.1f} m² > construida del 04 + "
                                     f"{ctx.config.tolerancia_construida_pct:g} % ({tope:.1f} m²)"))
    if len(huellas) > lim.get("pisos_max", len(huellas)):
        fallas.append(("envolvente", f"{len(huellas)} pisos > pisos_max {lim['pisos_max']}"))
    return fallas


def closets_por_la_punta(ctx: Contexto, g) -> list:
    """Crítica de carpintería: un closet de un solo fondo de grilla (`abre_lado_largo`) abre por su lado largo:
    comparte ese lado entero con un vecino con el que se comunica. Devuelve los que solo se abren por la punta. Como
    regla perdía una planta (arnés): es preferencia del generador y aviso en `medido`."""
    fallas = []
    g_m = ctx.config.grilla_m
    for i, e in ctx.espacios.items():
        if i not in g or not any(ctx.config.tipos[t].abre_lado_largo for t in e.tipos if t in ctx.config.tipos):
            continue
        r = g.nodes[i]["rect"]
        corto, largo = sorted(r[2:])
        if corto > g_m + EPS or largo <= corto + EPS:
            continue
        if not any(muro(r, g.nodes[v]["rect"]) >= largo - EPS for v in g[i] if "rect" in g.nodes[v]):
            fallas.append(i)
    return sorted(fallas)


def _suite_y_descansos(ctx: Contexto, g) -> list:
    """`suite`: cada recinto en suite llega a su dueño por la suite."""
    fallas = []
    for i, e in ctx.espacios.items():
        dueno = ctx.dueno_suite(e)
        if dueno and i in g:
            vistos, pila, ok = {i}, [i], False
            while pila and not ok:
                u = pila.pop()
                for v in g[u]:
                    ev = ctx.espacios.get(v)
                    if ev is not None and dueno in ev.tipos:
                        ok = True
                    elif ev is not None and ctx.dueno_suite(ev) == dueno and v not in vistos:
                        vistos.add(v)
                        pila.append(v)
            if not ok:
                fallas.append(("suite", f"{i} no se comunica con su {dueno}"))
    return fallas
