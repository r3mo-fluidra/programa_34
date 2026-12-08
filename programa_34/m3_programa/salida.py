"""Serialización de los casos al esquema programa@3 (dicts ordenados y redondeados)."""
from __future__ import annotations

from itertools import combinations

from programa_34.comun import esquemas
from programa_34.comun.meta import construir_meta
from programa_34.comun.yaml_io import volcar

ESQUEMA = esquemas.PROGRAMA
MODULO = 3
COMENTARIO = ("Salida del módulo 3. No editar a mano: editar 00_brief.yaml o "
              "datos/perfiles/<perfil>/*.yaml y volver a correr.")


def _r1(x):
    # `+ 0.0` convierte -0.0 en 0.0, para que el YAML nunca muestre "-0.0"
    return None if x is None else round(x + 0.0, 1) + 0.0


def _r3(x):
    return None if x is None else round(x, 3) + 0.0


def _espacios_y_relaciones(catalogo, caso) -> tuple[list, list]:
    filas = []
    instancias = []      # (id, tipo)
    for t, p in caso.piezas.items():
        e = catalogo.espacios[t]
        for n in range(1, p.cantidad + 1):
            iid = f"{t}_{n}"
            fila = {"id": iid, "tipo": t, "zona": e.zona}
            piso = caso.piso_de[t]
            if isinstance(piso, tuple):
                fila["area_por_piso_m2"] = _r1(caso.area_m2[t])
                fila["area_m2"] = _r1(caso.area_m2[t] * len(piso))
                fila["planta"] = list(piso)
            else:
                fila["area_m2"] = _r1(caso.area_m2[t])
                fila["planta"] = piso
            fila["lado_min_m"] = e.lado_min_m
            fila["paso"] = e.paso
            fila["computa_util"] = e.computa_util
            fila["cuenta_como"] = e.cuenta_como
            filas.append(fila)
            instancias.append((iid, t))
    relaciones = []
    for (ia, ta), (ib, tb) in combinations(instancias, 2):
        if ta == tb:
            continue
        rel = catalogo.relacion(ta, tb)
        if rel != "nula":
            relaciones.append([ia, ib, rel])
    return filas, relaciones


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
