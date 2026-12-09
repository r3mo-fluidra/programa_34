"""Candidatos de un programa (pasos 2 a 4): cada grafo válido × cada implantación que cabe y es planar.

Cada grafo se evalúa una vez (`evaluacion.evaluar`): si rompe una regla dura que el programa base cumplía
(planaridad, conexidad, piso habitable, recorridos), va a `descartadas`. La implantación agrega las fachadas
como nodos (D2): la planaridad del piso 1 con el exterior se revisa por cada conjunto distinto de espacios en
fachada, y solo descarta si el programa base tiene alguna implantación planar.
"""
from __future__ import annotations

from dataclasses import dataclass

import networkx as nx

from programa_34.m4_variantes.alternativas import GrafoVariante, grafos_de_programa
from programa_34.m4_variantes.alternativas.estado import fila_descartada
from programa_34.m4_variantes.evaluacion import (Evaluacion, evaluar, fallas_nuevas, planar_con_fachadas,
                                                 puntaje, referencia_social)
from programa_34.m4_variantes.grafo import FuncionClave, clave_grafo, construir_grafo
from programa_34.m4_variantes.implantacion import Opcion, opciones
from programa_34.m4_variantes.modelos import Catalogo, Programa


@dataclass(frozen=True)
class Candidato:
    """Un grafo candidato de un programa combinado con una implantación."""

    programa: Programa
    orden: int                 # posición en el orden canónico del programa (0 = base + 1.ª implantación)
    grafo_variante: GrafoVariante
    opcion: Opcion             # implantación, fachadas y su preferencia
    evaluacion: Evaluacion     # compartida por todas las implantaciones del grafo
    grafo: nx.Graph            # topología con áreas (compartida por sus implantaciones)
    clave: str                 # clave_grafo de la topología, sin fachadas
    puntaje: float             # 0 a 100, con el término de implantación

    @property
    def id(self) -> str:
        return f"{self.programa.id}-c{self.orden + 1}"

    @property
    def alternativas(self) -> tuple:
        return self.grafo_variante.alternativas

    @property
    def cambios(self) -> tuple:
        return self.grafo_variante.cambios

    @property
    def implantacion(self) -> dict:
        return self.opcion.implantacion

    @property
    def fachadas(self) -> tuple:
        return self.opcion.fachadas

    @property
    def componentes(self) -> dict:
        return {**dict(self.evaluacion.componentes), "implantacion": self.opcion.preferencia}

    def firma_implantacion(self) -> tuple:
        """Fachadas por etiqueta de nodo (no por id): dos programas iguales comparan igual."""
        return tuple(sorted((self.grafo.nodes[i]["etiqueta"], f) for i, f in self.fachadas))


def _explicada_por(alternativas: tuple, nuevas: dict, fallas_solas: dict) -> str | None:
    """La alternativa (sola) que ya explica las reglas que rompe una combinación, o None. Esa combinación no tiene
    fila propia: se cuenta en `combinaciones_omitidas` de la fila de la alternativa (p. ej. toda combinación con
    dorm_principal@planta1 deja el piso 2 muy chico)."""
    if len(alternativas) < 2:
        return None
    return next((a for a in alternativas if a in fallas_solas and set(nuevas) <= fallas_solas[a][0]), None)


def candidatos_de_programa(programa: Programa, catalogo: Catalogo, paso_m2: float, clave: FuncionClave = clave_grafo,
                           base: tuple[nx.Graph, str] | None = None) -> tuple[list[Candidato], list[dict], list[str]]:
    """Grafos válidos × implantaciones válidas en orden canónico, las `descartadas` y las advertencias
    del programa (reglas que el 03 ya rompe, o un programa que se queda sin candidatos).

    `base` = (grafo, clave) del programa sin cambios, si ya se calcularon (paso 1): se reutilizan.
    """
    pesos = catalogo.alternativas.pesos_puntaje
    grafos, descartadas = grafos_de_programa(programa, catalogo)
    inicial = grafos[0].estado
    accesos = tuple(t for t, _ in catalogo.alternativas.implantacion.fijas)
    sociales = referencia_social(inicial.espacios, inicial.relaciones, accesos)   # D17: lo social, medido en el 03
    ev_base = evaluar(inicial, catalogo, sociales)
    advertencias = [f"{programa.id}: el programa base ya rompe {k}: {v}" for k, v in ev_base.fallas]
    opciones_base = opciones(inicial.espacios, catalogo)
    if not opciones_base:
        advertencias.append(f"{programa.id}: ninguna implantación del programa base cabe en el ancho útil del lote")
    exterior_base = any(planar_con_fachadas(inicial.espacios, inicial.relaciones, frozenset(i for i, _ in o.fachadas))
                        for o in opciones_base)
    if opciones_base and not exterior_base:
        advertencias.append(f"{programa.id}: ninguna implantación del programa base es planar con el exterior; "
                            "no se exige a las variantes")
    candidatos = []
    fallas_solas: dict = {}                   # alternativa -> (reglas que rompe aplicada sola, su fila)
    for gv in grafos:
        ev = ev_base if not gv.alternativas else evaluar(gv.estado, catalogo, sociales)
        nuevas = fallas_nuevas(ev, ev_base)
        if nuevas:
            explica = _explicada_por(gv.alternativas, nuevas, fallas_solas)
            if explica is not None:
                fila = fallas_solas[explica][1]
                fila["combinaciones_omitidas"] = fila.get("combinaciones_omitidas", 0) + 1
                continue
            fila = fila_descartada(programa, gv.alternativas, "; ".join(nuevas.values()))
            descartadas.append(fila)
            if len(gv.alternativas) == 1:
                fallas_solas[gv.alternativas[0]] = (set(nuevas), fila)
            continue
        if base is not None and not gv.alternativas:
            g, k = base
        else:
            g = construir_grafo(gv.estado.espacios, gv.estado.relaciones, paso_m2)
            k = clave(g)
        planar: dict = {}                     # espacios en fachada -> planar con el exterior (por grafo)
        caben = opciones(gv.estado.espacios, catalogo)
        antes = len(candidatos)
        for op in caben:
            en_fachada = frozenset(i for i, _ in op.fachadas)
            if exterior_base:
                if en_fachada not in planar:
                    planar[en_fachada] = planar_con_fachadas(gv.estado.espacios, gv.estado.relaciones, en_fachada)
                if not planar[en_fachada]:
                    continue
            componentes = {**dict(ev.componentes), "implantacion": op.preferencia}
            candidatos.append(Candidato(programa, len(candidatos), gv, op, ev, g, k, puntaje(componentes, pesos)))
        if gv.alternativas and len(candidatos) == antes and opciones_base:   # el base ya va en `advertencias`
            motivo = ("ninguna implantación es planar con el exterior" if caben
                      else "ninguna implantación cabe en el ancho útil del lote")
            descartadas.append(fila_descartada(programa, gv.alternativas, motivo))
    if not candidatos:
        advertencias.append(f"{programa.id}: ningún grafo ni implantación cumple las reglas; no recibe variantes")
    return candidatos, descartadas, advertencias
