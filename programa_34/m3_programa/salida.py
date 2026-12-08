"""Serialización de los casos al esquema `esquemas.PROGRAMA` (dicts ordenados y redondeados).

Todos los espacios tienen la misma forma: `planta` es siempre un piso. Lo que ocupa varios pisos (la escalera)
sale como una fila por piso, unidas por el mismo `vertical`. Lo que se agrupa (`agrupar` en el catálogo, p. ej.
el garaje) sale como una sola fila con `unidades` > 1.

Relaciones: se escriben entre espacios del mismo piso; entre pisos solo se unen las filas de un mismo
`vertical` (directa). Así lo que está en otro piso no se lee como vecino.
"""
from __future__ import annotations

from itertools import combinations

from programa_34.comun import esquemas
from programa_34.comun.meta import construir_meta
from programa_34.comun.numeros import r1 as _r1
from programa_34.comun.numeros import r3 as _r3
from programa_34.comun.yaml_io import volcar

ESQUEMA = esquemas.PROGRAMA
MODULO = 3
COMENTARIO = ("Salida del módulo 3. No editar a mano: editar 00_brief.yaml o "
              "datos/perfiles/<perfil>/*.yaml y volver a correr.")


def _lado_min(e, area: float, unidades: int) -> float:
    """Lado mínimo de la fila. Agrupado: rectángulo de las unidades lado a lado (ancho = lado × unidades,
    fondo = área / ancho); su lado mínimo es el menor de los dos."""
    if unidades == 1:
        return e.lado_min_m
    ancho = e.lado_min_m * unidades
    return _r1(min(ancho, area / ancho))


def _fila(e, iid: str, tipo: str, area: float, piso: int, vertical: str | None, unidades: int) -> dict:
    return {"id": iid, "tipo": tipo, "zona": e.zona, "area_m2": _r1(area), "planta": piso, "vertical": vertical,
            "unidades": unidades, "lado_min_m": _lado_min(e, area, unidades), "paso": e.paso,
            "computa_util": e.computa_util, "cuenta_como": e.cuenta_como}


def _filas_de(e, t: str, cantidad: int, area: float, piso) -> list[dict]:
    """Filas de un tipo: una por unidad (o una sola si se agrupa) y, si ocupa varios pisos, una por piso."""
    unidades = [(f"{t}_1", cantidad)] if e.agrupar else [(f"{t}_{n}", 1) for n in range(1, cantidad + 1)]
    filas = []
    for iid, k in unidades:
        if isinstance(piso, tuple):
            filas += [_fila(e, f"{iid}_p{i}", t, area, i, iid, k) for i in piso]
        else:
            filas.append(_fila(e, iid, t, area * k, piso, None, k))
    return filas


def _relaciones(catalogo, filas: list[dict]) -> list:
    relaciones = []
    for a, b in combinations(filas, 2):
        if a["vertical"] is not None and a["vertical"] == b["vertical"]:
            relaciones.append([a["id"], b["id"], "directa"])
            continue
        if a["planta"] != b["planta"] or a["tipo"] == b["tipo"]:
            continue
        rel = catalogo.relacion(a["tipo"], b["tipo"])
        if rel != "nula":
            relaciones.append([a["id"], b["id"], rel])
    return relaciones


def _espacios_y_relaciones(catalogo, caso) -> tuple[list, list]:
    filas = []
    for t, p in caso.piezas.items():
        filas += _filas_de(catalogo.espacios[t], t, p.cantidad, caso.area_m2[t], caso.piso_de[t])
    return filas, _relaciones(catalogo, filas)


def programa(catalogo, caso) -> dict:
    d = {
        "id": f"{caso.brief}-p{caso.pisos}-{caso.nivel}",
        "brief": caso.brief,
        "pisos": caso.pisos,
        "nivel": caso.nivel,
        "viable": caso.viable,
        "motivo": caso.motivo,
        "metodo_seleccion": caso.metodo_seleccion,
        "opcionales_elegidos": list(caso.opcionales_elegidos),
        "puntaje": _r3(caso.puntaje),
        "factor_util": _r3(caso.factor_util) if caso.factor_util else None,
        "fraccion_reparto": _r3(caso.fraccion_reparto),
        "banda_util_m2": {k: _r1(v) for k, v in caso.banda_util_m2.items()},
        "tope_util_m2": _r1(caso.tope_util_m2),
        "util_m2": _r1(caso.util_m2),
        "no_util_m2": _r1(caso.no_util_m2),
        "construida_m2": _r1(caso.construida_m2),
        "computable_m2": _r1(caso.computable_m2),
        "alcance_banda_pct": None,
        "plantas": {i: {k: _r1(v) for k, v in pl.items()} for i, pl in caso.plantas.items()},
        "espacios": [],
        "relaciones": [],
        "advertencias": list(caso.advertencias),
    }
    banda_nivel = caso.banda_util_m2.get(caso.nivel)
    if caso.viable and banda_nivel:
        d["alcance_banda_pct"] = _r1(100.0 * caso.util_m2 / banda_nivel)
    if caso.viable:
        d["espacios"], d["relaciones"] = _espacios_y_relaciones(catalogo, caso)
    return d


def construir(catalogo, perfil: str, casos: list, generado: str, entradas: dict) -> dict:
    programas = [programa(catalogo, c) for c in casos]
    factibilidad = [{"brief": p["brief"], "pisos": p["pisos"], "nivel": p["nivel"], "viable": p["viable"],
                     "util_m2": p["util_m2"], "construida_m2": p["construida_m2"], "motivo": p["motivo"]}
                    for p in programas]
    return {
        "meta": construir_meta(ESQUEMA, MODULO, generado, entradas),
        "perfil": perfil,
        "factibilidad": factibilidad,
        "programas": programas,
    }


def a_yaml(programa_dict: dict) -> str:
    return volcar(programa_dict, COMENTARIO)
