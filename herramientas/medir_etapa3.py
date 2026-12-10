"""Medición de la etapa 3 del módulo 5. shortcut: temporal; cruces, puertas_privadas_m y la circulación privada pasan a
metricas.py en los pasos 3.2–3.4 y entonces este script se borra.

Tabla de un 05_plantas.yaml con las métricas actuales y tres nuevas.

Uso: python -I herramientas/medir_etapa3.py <05_plantas.yaml> <04_variantes.yaml> [--detalle]

Trabaja sobre la grilla de celdas de 0,6 m. Como el 5 no dibuja puertas, la «puerta» de un recinto es cualquier celda
de circulación que toca su borde (criterio conservador: pasar junto al muro de un dormitorio que abre al pasillo
cuenta como pasar por su puerta).

- cruces: recorridos cruzados (criterio 3 del usuario). Recorridos por el grafo celdas de circulación + recintos
  (vínculos de `adyacencias`), camino más corto:
    visitas  entrada -> sala (o sala_familiar / great room)    cruza si pisa una celda que da a un recinto privado
    servicio garaje  -> cocina (o fusionado con cocina)        ídem
    familia  cada dormitorio -> cocina                         cruza si atraviesa la sala formal o el garaje
  cruces = recorridos con al menos un cruce.
- puertas_privadas_m: por baño compartido (tipo bano con directa a dormitorios), la menor distancia máxima por la
  circulación entre una puerta del baño y las de sus dormitorios (criterio 1). None si alguno no abre a circulación.
- circ_privada_extra_pct: circulación que solo da a recintos privados y no está en el camino desde la entrada del ala
  privada hasta la puerta de cada recinto privado, sobre la huella sin garaje (criterio 2).
"""
import sys
from collections import defaultdict
from statistics import mean

import networkx as nx
import yaml

G = 0.6
PASO_RECINTO = 3.0      # costo de atravesar un recinto en los recorridos (m)


def celdas(r, x0, y0):
    x, y, w, h = r
    i0, j0 = round((x - x0) / G), round((y - y0) / G)
    return {(i, j) for i in range(i0, i0 + round(w / G)) for j in range(j0, j0 + round(h / G))}


def tipo_base(i):
    return i.rsplit("_", 1)[0] if i.rsplit("_", 1)[-1].isdigit() else i


def medir(p, var):
    zona = {e["id"]: e["zona"] for e in var["espacios"]}
    tipo = {e["id"]: e["tipo"] for e in var["espacios"]}
    rel = {frozenset((a, b)): r for a, b, r in var["relaciones"]}
    x0 = min(q["huella_m"][0] for q in p["pisos"].values())
    y0 = min(q["huella_m"][1] for q in p["pisos"].values())
    g = nx.Graph()
    duenio, contacto = {}, defaultdict(set)     # celda -> recinto ; recinto -> celdas de circulación que lo tocan
    circ_celdas, sin_garaje, priv_extra = set(), 0.0, 0
    for piso, q in p["pisos"].items():
        hu = q["huella_m"]
        sin_garaje += (hu[2] * hu[3] - sum(v[2] * v[3] for v in q.get("vacios_m", []))
                       - sum(r["area_m2"] for r in q["recintos"] if r["tipo"] == "garaje"))
        for r in q["recintos"]:
            for c in celdas(r["rect_m"], x0, y0):
                duenio[(piso, c)] = r["id"]
        cc = set()
        for r in q["circulacion"]["rects_m"]:
            cc |= {(piso, c) for c in celdas(r, x0, y0)}
        circ_celdas |= cc
        for (pz, (i, j)) in sorted(cc):
            for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                v = (pz, (i + d[0], j + d[1]))
                if v in cc:
                    g.add_edge(("c", pz, (i, j)), ("c",) + v, w=G)
                elif v in duenio:
                    rid = duenio[v]
                    contacto[rid].add(("c", pz, (i, j)))
    for rid, cs in sorted(contacto.items()):
        for c in sorted(cs):
            g.add_edge(("r", rid), c, w=PASO_RECINTO / 2)
    for a, b, m, v in p["adyacencias"]:
        if v is not None and not a.startswith("circulacion") and not b.startswith("circulacion"):
            g.add_edge(("r", a), ("r", b), w=PASO_RECINTO)
    escaleras = defaultdict(list)
    for q in p["pisos"].values():
        for r in q["recintos"]:
            if r["tipo"] == "escalera":
                escaleras[r["id"].rsplit("_p", 1)[0]].append(r["id"])
    for ids in escaleras.values():
        for a, b in zip(ids, ids[1:]):
            g.add_edge(("r", a), ("r", b), w=4.0)

    privados = {i for i, z in zona.items() if z == "privado"}
    da_a = defaultdict(set)     # celda de circulación -> recintos a los que da
    for rid, cs in sorted(contacto.items()):
        for c in sorted(cs):
            da_a[c].add(rid)

    def camino(a, b):
        try:
            return nx.shortest_path(g, ("r", a), ("r", b), weight="w")
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            return None

    def primero(cands):
        return next((i for i in cands if ("r", i) in g), None)

    ids = list(tipo)
    entrada = primero([i for i in ids if tipo[i] == "entrada"])
    sala = primero([i for i in ids if tipo[i] == "sala"] + [i for i in ids if "sala_familiar" in tipo[i]] +
                   [i for i in ids if tipo[i] == "great_room"])
    garaje = primero([i for i in ids if tipo[i] == "garaje"])
    cocina = primero([i for i in ids if "cocina" in tipo[i] or tipo[i] == "great_room"])
    salas_formales = {i for i in ids if tipo[i] == "sala"}
    cruces, detalle = 0, []
    for nombre, a, b in (("visitas", entrada, sala), ("servicio", garaje, cocina)):
        if a and b:
            c = camino(a, b)
            if c and any(n[0] == "c" and (da_a[n] & privados) for n in c):
                cruces += 1
                detalle.append(nombre)
    for d in [i for i in ids if tipo[i] in ("dorm", "dorm_principal", "dorm_huespedes")]:
        if cocina:
            c = camino(d, cocina)
            if c and any(n[0] == "r" and (n[1] in salas_formales or tipo.get(n[1]) == "garaje") for n in c[1:-1]):
                cruces += 1
                detalle.append(f"familia:{d}")

    # puertas privadas: baño compartido y sus dormitorios
    sub = g.subgraph([n for n in g if n[0] == "c"])
    puertas = []
    for b in [i for i in ids if tipo[i] == "bano"]:
        dorms = [d for d in ids if tipo[d] in ("dorm", "dorm_huespedes") and rel.get(frozenset((b, d))) == "directa"]
        if not dorms:
            continue
        if not contacto.get(b) or any(not contacto.get(d) for d in dorms):
            puertas.append(None)
            continue
        mejor = None
        for c in contacto[b]:
            dist = nx.single_source_dijkstra_path_length(sub, c, weight="w")
            peor = max(min((dist.get(x, 1e9) for x in contacto[d]), default=1e9) for d in dorms)
            mejor = peor if mejor is None else min(mejor, peor)
        puertas.append(round(mejor, 1) if mejor < 1e8 else None)

    # circulación privada extra
    for comp in nx.connected_components(sub):
        priv = {c for c in comp if da_a[c] and da_a[c] <= privados}
        if not priv:
            continue
        # entrada del ala privada: celdas privadas vecinas de una celda que da a algo no privado o a la escalera
        bordes = {c for c in priv if any(n in comp and n not in priv for n in sub.neighbors(c))}
        bordes |= {c for c in comp if any(tipo.get(r) == "escalera" for r in da_a[c])}
        sueltas = {c for c in comp if not da_a[c]}
        zona_priv = priv | {c for c in sueltas if any(n in priv for n in sub.neighbors(c))}
        if not bordes:
            continue
        necesarias = set()
        for r in privados:
            objetivos = contacto.get(r, set()) & comp
            if not objetivos:
                continue
            dist, paths = nx.multi_source_dijkstra(sub.subgraph(comp), bordes, weight="w")
            t = min(objetivos, key=lambda x: dist.get(x, 1e9))
            necesarias |= set(paths.get(t, []))
        priv_extra += len(zona_priv - necesarias)
    return {"cruces": cruces, "detalle": detalle, "puertas": puertas,
            "priv_extra_pct": 100 * priv_extra * G * G / sin_garaje if sin_garaje else 0.0}


def resumen(plantas: dict, var: dict) -> dict:
    """Las medidas de la tabla de la etapa 3 como números (lo usa también herramientas/ruido_etapa3.py)."""
    filas = [(p, p["medido"], medir(p, var[p["variante"]]), len(p["pisos"])) for p in plantas["plantas"]]
    p1 = [f for f in filas if f[3] == 1]
    p2 = [f for f in filas if f[3] == 2]
    pts = [x for f in filas for x in f[2]["puertas"]]
    ok = [x for x in pts if x is not None]
    huella = sum(q["huella_m"][2] * q["huella_m"][3] - sum(v[2] * v[3] for v in q.get("vacios_m", []))
                 - sum(r["area_m2"] for r in q["recintos"] if r["tipo"] == "garaje")
                 for f in filas for q in f[0]["pisos"].values())
    m = lambda k: mean(f[1][k] for f in filas) if filas else 0.0
    return {
        "plantas": len(filas), "variantes": len(var),
        "p1_max": sum(f[0]["variante"].startswith("familia_tipo-p1-max") for f in filas),
        "puntaje": mean(f[0]["evaluacion"]["puntaje"] for f in filas) if filas else 0.0,
        "circulacion": m("circulacion_pct"), "circulacion_1p": mean(f[1]["circulacion_pct"] for f in p1) if p1 else 0.0,
        "sobrante": m("sobrante_pct"), "directas": m("relaciones_directas_cumplidas_pct"),
        "sin_puerta": 100 * sum(f[1].get("circulacion_sin_puerta_m2", 0) for f in filas) / huella if huella else 0.0,
        "exceso": m("construida_exceso_pct"), "exceso_15": sum(f[1]["construida_exceso_pct"] > 15 for f in filas),
        "cruces_2p": sum(f[2]["cruces"] for f in p2), "cruces_1p": sum(f[2]["cruces"] for f in p1),
        "puertas_m": mean(ok) if ok else None, "puertas_sin": pts.count(None),
        "priv_extra": mean(f[2]["priv_extra_pct"] for f in filas) if filas else 0.0,
        "cruces_nuevos_2p": sum(f[1].get("cruces", 0) for f in p2), "cruces_nuevos_1p": sum(f[1].get("cruces", 0) for f in p1),
        "apoyo": mean(f[1]["apoyo_muros_altos_pct"] for f in p2) if p2 and "apoyo_muros_altos_pct" in p2[0][1] else None,
        "apoyo_carga": mean(f[1]["apoyo_carga_pct"] for f in p2) if p2 and "apoyo_carga_pct" in p2[0][1] else None,
        "arriostramiento": max((f[1].get("arriostramiento_max_m", 0) for f in filas), default=0),
        "exceso_circ": mean(f[1].get("circulacion_exceso_m2", 0) for f in filas) if filas else 0.0,
        "ids": sorted(f[0]["id"] for f in filas),
        "por_planta": {f[0]["id"]: {"circulacion": f[1]["circulacion_pct"], "detalle": f[2]["detalle"]} for f in filas},
    }


def main():
    plantas = yaml.safe_load(open(sys.argv[1]))
    var = {v["id"]: v for v in yaml.safe_load(open(sys.argv[2]))["variantes"]}
    filas = []
    for p in plantas["plantas"]:
        m = p["medido"]
        x = medir(p, var[p["variante"]])
        pisos = len(p["pisos"])
        filas.append((p, m, x, pisos))
        if "--detalle" in sys.argv:
            print(f"{p['id'][13:]:22} circ {m['circulacion_pct']:5.1f} dir {m['relaciones_directas_cumplidas_pct']:5.1f} "
                  f"exc {m['construida_exceso_pct']:5.1f} cruces {x['cruces']} {x['detalle']} "
                  f"puertas {x['puertas']} priv_extra {x['priv_extra_pct']:.1f}")
    n = len(filas)
    p1 = [f for f in filas if f[3] == 1]
    p2 = [f for f in filas if f[3] == 2]
    pts = [x for f in filas for x in f[2]["puertas"]]
    con_p1max = sum(f[0]["variante"].startswith("familia_tipo-p1-max") for f in filas)
    print(f"plantas {n} de {len(var)} (p1-max {con_p1max}) | puntaje {mean(f[0]['evaluacion']['puntaje'] for f in filas):.1f}")
    print(f"circulación {mean(f[1]['circulacion_pct'] for f in filas):.1f} % | sobrante "
          f"{mean(f[1]['sobrante_pct'] for f in filas):.1f} % | directas "
          f"{mean(f[1]['relaciones_directas_cumplidas_pct'] for f in filas):.1f} %")
    print(f"construida exceso {mean(f[1]['construida_exceso_pct'] for f in filas):.1f} % (>15 %: "
          f"{sum(f[1]['construida_exceso_pct'] > 15 for f in filas)})")
    print(f"cruces: 2 pisos {sum(f[2]['cruces'] for f in p2)} en {sum(f[2]['cruces'] > 0 for f in p2)}/{len(p2)} plantas;"
          f" 1 piso {sum(f[2]['cruces'] for f in p1)} en {sum(f[2]['cruces'] > 0 for f in p1)}/{len(p1)}"
          f" (máx por planta 1 piso: {max((f[2]['cruces'] for f in p1), default=0)})")
    ok = [x for x in pts if x is not None]
    print(f"puertas_privadas_m: media {mean(ok):.1f} m en {len(ok)} baños; sin circulación común {pts.count(None)}"
          if ok else f"puertas_privadas_m: sin datos ({pts.count(None)} sin circulación común)")
    print(f"circulación privada extra {mean(f[2]['priv_extra_pct'] for f in filas):.1f} % de la huella sin garaje")


if __name__ == "__main__":
    main()
