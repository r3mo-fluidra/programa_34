"""Evaluación de cada grafo candidato con networkx: reglas duras (D8), puntaje (D7) y huella para la diversidad (D6).

Dos lecturas del mismo programa:
- **Grafo de puertas** (`directa`): lo que la planta tiene que dibujar como contacto. Sobre él se miden la
  planaridad por piso (D1: un grafo de adyacencias no planar no se puede dibujar) y los recorridos.
- **Grafo de requisitos ponderado** (`directa` = 1 paso, `indirecta` = 2): `indirecta` significa «cercano»
  (D1), con un recinto de paso de por medio que dibuja el módulo 5. Sobre él se miden la conexidad de cada
  piso y las distancias (afinidad). La escalera une los pisos (sus filas comparten `vertical`).

Las fachadas del lote (implantación, D2) se agregan como un nodo exterior en el piso 1 para la planaridad.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

import networkx as nx

from programa_34.m4_variantes.grafo import topologia

EXTERIOR = "__exterior__"
PASOS = {"directa": 1, "indirecta": 2}   # peso de cada relación positiva; también la distancia que la cumple
_INALCANZABLE = 10**6


@dataclass(frozen=True)
class Evaluacion:
    """Lo que se sabe de un grafo candidato sin su implantación."""

    fallas: tuple                # ((regla, motivo), ...): vacío = cumple
    componentes: tuple           # ((componente, 0 a 1 o None si no se puede medir), ...) sin la implantación
    huella_wl: Counter           # multiconjunto de subárboles Weisfeiler-Lehman (sin áreas)

    @property
    def fallas_dict(self) -> dict:
        return dict(self.fallas)


# --------------------------------------------------------------------------- grafos

def grafo_puertas(espacios, relaciones) -> nx.Graph:
    g = nx.Graph()
    for e in espacios:
        g.add_node(e.id, planta=e.planta)
    g.add_edges_from((a, b) for a, b, rel in relaciones if rel == "directa")
    return g


def grafo_ponderado(espacios, relaciones) -> nx.Graph:
    """Grafo de requisitos con peso: directa 1 paso, indirecta 2 (un recinto de paso de por medio)."""
    g = nx.Graph()
    for e in espacios:
        g.add_node(e.id, planta=e.planta)
    g.add_edges_from((a, b, {"pasos": PASOS[rel]}) for a, b, rel in relaciones if rel in PASOS)
    return g


def _por_piso(g: nx.Graph, piso: int) -> nx.Graph:
    return g.subgraph([n for n, d in g.nodes(data=True) if d.get("planta") == piso])


def _cubren(espacios, tipo: str) -> list:
    return [e.id for e in espacios if tipo in e.tipos_cubiertos]


# --------------------------------------------------------------------------- reglas duras

def _es_habitable(e, catalogo) -> bool:
    return any(catalogo.tipos[t].habitable for t in e.tipos_cubiertos if t in catalogo.tipos)


def fallas_estructurales(espacios, relaciones, catalogo=None) -> dict:
    """Reglas que no dependen de la implantación: planaridad, conexidad y (con catálogo) un habitable por piso.

    La clave lleva el piso (`planaridad piso 2`): que el 03 ya rompa una regla en un piso no tapa que una
    variante la rompa en otro (`fallas_nuevas` compara por clave)."""
    fallas = {}
    puertas = grafo_puertas(espacios, relaciones)
    requisitos = grafo_ponderado(espacios, relaciones)
    for piso in sorted({e.planta for e in espacios}):
        if not nx.check_planarity(_por_piso(puertas, piso))[0]:
            fallas[f"planaridad piso {piso}"] = f"las relaciones directa del piso {piso} no forman un grafo planar"
        sub = _por_piso(requisitos, piso)
        if len(sub) > 1 and not nx.is_connected(sub):
            aislados = sorted(min(c) for c in nx.connected_components(sub))[1:]
            fallas[f"conexidad piso {piso}"] = f"el piso {piso} queda partido (sin relación con {', '.join(aislados)})"
        if catalogo is not None and not any(_es_habitable(e, catalogo) for e in espacios if e.planta == piso):
            fallas[f"piso habitable {piso}"] = f"el piso {piso} queda sin ningún espacio habitable"
    return fallas


def planar_con_fachadas(espacios, relaciones, en_fachada: frozenset) -> bool:
    """El piso 1 sigue siendo planar con un nodo exterior unido a los espacios que dan a una fachada."""
    g = _por_piso(grafo_puertas(espacios, relaciones), 1).copy()
    g.add_edges_from((EXTERIOR, n) for n in en_fachada if n in g)
    return nx.check_planarity(g)[0]


def fallas_de_recorridos(espacios, relaciones, recorridos) -> dict:
    """Cada recorrido obligatorio (de -> a en `max_pasos` o menos por puertas), si los dos tipos están."""
    fallas = {}
    puertas = grafo_puertas(espacios, relaciones)
    for r in recorridos:
        origen, destino = _cubren(espacios, r.de), _cubren(espacios, r.a)
        if not origen or not destino:
            continue
        pasos = _pasos_min(puertas, origen, destino)
        if pasos > r.max_pasos:
            hay = pasos if pasos < _INALCANZABLE else "ningún"
            fallas[f"recorrido {r.de}->{r.a}"] = f"{r.de} -> {r.a} en {hay} paso(s); se exigen {r.max_pasos} o menos"
    return fallas


def _pasos_min(g: nx.Graph, origen: list, destino: list) -> int:
    if set(origen) & set(destino):
        return 0
    largos = nx.multi_source_dijkstra_path_length(g, set(origen))
    return min((largos[d] for d in destino if d in largos), default=_INALCANZABLE)


# --------------------------------------------------------------------------- puntaje

def distancias(espacios, relaciones) -> dict:
    """Pasos entre todo par de espacios en el grafo ponderado (se calcula una vez por grafo)."""
    return dict(nx.all_pairs_dijkstra_path_length(grafo_ponderado(espacios, relaciones), weight="pasos"))


def afinidad(espacios, relaciones, catalogo, largos: dict | None = None) -> float | None:
    """Fracción ponderada (por |valor_relacion|) de las relaciones del catálogo entre espacios distintos que se
    cumplen como distancia en el grafo ponderado: directa a 1 paso, indirecta a 2 o menos, negativa a 2 o más.

    Dentro de un piso, las relaciones del 03 ya están como aristas: lo que mide son las relaciones entre pisos
    (una reubicación las acerca o aleja) y las que una fusión resuelve con un vecino. Los pares internos de una
    fusión (un mismo espacio) no cuentan: fusionar no se premia por sí mismo (H3). None si no hay relaciones.
    """
    largos = largos if largos is not None else distancias(espacios, relaciones)
    cubren: dict = {}
    for e in espacios:
        for t in e.tipos_cubiertos:
            cubren.setdefault(t, []).append(e.id)
    total = cumple = 0.0
    for a, b, rel in catalogo.relaciones_orden:
        peso = abs(catalogo.valor_relacion.get(rel, 0))
        if not peso or a not in cubren or b not in cubren:
            continue
        for u in cubren[a]:
            otros = [v for v in cubren[b] if v != u]
            if not otros:
                continue                                   # par interno de una fusión
            d = min(largos.get(u, {}).get(v, _INALCANZABLE) for v in otros)
            ok = d >= 2 if rel == "negativa" else d <= PASOS.get(rel, 0)
            total += peso
            cumple += peso if ok else 0.0
    return cumple / total if total else None


def privacidad(espacios, relaciones, accesos: tuple) -> float | None:
    """Fracción de los espacios privados sin puerta directa a un espacio social ni al acceso. Un dormitorio
    principal en planta baja que sale del vestíbulo por un pasillo cumple (no se castiga bajarlo).
    `accesos` = tipos que la implantación fija a una fachada (el código no conoce el id del vestíbulo).
    None si no hay espacios privados."""
    privados = [e.id for e in espacios if e.zona == "privado"]
    if not privados:
        return None
    publicos = {e.id for e in espacios if e.zona == "social"} | {i for t in accesos for i in _cubren(espacios, t)}
    puertas = grafo_puertas(espacios, relaciones)
    expuestos = sum(1 for p in privados if set(puertas[p]) & publicos)
    return 1 - expuestos / len(privados)


def banda(espacios, catalogo) -> float | None:
    """Fracción de los espacios (de una unidad, que no ocupan varios pisos) con el área dentro del rango del
    catálogo; un espacio fusionado, contra la suma de los rangos de sus partes. None si no hay ninguno."""
    medidos = dentro = 0
    for e in espacios:
        tipos = [t for t in e.tipos_cubiertos if t in catalogo.tipos]
        if e.unidades != 1 or e.varios_pisos or not tipos:
            continue
        lo = sum(catalogo.tipos[t].area_min_m2 for t in tipos)
        hi = sum(catalogo.tipos[t].area_max_m2 for t in tipos)
        medidos += 1
        dentro += lo - 0.05 <= e.area_m2 <= hi + 0.05
    return dentro / medidos if medidos else None


def puntaje(componentes: dict, pesos: tuple) -> float:
    """0 a 100: suma ponderada de los componentes medibles, renormalizada sin los que valen None."""
    medibles = [(peso, componentes[k]) for k, peso in pesos if componentes.get(k) is not None]
    total = sum(p for p, _ in medibles)
    return 100 * sum(p * v for p, v in medibles) / total if total else 0.0


# --------------------------------------------------------------------------- diversidad

def huella_wl(espacios, relaciones, iteraciones: int) -> Counter:
    """Subárboles Weisfeiler-Lehman (etiqueta tipo|planta, sin áreas) de todo el grafo de requisitos."""
    hashes = nx.weisfeiler_lehman_subgraph_hashes(topologia(espacios, relaciones), node_attr="etiqueta",
                                                  edge_attr="relacion", iterations=iteraciones,
                                                  include_initial_labels=True)
    return Counter(h for lista in hashes.values() for h in lista)


def distancia_wl(a: Counter, b: Counter) -> float:
    """1 - Jaccard de multiconjuntos: 0 = mismos subárboles, 1 = nada en común."""
    if len(a) > len(b):
        a, b = b, a
    comun = sum(min(n, b[k]) for k, n in a.items() if k in b)
    union = a.total() + b.total() - comun
    return 1 - comun / union if union else 0.0


# --------------------------------------------------------------------------- todo junto

def evaluar(estado, catalogo) -> Evaluacion:
    """Reglas duras sin implantación, componentes del puntaje y huella WL de un grafo candidato."""
    alt = catalogo.alternativas
    espacios, relaciones = estado.espacios, estado.relaciones
    fallas = fallas_estructurales(espacios, relaciones, catalogo)
    fallas.update(fallas_de_recorridos(espacios, relaciones, alt.recorridos))
    accesos = tuple(t for t, _ in alt.implantacion.fijas)
    componentes = {"afinidad": afinidad(espacios, relaciones, catalogo),
                   "privacidad": privacidad(espacios, relaciones, accesos),
                   "banda": banda(espacios, catalogo)}
    return Evaluacion(tuple(fallas.items()), tuple(componentes.items()),
                      huella_wl(espacios, relaciones, alt.iteraciones_wl))


def fallas_nuevas(ev: Evaluacion, base: Evaluacion) -> dict:
    """Las reglas que el candidato rompe y el programa base cumplía (una regla que el 03 ya rompe no
    descarta sus variantes: se avisa una vez en `advertencias`)."""
    previas = base.fallas_dict
    return {k: v for k, v in ev.fallas if k not in previas}
