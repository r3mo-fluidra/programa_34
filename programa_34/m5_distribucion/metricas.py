"""Puntaje y medidas de una planta (diseño §6), sobre la planta en metros."""
from __future__ import annotations

from programa_34.comun.numeros import r1, r3
from programa_34.m5_distribucion.geometria import EPS, area, area_neta, bordes, muro, solape
from programa_34.m5_distribucion import metricas_estructura
from programa_34.m5_distribucion.modelos import Contexto, minimos_mobiliario
from programa_34.m5_distribucion.recorridos import Recorridos
from programa_34.m5_distribucion.reglas import base, circulacion_sin_puerta, closets_por_la_punta, descansos, grafo_comunicacion, piezas


def adyacencias(planta: dict, ctx: Contexto, g=None) -> list:
    """[a, b, muro_m, vínculo|None] de cada par del mismo piso que comparte borde (la circulación como una pieza).
    El vínculo de la escalera vale solo en el lado corto de su descanso (`reglas.descansos`): el resto de su muro
    con la misma pieza va en otra fila, sin vínculo."""
    g = g if g is not None else grafo_comunicacion(planta, ctx)
    vinculos = {frozenset((base(a), base(b))): d["vinculo"] for a, b, d in g.edges(data=True)}
    descanso = descansos(planta, ctx)
    filas = []
    for piso in sorted(planta["pisos"]):
        largos: dict = {}
        ps = piezas(planta, piso)
        for i, (a, ra) in enumerate(ps):
            for b, rb in ps[i + 1:]:
                m = muro(ra, rb)
                if a != b and m > EPS:
                    lado = descanso.get(a) or descanso.get(b)
                    rot = rb if descanso.get(a) else ra
                    en_lado = muro(lado, rot) if lado else 0.0
                    t, d = largos.get((a, b), (0.0, 0.0))
                    largos[(a, b)] = (t + m, d + en_lado)
        for (a, b), (m, d) in largos.items():
            if a.startswith("sobrante_p") or b.startswith("sobrante_p"):
                continue
            v = vinculos.get(frozenset((a, b)))
            if v is not None and (a in descanso or b in descanso) and m - d > EPS:
                filas.append([a, b, round(d, 2), v])
                filas.append([a, b, round(m - d, 2), None])
            else:
                filas.append([a, b, round(m, 2), v])
    return filas


def evaluar(planta: dict, ctx: Contexto, g=None) -> tuple[dict, dict, list]:
    """(evaluacion, medido, adyacencias)."""
    cfg = ctx.config
    g = g if g is not None else grafo_comunicacion(planta, ctx)
    ady = adyacencias(planta, ctx, g)
    largo: dict = {}
    for a, b, m, _ in ady:                     # la escalera puede tener dos filas con la misma pieza
        largo[frozenset((a, b))] = largo.get(frozenset((a, b)), 0.0) + m
    rects = {r["id"]: tuple(r["rect_m"]) for p in planta["pisos"].values() for r in p["recintos"]}
    huellas = {p: tuple(q["huella_m"]) for p, q in planta["pisos"].items()}
    total = sum(area_neta(q) for q in planta["pisos"].values())     # sin los vacíos (casa en L)

    mismo_piso = [(par, rel) for par, rel in ctx.relaciones.items()
                  if len({ctx.espacios[i].planta for i in par if i in ctx.espacios}) == 1]
    directas = [par for par, rel in mismo_piso if rel == "directa"]   # cumplida = muro compartido, con o sin puerta
    negativas = [par for par, rel in mismo_piso if rel == "negativa"]
    c_directas = (sum(largo.get(p, 0.0) >= cfg.puerta_min_m - EPS for p in directas) / len(directas)
                  if directas else None)
    n_neg = sum(largo.get(p, 0.0) > EPS for p in negativas)
    c_negativas = 1 - n_neg / len(negativas) if negativas else None

    # circulación honesta: sobre la huella sin el garaje; lo más angosto que la norma es sobrante (no comunica)
    circ = sum(area(tuple(x)) for q in planta["pisos"].values() for x in q["circulacion"]["rects_m"])
    sobrante = sum(area(tuple(x)) for q in planta["pisos"].values() for x in (q.get("sobrante") or {}).get("rects_m", []))
    garajes = sum(area(rects[i]) for i, e in ctx.espacios.items() if e.tipo == "garaje" and i in rects)
    sin_garaje = total - garajes
    circ_pct = 100 * circ / sin_garaje if sin_garaje else 0.0
    sobrante_pct = 100 * sobrante / sin_garaje if sin_garaje else 0.0
    marcados = circulacion_sin_puerta(g, ctx)
    sin_puerta = sum(area(g.nodes[n]["rect"]) for n in marcados)
    # sobreancho de los tramos que se quedan: lo que pasa del ancho del pasillo a lo largo del tramo
    exceso = sum(max(0.0, area(d["rect"]) - cfg.ancho_pasillo_m * max(d["rect"][2], d["rect"][3]))
                 for n, d in g.nodes(data=True) if "#" in n and n not in marcados)
    rec = Recorridos(planta, ctx, g)
    n_cruces, detalle_cruces = rec.cruces()
    puertas = rec.puertas_privadas_m()
    c_circ = max(0.0, min(1.0, 1 - (circ_pct + sobrante_pct) / cfg.circulacion_max_pct))

    pesos_area = sum(area(r) for r in rects.values())
    c_comp = sum(area(r) * min(r[2], r[3]) / max(r[2], r[3]) for r in rects.values()) / pesos_area

    lados_garaje = set()
    for i, e in ctx.espacios.items():
        if e.tipo == "garaje" and i in rects:
            lados_garaje |= bordes(rects[i], huellas[e.planta])
    cumplidas = []
    for eid, fachada in ctx.fachadas:
        if eid not in rects:
            continue
        b = bordes(rects[eid], huellas[ctx.espacios[eid].planta])
        if fachada == "lateral":
            cumplidas.append(bool(b & ({"izquierda", "derecha"} - lados_garaje)))
        else:
            cumplidas.append(fachada in b)
    c_fach = sum(cumplidas) / len(cumplidas) if cumplidas else None

    filas_apilar = [(a, ab) for a, ab in ctx.apilar if a in rects]
    c_apilar = (sum(any(solape(rects[a], rects[x]) for x in ab if x in rects) for a, ab in filas_apilar)
                / len(filas_apilar) if filas_apilar else None)

    interior = sum(m for a, b, m, v in ady if v != "abierto")
    perimetro = sum(2 * (h[2] + h[3]) for h in huellas.values())
    muros_pct = 100 * (perimetro * cfg.muro_exterior_m + interior * cfg.muro_interior_m) / total if total else 0.0

    con_mobiliario = {i: m for i in rects if i in ctx.espacios
                      and (m := minimos_mobiliario(cfg, ctx.espacios[i])) is not None}
    bajo_mobiliario = [i for i, (corto, largo) in con_mobiliario.items()
                       if min(rects[i][2], rects[i][3]) < corto - EPS or max(rects[i][2], rects[i][3]) < largo - EPS]
    c_mobiliario = 1 - len(bajo_mobiliario) / len(con_mobiliario) if con_mobiliario else None
    n_recorridos = 2 + sum(e.tipo in ("dorm", "dorm_principal", "dorm_huespedes") for e in ctx.espacios.values())
    c_puertas = None if puertas is None else max(0.0, min(1.0, (3.0 - puertas) / 1.8))   # 1 con <= 1,2 m; 0 con >= 3
    estructura = metricas_estructura.medir(planta, ctx, ady)
    c_apoyo = None if estructura["apoyo_carga_pct"] is None else estructura["apoyo_carga_pct"] / 100
    comp = {"directas": c_directas, "negativas": c_negativas, "circulacion": c_circ, "compacidad": c_comp,
            "fachadas": c_fach, "apilar": c_apilar, "cruces": 1 - min(1.0, n_cruces / n_recorridos),
            "puertas_privadas": c_puertas, "mobiliario": c_mobiliario, "apoyo": c_apoyo}
    usados = {k: v for k, v in comp.items() if v is not None and cfg.pesos.get(k, 0) > 0}
    suma = sum(cfg.pesos[k] for k in usados)
    puntaje = 100 * sum(cfg.pesos[k] * v for k, v in usados.items()) / suma if suma else 0.0
    evaluacion = {"puntaje": r1(puntaje), "compacidad": r3(c_comp)}
    medido = {"muros_pct": r1(muros_pct), "circulacion_pct": r1(circ_pct), "sobrante_pct": r1(sobrante_pct),
              "circulacion_sin_puerta_m2": round(sin_puerta, 2),
              "circulacion_exceso_m2": round(exceso, 2),
              "relaciones_directas_cumplidas_pct": None if c_directas is None else r1(100 * c_directas),
              "negativas_adyacentes": n_neg,
              "construida_exceso_pct": None if not ctx.construida_m2 else r1(100 * (total / ctx.construida_m2 - 1)),
              "fachadas_cumplidas_pct": None if c_fach is None else r1(100 * c_fach),
              "apilados_pct": None if c_apilar is None else r1(100 * c_apilar),
              "cruces": n_cruces, "cruces_detalle": detalle_cruces,
              "puertas_privadas_m": None if puertas is None or puertas == float("inf") else r1(puertas),
              "bano_compartido_sin_circulacion": puertas == float("inf"),
              "bajo_lado_mobiliario": sorted(bajo_mobiliario),
              **estructura, "closets_por_la_punta": closets_por_la_punta(ctx, g)}
    return evaluacion, medido, ady
