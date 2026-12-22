"""Recorridos de una planta medidos con sus aberturas (06): visitas, servicio y familia.

Grafo: un nodo por abertura (su punto medio); dos aberturas del mismo recinto o circulación se unen con la distancia
ortogonal (|dx| + |dy|) entre sus puntos medios, y las escaleras de pisos seguidos se unen sumando `tramo_escalera_m`.
Cada recorrido sale de la primera puerta exterior de sus clases `desde` (en orden) y llega a cada recinto de sus tipos
`hacia` por el camino más corto; `cruza` son los recintos atravesados cuyo tipo está en `evitar`.
"""
from __future__ import annotations

import networkx as nx

from programa_34.comun.numeros import r1

EXTERIOR = "exterior"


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


def _grafo(aberturas: list, tipos: dict, piso_de: dict, tramo: float) -> tuple:
    """`tipos` = {recinto: tipo}; `piso_de` = {recinto o circulación: piso}."""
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
        for i, u in enumerate(ids):
            for v in ids[i + 1:]:
                (x1, y1), (x2, y2) = g.nodes[u]["punto"], g.nodes[v]["punto"]
                unir(u, v, abs(x1 - x2) + abs(y1 - y2), espacio)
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


def medir(aberturas: list, tipos: dict, piso_de: dict, cfg: dict) -> list:
    """Filas {recorrido, hacia, largo_m, pasa_por, cruza} de una planta (largo_m null si no se llega)."""
    reglas = cfg["recorridos"]
    g, por_espacio = _grafo(aberturas, tipos, piso_de, cfg["general"]["tramo_escalera_m"])
    filas = []
    for nombre, r in reglas.items():
        inicio = next((a for clase in r["desde"] for a in aberturas
                       if a["clase"] == clase and EXTERIOR in a["entre"]), None)
        destinos = [e for e in tipos if tipos[e] in r["hacia"]]
        if inicio is None or not destinos:
            continue
        dist, caminos = nx.single_source_dijkstra(g, inicio["id"], weight="peso")
        adentro = next(e for e in inicio["entre"] if e != EXTERIOR)
        for destino in sorted(destinos, key=lambda e: (r["hacia"].index(tipos[e]), e)):
            llegadas = [u for u in por_espacio.get(destino, []) if u in dist]
            if destino == adentro:
                llegadas = [inicio["id"]]
            if not llegadas:
                filas.append({"recorrido": nombre, "hacia": destino, "largo_m": None, "pasa_por": [], "cruza": []})
                continue
            fin = min(llegadas, key=lambda u: (dist[u], u))
            camino = caminos[fin]
            pasa = [adentro]
            for u, v in zip(camino, camino[1:]):
                via = g.edges[u, v]["via"]
                if via != pasa[-1]:
                    pasa.append(via)
            if pasa[-1] != destino:
                pasa.append(destino)
            cruza = [e for e in pasa[:-1] if tipos.get(e) in r["evitar"]]
            filas.append({"recorrido": nombre, "hacia": destino, "largo_m": r1(dist[fin]), "pasa_por": pasa,
                          "cruza": cruza})
    return filas
