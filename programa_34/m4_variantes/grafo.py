"""Grafo de un programa (o de una variante), su `clave_grafo` y la confirmación isomorfa.

- Grafo no dirigido. Cada nodo tiene un solo atributo `etiqueta` = "<tipo>|<área redondeada>|<planta>"
  (un espacio en varios pisos lleva la planta "1-2"). Cada arista tiene el atributo `relacion`
  (directa, indirecta o negativa; las nulas no son aristas).
- `clave_grafo` = hash Weisfeiler-Lehman de networkx recortado a 12 caracteres.
- Dos claves iguales no bastan: `isomorfos` lo confirma con `nx.is_isomorphic` comparando
  etiquetas de nodos y de aristas.
"""
from __future__ import annotations

import math
from typing import Callable, Iterable

import networkx as nx

from programa_34.m4_variantes.modelos import texto_planta

ATRIBUTO_NODO = "etiqueta"
ATRIBUTO_ARISTA = "relacion"
LARGO_CLAVE = 12


def area_redondeada(area_m2: float, paso_m2: float) -> float:
    """Redondea al múltiplo de `paso_m2` más cercano (la mitad sube; sin banker's rounding)."""
    return round(math.floor(area_m2 / paso_m2 + 0.5 + 1e-9) * paso_m2, 6) + 0.0


def etiqueta(espacio, paso_m2: float) -> str:
    return f"{espacio.tipo}|{area_redondeada(espacio.area_m2, paso_m2)!r}|{texto_planta(espacio.planta)}"


def construir_grafo(espacios: Iterable, relaciones: Iterable, paso_m2: float) -> nx.Graph:
    """`espacios`: objetos con id, tipo, area_m2 y planta. `relaciones`: (id_a, id_b, relacion)."""
    g = nx.Graph()
    for e in espacios:
        g.add_node(e.id, **{ATRIBUTO_NODO: etiqueta(e, paso_m2)})
    for a, b, rel in relaciones:
        if rel == "nula":
            continue
        g.add_edge(a, b, **{ATRIBUTO_ARISTA: rel})
    return g


def clave_grafo(g: nx.Graph) -> str:
    """Hash Weisfeiler-Lehman con las etiquetas de nodos y aristas, recortado a 12 caracteres."""
    return nx.weisfeiler_lehman_graph_hash(g, node_attr=ATRIBUTO_NODO, edge_attr=ATRIBUTO_ARISTA)[:LARGO_CLAVE]


def isomorfos(g1: nx.Graph, g2: nx.Graph) -> bool:
    """Confirmación exacta: mismo grafo salvo renombrar nodos, con las mismas etiquetas."""
    return nx.is_isomorphic(
        g1, g2,
        node_match=lambda a, b: a[ATRIBUTO_NODO] == b[ATRIBUTO_NODO],
        edge_match=lambda a, b: a[ATRIBUTO_ARISTA] == b[ATRIBUTO_ARISTA],
    )


FuncionClave = Callable[[nx.Graph], str]


def topologia(espacios: Iterable, relaciones: Iterable) -> nx.Graph:
    """El grafo sin áreas (etiqueta `tipo|planta`, aristas con su relación): para comparar distribuciones
    (programas casi iguales, diversidad Weisfeiler-Lehman)."""
    g = nx.Graph()
    for e in espacios:
        g.add_node(e.id, **{ATRIBUTO_NODO: f"{e.tipo}|{texto_planta(e.planta)}"})
    g.add_edges_from((a, b, {ATRIBUTO_ARISTA: rel}) for a, b, rel in relaciones if rel != "nula")
    return g


def clave_topologia(espacios, relaciones, fachadas=()) -> str:
    """Hash Weisfeiler-Lehman de la topología (sin áreas) con las fachadas, recortado a 12 caracteres."""
    g = con_fachadas(topologia(espacios, relaciones), fachadas)
    return nx.weisfeiler_lehman_graph_hash(g, node_attr=ATRIBUTO_NODO, edge_attr=ATRIBUTO_ARISTA)[:LARGO_CLAVE]


def con_fachadas(g: nx.Graph, fachadas) -> nx.Graph:
    """El grafo con las fachadas del lote como nodos (`fachada|via`) unidos por `directa` (D2)."""
    h = g.copy()
    for espacio, fachada in fachadas:
        nodo = f"fachada:{fachada}"
        h.add_node(nodo, **{ATRIBUTO_NODO: f"fachada|{fachada}"})
        h.add_edge(espacio, nodo, **{ATRIBUTO_ARISTA: "directa"})
    return h


def grafo_de_programa(programa, paso_m2: float) -> nx.Graph:
    return construir_grafo(programa.espacios, programa.relaciones, paso_m2)
