"""Candidatos de un programa (pasos 2 y 3): cada grafo candidato × cada implantación."""
from __future__ import annotations

from dataclasses import dataclass

from programa_34.m4_variantes.alternativas import grafos_de_programa
from programa_34.m4_variantes.grafo import FuncionClave, clave_grafo, construir_grafo
from programa_34.m4_variantes.implantacion import combinaciones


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


def candidatos_de_programa(programa, catalogo, paso_m2: float, clave: FuncionClave = clave_grafo,
                           base: tuple | None = None) -> tuple[list[Candidato], list[dict]]:
    """Grafos × implantaciones en orden canónico, y las `descartadas` del programa.

    `base` = (grafo, clave) del programa sin cambios, si ya se calcularon (paso 1): se reutilizan.
    """
    grafos, descartadas = grafos_de_programa(programa, catalogo)
    implantaciones = combinaciones(programa, catalogo)
    candidatos = []
    for gv in grafos:
        if base is not None and not gv.alternativas:
            g, k = base
        else:
            g = construir_grafo(gv.estado.espacios, gv.estado.relaciones, paso_m2)
            k = clave(g)
        for imp in implantaciones:
            candidatos.append(Candidato(programa, len(candidatos), gv, dict(imp), g, k))
    return candidatos, descartadas
