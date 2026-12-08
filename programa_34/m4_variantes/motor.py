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
    grafos: dict = field(default_factory=dict)         # id de programa -> grafos distintos entre sus candidatos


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
        cands = por_programa.get(id(p), [])
        res.grafos[p.id] = len({c.alternativas for c in cands})
        elegidos = seleccionar_diversos(cands, alt.n_max)
        for n, c in enumerate(elegidos, start=1):
            nombres[id(c)] = id_variante(p.id, n)
        res.elegidas.append((p, elegidos))
    for c, igual in pares:                          # igual_a_variante: None si el conservado quedó fuera por n_max
        res.duplicados.append({"variante_candidata": c.id, "igual_a": igual.id,
                               "igual_a_variante": nombres.get(id(igual))})
    return res


def generar_variantes(programa_yaml: dict, catalogo: dict, alternativas: dict, generado: str, entradas: dict,
                      clave: FuncionClave = clave_grafo, aceptar_desactualizado: bool = False) -> dict:
    """Variantes de los programas viables de 03_programa.yaml (esquema `esquemas.VARIANTES`).

    `entradas` = {"programa" | "catalogo" | "alternativas": {archivo, sha256_12}}; los calcula el
    adaptador, igual que `generado`. `clave` solo se cambia en pruebas (hash simulado).
    Si el 03 se generó con otro catálogo, ErrorValidacion; con `aceptar_desactualizado`, una advertencia.
    """
    advertencias = validar_entradas(programa_yaml, catalogo, alternativas,
                                    {k: e["archivo"] for k, e in entradas.items()}, entradas, aceptar_desactualizado)
    cat = catalogo_desde_dict(catalogo, alternativas)
    programas = programas_viables(programa_yaml)
    if not programas:
        advertencias.append(sin_viables(programa_yaml))
    resultado = generar(programas, cat, clave)
    advertencias += sin_variedad(resultado)
    return salida.construir(programa_yaml["perfil"], len(programas), resultado, generado, entradas, advertencias)


def sin_variedad(resultado: Resultado) -> list[str]:
    """Una advertencia por programa sin otro grafo que el base entre sus candidatos (ninguna alternativa le
    aplica). Se cuenta antes de recortar a `n_max`: con n_max 1 un programa puede tener variedad sin mostrarla."""
    return [f"{p.id} sin variedad: solo el grafo base (ninguna alternativa de alternativas.yaml le aplica)"
            for p, _ in resultado.elegidas if resultado.grafos.get(p.id, 0) < 2]


def sin_viables(programa_yaml: dict, max_motivos: int = 5) -> str:
    """Advertencia de un 03 sin programas viables, con los motivos que da su `factibilidad`."""
    filas = programa_yaml.get("factibilidad") if isinstance(programa_yaml.get("factibilidad"), list) else []
    motivos = list(dict.fromkeys(f["motivo"] for f in filas if isinstance(f, dict) and isinstance(f.get("motivo"), str)))
    if not motivos:
        return "03 sin programas viables: no hay variantes que generar"
    resto = f" (y {len(motivos) - max_motivos} más)" if len(motivos) > max_motivos else ""
    return f"03 sin programas viables: {'; '.join(motivos[:max_motivos])}{resto}"
