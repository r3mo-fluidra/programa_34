"""Deduplicación de programas (paso 1), deduplicación global de candidatos (paso 4) y selección
de máxima diversidad. Los candidatos se arman en `candidatos.py` y todo se orquesta en `motor.py`.

Un duplicado necesita la misma `clave_grafo` y además un grafo isomorfo (confirmación exacta):
una colisión del hash sin isomorfismo no es duplicado.
"""
from __future__ import annotations

from programa_34.m4_variantes.candidatos import Candidato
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
            quitados.add(id(c))
        else:
            grupo.append(c)
    return [c for c in candidatos if id(c) not in quitados], pares


def distancia(a: Candidato, b: Candidato) -> int:
    """Alternativas en la diferencia simétrica + parámetros de implantación distintos."""
    alt = len(set(a.alternativas) ^ set(b.alternativas))
    imp = sum(1 for k in a.implantacion if a.implantacion[k] != b.implantacion.get(k))
    return alt + imp


def seleccionar_diversos(candidatos: list[Candidato], n_max: int) -> list[Candidato]:
    """Selección voraz de máxima diversidad (farthest-point) sobre los candidatos de un programa.

    `candidatos` llega en orden canónico. Se empieza por el primero (el base con su primera
    implantación, si sobrevivió a la deduplicación). En cada paso se elige, en este orden:
    1. un candidato de un grafo que todavía no está elegido (para que estén todos los grafos
       si caben: el voraz puro con desempate canónico deja fuera alguno en el ejemplo);
    2. la mayor distancia mínima a los ya elegidos;
    3. la mayor suma de distancias a los ya elegidos;
    4. el primero en orden canónico.
    """
    if not candidatos or n_max <= 0:
        return []
    elegidos = [candidatos[0]]
    grafos_elegidos = {candidatos[0].alternativas}
    resto = list(candidatos[1:])
    while resto and len(elegidos) < n_max:
        def criterio(c: Candidato):
            ds = [distancia(c, e) for e in elegidos]
            return (c.alternativas not in grafos_elegidos, min(ds), sum(ds), -c.orden)
        mejor = max(resto, key=criterio)
        elegidos.append(mejor)
        grafos_elegidos.add(mejor.alternativas)
        resto.remove(mejor)
    return elegidos
