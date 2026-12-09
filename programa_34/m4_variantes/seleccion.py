"""Deduplicación de programas (paso 1), deduplicación global de candidatos (paso 4) y selección
de máxima diversidad. Los candidatos se arman en `candidatos.py` y todo se orquesta en `motor.py`.

Un duplicado necesita la misma `clave_grafo` y además un grafo isomorfo (confirmación exacta):
una colisión del hash sin isomorfismo no es duplicado.
"""
from __future__ import annotations

import networkx as nx

from programa_34.m4_variantes.candidatos import Candidato
from programa_34.m4_variantes.evaluacion import distancia_wl
from programa_34.m4_variantes.grafo import FuncionClave, clave_grafo, grafo_de_programa, isomorfos, topologia
from programa_34.m4_variantes.modelos import TOL


def deduplicar_programas(programas: list, paso_m2: float, clave: FuncionClave = clave_grafo,
                         tolerancia_pct: float = 0.0) -> tuple[list, list]:
    """Paso 1. Devuelve (conservados, duplicados).

    Se recorren por puntaje descendente (empate: id menor); el primero de cada grupo de iguales se
    conserva y los demás van a `duplicados` como {programa, igual_a}. Con `tolerancia_pct` > 0 también
    son duplicados los casi iguales (D9): misma topología (tipos, pisos y relaciones, sin mirar áreas) y
    útil a menos de ese %; van como {programa, igual_a, casi_igual: true, diferencia_util_pct}.
    `conservados` es una lista de (programa, grafo, clave) en ese mismo orden.
    """
    conservados: list = []
    duplicados: list = []
    por_clave: dict[str, list] = {}
    por_topologia: dict[str, list] = {}
    for p in sorted(programas, key=lambda x: (-x.puntaje, x.id)):
        g = grafo_de_programa(p, paso_m2)
        k = clave(g)
        igual = next((q for q, gq in por_clave.get(k, []) if isomorfos(g, gq)), None)
        if igual is not None:
            duplicados.append({"programa": p.id, "igual_a": igual.id})
            continue
        if tolerancia_pct > 0:
            t = topologia(p.espacios, p.relaciones)
            kt = nx.weisfeiler_lehman_graph_hash(t, node_attr="etiqueta", edge_attr="relacion")
            casi = next((q for q, tq in por_topologia.get(kt, [])
                         if _diferencia_pct(p, q) <= tolerancia_pct and isomorfos(t, tq)), None)
            if casi is not None:
                duplicados.append({"programa": p.id, "igual_a": casi.id, "casi_igual": True,
                                   "diferencia_util_pct": round(_diferencia_pct(p, casi), 1)})
                continue
            por_topologia.setdefault(kt, []).append((p, t))
        por_clave.setdefault(k, []).append((p, g))
        conservados.append((p, g, k))
    return conservados, duplicados


def _diferencia_pct(p, q) -> float:
    mayor = max(p.util_m2, q.util_m2)
    return 100 * abs(p.util_m2 - q.util_m2) / mayor if mayor else 0.0


def deduplicar_candidatos(candidatos: list[Candidato]) -> tuple[list[Candidato], list[tuple]]:
    """Paso 4, global (entre todos los programas) y antes de recortar a n_max (D7b).

    Duplicado = misma clave, misma implantación y grafo isomorfo. Se queda el de menos
    `cambios`, luego el de mayor puntaje del programa, luego el de id de programa menor.
    Devuelve (únicos en el orden recibido, [(duplicado, conservado), ...]).
    """
    prioridad = sorted(candidatos, key=lambda c: (len(c.cambios), -c.programa.puntaje, c.programa.id, c.orden))
    grupos: dict[tuple, list[Candidato]] = {}
    pares = []
    quitados = set()
    for c in prioridad:
        grupo = grupos.setdefault((c.clave, c.firma_implantacion()), [])
        igual = next((q for q in grupo if isomorfos(c.grafo, q.grafo)), None)
        if igual is not None:
            pares.append((c, igual))
            quitados.add(c.id)
        else:
            grupo.append(c)
    return [c for c in candidatos if c.id not in quitados], pares


def rasgos_distintos(a: Candidato, b: Candidato) -> int:
    """Alternativas en la diferencia simétrica + ejes de implantación con valor distinto."""
    alt = len(set(a.alternativas) ^ set(b.alternativas))
    imp = sum(1 for k in a.implantacion if a.implantacion[k] != b.implantacion.get(k))
    return alt + imp


def distancia(a: Candidato, b: Candidato, peso_rasgos: float = 0.1) -> float:
    """D6: 1 - Jaccard de los subárboles Weisfeiler-Lehman (qué tan distinto es el grafo) + peso × rasgos
    distintos (qué decisiones de diseño cambian, incluida la implantación)."""
    return distancia_wl(a.evaluacion.huella_wl, b.evaluacion.huella_wl) + peso_rasgos * rasgos_distintos(a, b)


def seleccionar_diversos(candidatos: list[Candidato], n_max: int, umbral: float = 0.0,
                         peso_rasgos: float = 0.1, peso_diversidad: float = 0.5) -> list[Candidato]:
    """Selección de calidad con diversidad mínima (D6, D7, D11): relevancia marginal máxima (MMR).

    Se empieza por el programa base (sin cambios, D16) en su implantación de mayor puntaje: la v1 es siempre lo
    que diseñó el módulo 3, como referencia, y la v2 la alternativa (con cambios) de mayor puntaje entre las que
    superan el umbral; si el base no tiene candidatos, se empieza por el de mayor puntaje. Desde ahí, en cada
    paso solo pueden entrar los candidatos a distancia
    >= `umbral` de todos los elegidos; entre ellos gana el mayor
    `(1 - peso_diversidad) × puntaje/100 + peso_diversidad × distancia mínima a los elegidos`
    (empates: mayor puntaje, luego el primero en orden canónico).
    Se para al llegar a `n_max` o cuando ninguno supera el umbral: un programa puede recibir menos.
    """
    if not candidatos or n_max <= 0:
        return []
    resto = sorted(candidatos, key=lambda c: (-round(c.puntaje, 6), c.orden))
    elegidos = [resto.pop(next((i for i, c in enumerate(resto) if not c.alternativas), 0))]
    sel = _Seleccion(resto, elegidos, umbral, peso_rasgos)
    if not elegidos[0].alternativas and len(elegidos) < n_max:          # tras el base, la mejor alternativa (D16)
        sel.agregar(sel.mejor(lambda c, dm: c.puntaje / 100, solo_con_cambios=True))
    while sel.resto and len(elegidos) < n_max:                         # MMR
        if not sel.agregar(sel.mejor(lambda c, dm: (1 - peso_diversidad) * c.puntaje / 100 + peso_diversidad * dm)):
            break
    return elegidos


class _Seleccion:
    """Estado de la selección: candidatos que quedan, elegidos y distancia mínima de cada uno a los elegidos."""

    def __init__(self, resto: list, elegidos: list, umbral: float, peso_rasgos: float):
        self.resto, self.elegidos, self.umbral, self.peso_rasgos = resto, elegidos, umbral, peso_rasgos
        self._wl: dict = {}   # (grafo, grafo) -> distancia WL: un grafo comparte evaluación entre sus implantaciones
        self.dmin = {c.id: self._d(c, elegidos[0]) for c in resto}

    def _d(self, c: Candidato, e: Candidato) -> float:
        par = (c.programa.id, c.alternativas, e.programa.id, e.alternativas)
        if par not in self._wl:
            self._wl[par] = distancia_wl(c.evaluacion.huella_wl, e.evaluacion.huella_wl)
        return self._wl[par] + self.peso_rasgos * rasgos_distintos(c, e)

    def _elegible(self, c: Candidato) -> bool:
        return self.dmin[c.id] >= self.umbral - TOL and self.dmin[c.id] > TOL

    def mejor(self, valor, solo_con_cambios: bool = False) -> Candidato | None:
        """El elegible de mayor `valor(c, distancia mínima)` (empates: mayor puntaje, luego orden canónico).
        Con `solo_con_cambios`, entre los que llevan alternativas; si no hay ninguno, entre todos."""
        elegibles = [c for c in self.resto if self._elegible(c)]
        if solo_con_cambios:
            elegibles = [c for c in elegibles if c.alternativas] or elegibles
        return max(elegibles, key=lambda c: (round(valor(c, self.dmin[c.id]), 6), round(c.puntaje, 6), -c.orden),
                   default=None)

    def agregar(self, c: Candidato | None) -> bool:
        if c is None:
            return False
        self.elegidos.append(c)
        self.resto.remove(c)
        for x in self.resto:
            self.dmin[x.id] = min(self.dmin[x.id], self._d(x, c))
        return True
