"""Núcleo puro del módulo 4: recibe dicts, devuelve dicts. Sin disco, red ni reloj."""
from __future__ import annotations

from dataclasses import dataclass, field

from programa_34.m4_variantes import salida
from programa_34.m4_variantes.candidatos import Candidato, candidatos_de_programa
from programa_34.m4_variantes.grafo import FuncionClave, clave_grafo
from programa_34.m4_variantes.modelos import catalogo_desde_dict, id_variante, programas_viables
from programa_34.m4_variantes.seleccion import deduplicar_candidatos, deduplicar_programas, seleccionar_diversos
from programa_34.m4_variantes.validacion import validar_entradas


@dataclass
class Resultado:
    """Lo que necesita la salida: variantes elegidas por programa y los reportes."""

    elegidas: list = field(default_factory=list)       # [(programa, [Candidato, ...])] en orden de salida
    candidatos: int = 0
    duplicados: list = field(default_factory=list)     # filas de `duplicados`
    descartadas: list = field(default_factory=list)    # filas de `descartadas`


def generar(programas: list, catalogo, clave: FuncionClave = clave_grafo) -> Resultado:
    """Pasos 1 a 4 sobre los programas viables."""
    alt = catalogo.alternativas
    paso = alt.redondeo_area_hash_m2
    conservados, dup_programas = deduplicar_programas(programas, paso, clave)
    res = Resultado(duplicados=list(dup_programas))
    todos: list[Candidato] = []
    for p, g, k in conservados:                     # ya en orden de puntaje descendente (empate: id)
        cands, descartadas = candidatos_de_programa(p, catalogo, paso, clave, base=(g, k))
        todos += cands
        res.descartadas += descartadas
    res.candidatos = len(todos)
    unicos, pares = deduplicar_candidatos(todos)

    por_programa: dict[int, list] = {}
    for c in unicos:                                # conserva el orden canónico dentro de cada programa
        por_programa.setdefault(id(c.programa), []).append(c)
    nombres: dict[int, str] = {}
    for p, _, _ in conservados:
        elegidos = seleccionar_diversos(por_programa.get(id(p), []), alt.n_max)
        for n, c in enumerate(elegidos, start=1):
            nombres[id(c)] = id_variante(p.id, n)
        res.elegidas.append((p, elegidos))
    for c, igual in pares:                          # igual_a_variante: None si el conservado quedó fuera por n_max
        res.duplicados.append({"variante_candidata": c.id, "igual_a": igual.id,
                               "igual_a_variante": nombres.get(id(igual))})
    return res


def generar_variantes(programa_yaml: dict, catalogo: dict, generado: str, entradas: dict,
                      clave: FuncionClave = clave_grafo) -> dict:
    """Variantes de los programas viables de 03_programa.yaml (esquema variantes@1).

    `entradas` = {"programa": {archivo, sha256_12}, "catalogo": {archivo, sha256_12}}; los
    calcula el adaptador, igual que `generado`. `clave` solo se cambia en pruebas (hash simulado).
    """
    validar_entradas(programa_yaml, catalogo, {k: e["archivo"] for k, e in entradas.items()})
    cat = catalogo_desde_dict(catalogo)
    programas = programas_viables(programa_yaml)
    resultado = generar(programas, cat, clave)
    return salida.construir(programa_yaml["perfil"], len(programas), resultado, generado, entradas)
