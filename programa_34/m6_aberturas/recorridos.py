"""Recorridos de una planta medidos con sus aberturas (06): desde la entrada (visitas, servicio, familia) y desde cada
dormitorio (a la cocina o el estar, y a la salida).

Grafo: un nodo por abertura (su punto medio); dos aberturas del mismo recinto se unen con la distancia ortogonal
(|dx| + |dy|) entre sus puntos medios, exacta dentro de un rectángulo. En un espacio de varios rectángulos (la
circulación) se camina por dentro: de un rectángulo a otro solo por un borde compartido de al menos `paso_min_m`,
cruzándolo por el punto que acorte el camino; así dos piezas que se tocan por una esquina no se comunican y el largo no
atraviesa muros. Las escaleras de pisos seguidos se unen sumando `tramo_escalera_m`.
Cada recorrido va por el camino más corto que no pase por recintos de sus tipos `evitar` (si no hay otro, los cruza: el
camino paga `RODEO` por cada tramo dentro de uno de ellos); `cruza` son los recintos atravesados de esos tipos y
`largo_m` es el largo real del camino.
"""
from __future__ import annotations

import networkx as nx

from programa_34.comun.numeros import r1
from programa_34.m6_aberturas import geometria as geo

EXTERIOR = "exterior"
RODEO = 1000.0          # costo extra de pasar por un recinto a evitar: se cruza solo si no hay otro camino


def _medio(a: dict) -> tuple:
    return ((a["de_m"][0] + a["a_m"][0]) / 2, (a["de_m"][1] + a["a_m"][1]) / 2)


def alcanzables(aberturas: list, tipos: dict, piso_de: dict) -> set:
    """Espacios (recintos y circulaciones) a los que se llega desde el exterior pasando por aberturas; las escaleras de
    pisos seguidos se comunican entre sí."""
    g = nx.Graph()
    g.add_node(EXTERIOR)
    for a in aberturas:
        u, v = a["entre"]
        g.add_edge(u, v)
    escaleras = [(piso_de[e], e) for e in g.nodes if tipos.get(e) == "escalera"]
    for pa, ea in escaleras:
        for pb, eb in escaleras:
            if pb == pa + 1:
                g.add_edge(ea, eb)
    return nx.node_connected_component(g, EXTERIOR)


def dormitorios_sin_bano(aberturas: list, tipos: dict, piso_de: dict, regla: dict) -> list:
    """Dormitorios de `regla.dormitorios` que no llegan a un baño de `regla.banos` sin pasar por un recinto de
    `regla.no_cruzar` (aparte de sí mismos)."""
    g = nx.Graph()
    for a in aberturas:
        u, v = a["entre"]
        g.add_edge(u, v)
    escaleras = [(piso_de[e], e) for e in g.nodes if tipos.get(e) == "escalera"]
    for pa, ea in escaleras:
        for pb, eb in escaleras:
            if pb == pa + 1:
                g.add_edge(ea, eb)
    sin = []
    for d in sorted(e for e in g.nodes if tipos.get(e) in regla["dormitorios"]):
        visto, pila, llega = {d}, [d], False
        while pila and not llega:
            for v in g.neighbors(pila.pop()):
                if v in visto:
                    continue
                visto.add(v)
                if tipos.get(v) in regla["banos"]:
                    llega = True
                    break
                if v != EXTERIOR and tipos.get(v) not in regla["no_cruzar"]:
                    pila.append(v)
        if not llega:
            sin.append(d)
    return sin


def _en(punto, rect, eps: float = 0.011) -> bool:
    x, y = punto
    return rect[0] - eps <= x <= rect[0] + rect[2] + eps and rect[1] - eps <= y <= rect[1] + rect[3] + eps


def _manhattan(p, q) -> float:
    return abs(p[0] - q[0]) + abs(p[1] - q[1])


def _portales(rects: list, paso_min: float, puntos=()) -> list:
    """[(i, j, punto)] de los pasos por los bordes compartidos de al menos `paso_min` entre rectángulos del espacio.

    Cada borde da varios candidatos: su punto medio, sus extremos recortados en `paso_min / 2` y la proyección de cada
    punto de `puntos` (las aberturas del espacio) sobre él; el camino más corto elige el que le sirve."""
    salida = []
    for i, a in enumerate(rects):
        for j in range(i + 1, len(rects)):
            for _, muro in geo.compartido(a, rects[j]):
                if geo.largo(muro) < paso_min - geo.EPS:
                    continue
                eje, d, h = muro[0], muro[2], muro[3]
                lo, hi = d + paso_min / 2, h - paso_min / 2
                pos = {round((d + h) / 2, 6), round(lo, 6), round(hi, 6)}
                for q in puntos:
                    pos.add(round(min(hi, max(lo, q[0] if eje == "x" else q[1])), 6))
                for t in sorted(pos):
                    salida.append((i, j, tuple(geo.puntos(muro, t, t)[0])))
    return salida


def piezas(rects: list, paso_min: float) -> int:
    """Cuántas partes forman los rectángulos si solo se pasa por bordes compartidos de al menos `paso_min`."""
    h = nx.Graph()
    h.add_nodes_from(range(len(rects)))
    h.add_edges_from((i, j) for i, j, _ in _portales(rects, paso_min))
    return nx.number_connected_components(h)


def _distancias(puntos: dict, rects: list, paso_min: float) -> dict:
    """{(u, v): largo} del camino por dentro de los rectángulos entre las aberturas `puntos` = {id: (x, y)}."""
    h = nx.Graph()
    portales = _portales(rects, paso_min, list(puntos.values()))
    for k, (i, j, p) in enumerate(portales):
        h.add_node(("p", k), punto=p, rects={i, j})
    for u, p in puntos.items():
        h.add_node(u, punto=p, rects={i for i, r in enumerate(rects) if _en(p, r)})
    for i in range(len(rects)):
        nodos = [n for n, d in h.nodes(data=True) if i in d["rects"]]
        for a, n in enumerate(nodos):
            for m in nodos[a + 1:]:
                peso = _manhattan(h.nodes[n]["punto"], h.nodes[m]["punto"])
                if not h.has_edge(n, m) or h.edges[n, m]["peso"] > peso:
                    h.add_edge(n, m, peso=peso)
    salida = {}
    for u in puntos:
        dist = nx.single_source_dijkstra_path_length(h, u, weight="peso")
        for v in puntos:
            if v != u and v in dist:
                salida[(u, v)] = dist[v]
    return salida


def _grafo(aberturas: list, tipos: dict, piso_de: dict, tramo: float, rects_de: dict | None = None,
           paso_min: float = 0.6) -> tuple:
    """`tipos` = {recinto: tipo}; `piso_de` = {recinto o circulación: piso}; `rects_de` = {espacio: [rects]} de
    los espacios de varios rectángulos (los demás se unen en línea ortogonal)."""
    rects_de = rects_de or {}
    g = nx.Graph()
    por_espacio = {}
    for a in aberturas:
        g.add_node(a["id"], punto=_medio(a), piso=a["piso"])
        for e in a["entre"]:
            if e != EXTERIOR:
                por_espacio.setdefault(e, []).append(a["id"])

    def unir(u, v, peso, via):
        if u != v and (not g.has_edge(u, v) or g.edges[u, v]["peso"] > peso):
            g.add_edge(u, v, peso=peso, via=via)

    for espacio, ids in por_espacio.items():
        rects = rects_de.get(espacio) or []
        if len(rects) > 1:
            for (u, v), peso in _distancias({u: g.nodes[u]["punto"] for u in ids}, rects, paso_min).items():
                unir(u, v, peso, espacio)
            continue
        for i, u in enumerate(ids):
            for v in ids[i + 1:]:
                unir(u, v, _manhattan(g.nodes[u]["punto"], g.nodes[v]["punto"]), espacio)
    escaleras = sorted((piso_de[e], e) for e in por_espacio if tipos.get(e) == "escalera")
    for pa, ea in escaleras:
        for pb, eb in escaleras:
            if pb != pa + 1:
                continue
            for u in por_espacio[ea]:
                for v in por_espacio[eb]:
                    (x1, y1), (x2, y2) = g.nodes[u]["punto"], g.nodes[v]["punto"]
                    unir(u, v, abs(x1 - x2) + abs(y1 - y2) + tramo, ea)
    return g, por_espacio


def _peso(tipos: dict, evitar, propio: str):
    """Peso de Dijkstra que castiga los tramos dentro de un recinto a evitar (salvo `propio`, el de salida)."""
    malos = {e for e, t in tipos.items() if t in evitar} - {propio}
    return lambda u, v, d: d["peso"] + (RODEO if d["via"] in malos else 0.0)


def _largo(g, camino: list) -> float:
    return sum(g.edges[u, v]["peso"] for u, v in zip(camino, camino[1:]))


def _pasa_por(g, camino: list, origen: str, destino: str) -> list:
    pasa = [origen]
    for u, v in zip(camino, camino[1:]):
        via = g.edges[u, v]["via"]
        if via != pasa[-1]:
            pasa.append(via)
    if pasa[-1] != destino:
        pasa.append(destino)
    return pasa


def medir(aberturas: list, tipos: dict, piso_de: dict, cfg: dict, rects_de: dict | None = None) -> list:
    """Filas {recorrido, hacia, largo_m, pasa_por, cruza} de una planta (largo_m null si no se llega).

    Un recorrido con `desde` sale de la primera puerta exterior de esas clases y da una fila por destino de `hacia`.
    Uno con `desde_tipos` da una fila por recinto de esos tipos (campo `desde`), hacia el destino más cercano: un
    recinto de `hacia` o, con `hacia_salidas`, una puerta exterior de esas clases (`hacia: exterior`, `salida`)."""
    g, por_espacio = _grafo(aberturas, tipos, piso_de, cfg["general"]["tramo_escalera_m"], rects_de,
                            cfg["general"]["paso_min_m"])
    filas = []
    for nombre, r in cfg["recorridos"].items():
        if "desde_tipos" in r:
            filas += _desde_recintos(g, por_espacio, aberturas, tipos, nombre, r)
            continue
        inicio = next((a for clase in r["desde"] for a in aberturas
                       if a["clase"] == clase and EXTERIOR in a["entre"]), None)
        destinos = [e for e in tipos if tipos[e] in r["hacia"]]
        if inicio is None or not destinos:
            continue
        adentro = next(e for e in inicio["entre"] if e != EXTERIOR)
        dist, caminos = nx.single_source_dijkstra(g, inicio["id"], weight=_peso(tipos, r["evitar"], adentro))
        for destino in sorted(destinos, key=lambda e: (r["hacia"].index(tipos[e]), e)):
            llegadas = [u for u in por_espacio.get(destino, []) if u in dist]
            if destino == adentro:
                llegadas = [inicio["id"]]
            if not llegadas:
                filas.append({"recorrido": nombre, "hacia": destino, "largo_m": None, "pasa_por": [], "cruza": []})
                continue
            fin = min(llegadas, key=lambda u: (dist[u], u))
            pasa = _pasa_por(g, caminos[fin], adentro, destino)
            cruza = [e for e in pasa[:-1] if tipos.get(e) in r["evitar"]]
            filas.append({"recorrido": nombre, "hacia": destino, "largo_m": r1(_largo(g, caminos[fin])),
                          "pasa_por": pasa, "cruza": cruza})
    return filas


def _desde_recintos(g, por_espacio: dict, aberturas: list, tipos: dict, nombre: str, r: dict) -> list:
    """Una fila por recinto de `desde_tipos`, hacia su destino más cercano (ver `medir`)."""
    if "hacia_salidas" in r:
        metas = {a["id"]: EXTERIOR for a in aberturas if a["clase"] in r["hacia_salidas"] and EXTERIOR in a["entre"]}
    else:
        metas = {u: e for e in tipos if tipos[e] in r["hacia"] for u in por_espacio.get(e, [])}
    filas = []
    for origen in sorted(e for e in tipos if tipos[e] in r["desde_tipos"]):
        salidas = [u for u in por_espacio.get(origen, []) if u in g]
        fila = {"recorrido": nombre, "desde": origen, "hacia": None, "largo_m": None, "pasa_por": [], "cruza": []}
        if salidas and metas:
            dist, caminos = nx.multi_source_dijkstra(g, set(salidas), weight=_peso(tipos, r["evitar"], origen))
            llegadas = [u for u in metas if u in dist and metas[u] != origen]
            if llegadas:
                fin = min(llegadas, key=lambda u: (dist[u], u))
                destino = metas[fin]
                pasa = _pasa_por(g, caminos[fin], origen, destino)
                fila.update(hacia=destino, largo_m=r1(_largo(g, caminos[fin])), pasa_por=pasa,
                            cruza=[e for e in pasa[1:-1] if tipos.get(e) in r["evitar"]],
                            **({"salida": fin} if destino == EXTERIOR else {}))
        if fila["hacia"] is None:
            fila["hacia"] = "exterior" if "hacia_salidas" in r else "-"
        filas.append(fila)
    return filas
