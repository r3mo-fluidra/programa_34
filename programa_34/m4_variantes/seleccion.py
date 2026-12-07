"""Deduplicación de programas (paso 1), candidatos (pasos 2-3), deduplicación global (paso 4)
y selección de máxima diversidad.

Un duplicado necesita la misma `clave_grafo` y además un grafo isomorfo (confirmación exacta):
una colisión del hash sin isomorfismo no es duplicado.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from programa_34.m4_variantes.alternativas import grafos_de_programa
from programa_34.m4_variantes.grafo import (FuncionClave, clave_grafo, construir_grafo, grafo_de_programa,
                                            isomorfos)
from programa_34.m4_variantes.implantacion import combinaciones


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


# --------------------------------------------------------------------------- candidatos (pasos 2-4)

@dataclass(frozen=True)
class Candidato:
    """Un grafo candidato de un programa combinado con una implantación."""

    programa: object           # modelos.Programa
    orden: int                 # posición en el orden canónico del programa (0 = base + 1.ª implantación)
    grafo_variante: object     # alternativas.GrafoVariante
    implantacion: dict
    grafo: object              # networkx.Graph (compartido por todas las implantaciones del grafo)
    clave: str

    @property
    def id(self) -> str:
        return f"{self.programa.id}-c{self.orden + 1}"

    @property
    def alternativas(self) -> tuple:
        return self.grafo_variante.alternativas

    @property
    def cambios(self) -> tuple:
        return self.grafo_variante.cambios

    def firma_implantacion(self) -> tuple:
        return tuple(self.implantacion.items())


def candidatos_de_programa(programa, catalogo, paso_m2: float,
                           clave: FuncionClave = clave_grafo) -> tuple[list[Candidato], list[dict]]:
    """Grafos × implantaciones en orden canónico, y las `descartadas` del programa."""
    grafos, descartadas = grafos_de_programa(programa, catalogo)
    implantaciones = combinaciones(programa, catalogo)
    candidatos = []
    for gv in grafos:
        g = construir_grafo(gv.estado.espacios, gv.estado.relaciones, paso_m2)
        k = clave(g)
        for imp in implantaciones:
            candidatos.append(Candidato(programa, len(candidatos), gv, dict(imp), g, k))
    return candidatos, descartadas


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


@dataclass
class Resultado:
    """Lo que necesita la salida: variantes elegidas por programa y los reportes."""

    elegidas: list = field(default_factory=list)       # [(programa, [Candidato, ...])] en orden de salida
    candidatos: int = 0
    duplicados: list = field(default_factory=list)     # filas de `duplicados`
    descartadas: list = field(default_factory=list)    # filas de `descartadas`


def id_variante(programa_id: str, n: int) -> str:
    return f"{programa_id}-v{n}"


def generar(programas: list, catalogo, clave: FuncionClave = clave_grafo) -> Resultado:
    """Pasos 1 a 4 sobre los programas viables."""
    alt = catalogo.alternativas
    paso = alt.redondeo_area_hash_m2
    conservados, dup_programas = deduplicar_programas(programas, paso, clave)
    res = Resultado(duplicados=list(dup_programas))
    todos: list[Candidato] = []
    for p, _, _ in conservados:                     # ya en orden de puntaje descendente (empate: id)
        cands, descartadas = candidatos_de_programa(p, catalogo, paso, clave)
        todos += cands
        res.descartadas += descartadas
    res.candidatos = len(todos)
    unicos, pares = deduplicar_candidatos(todos)

    nombres: dict[int, str] = {}
    for p, _, _ in conservados:
        propios = [c for c in unicos if c.programa is p]
        elegidos = seleccionar_diversos(propios, alt.n_max)
        for n, c in enumerate(elegidos, start=1):
            nombres[id(c)] = id_variante(p.id, n)
        res.elegidas.append((p, elegidos))
    for c, igual in pares:
        res.duplicados.append({"variante_candidata": c.id, "igual_a": nombres.get(id(igual), igual.id)})
    return res
