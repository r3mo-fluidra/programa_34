"""Deduplicación de programas (paso 1) y de candidatos (paso 4), y selección de máxima diversidad.

Un duplicado necesita la misma `clave_grafo` y además un grafo isomorfo (confirmación exacta):
una colisión del hash sin isomorfismo no es duplicado.
"""
from __future__ import annotations

from programa_34.m4_variantes.grafo import FuncionClave, clave_grafo, grafo_de_programa, isomorfos


def deduplicar_programas(programas: list, paso_m2: float,
                         clave: FuncionClave = clave_grafo) -> tuple[list, list]:
    """Paso 1. Devuelve (conservados, duplicados).

    Se recorren por puntaje descendente (empate: id menor); el primero de cada grupo de
    iguales se conserva y los demás van a `duplicados` como {programa, igual_a}.
    `conservados` es una lista de (programa, grafo, clave) en ese mismo orden.
    """
    conservados: list = []
    duplicados: list = []
    por_clave: dict[str, list] = {}
    for p in sorted(programas, key=lambda x: (-x.puntaje, x.id)):
        g = grafo_de_programa(p, paso_m2)
        k = clave(g)
        igual = next((q for q, gq in por_clave.get(k, []) if isomorfos(g, gq)), None)
        if igual is not None:
            duplicados.append({"programa": p.id, "igual_a": igual.id})
            continue
        por_clave.setdefault(k, []).append((p, g))
        conservados.append((p, g, k))
    return conservados, duplicados
