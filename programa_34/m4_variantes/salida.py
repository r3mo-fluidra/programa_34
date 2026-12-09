"""Serialización al esquema `esquemas.VARIANTES` (dicts ordenados y redondeados)."""
from __future__ import annotations

from programa_34.comun import esquemas
from programa_34.comun.meta import construir_meta
from programa_34.comun.numeros import r1
from programa_34.comun.numeros import r3 as _r3
from programa_34.comun.yaml_io import volcar
from programa_34.m4_variantes.grafo import clave_topologia
from programa_34.m4_variantes.modelos import espacio_a_dict

ESQUEMA = esquemas.VARIANTES
MODULO = 4
COMENTARIO = ("Salida del módulo 4. No editar a mano: editar 03_programa.yaml o "
              "datos/perfiles/<perfil>/alternativas.yaml y volver a correr.")


def _r3o(v):
    return _r3(v) if v is not None else None


def resumen_pisos(espacios, factor_util: float) -> dict:
    """D19: por piso, útil, no útil, muros y circulación (útil / factor_util - útil, con el factor del 03) y
    construida: el presupuesto con el que el módulo 5 dibuja cada planta."""
    util: dict = {}
    no_util: dict = {}
    for x in espacios:
        destino = util if x.computa_util else no_util
        destino[x.planta] = destino.get(x.planta, 0.0) + x.area_m2
    salida = {}
    for piso in sorted(set(util) | set(no_util)):
        u, n = util.get(piso, 0.0), no_util.get(piso, 0.0)
        salida[piso] = {"util_m2": r1(u), "no_util_m2": r1(n), "muros_y_circulacion_m2": r1(u / factor_util - u),
                        "construida_m2": r1(u / factor_util + n)}
    return salida


def apilar(espacios, humedos: tuple) -> list:
    """D19: para cada espacio húmedo de un piso alto, los húmedos del piso de abajo que pueden ir debajo (montante
    compartido). Un fusionado es húmedo si cubre un tipo húmedo (el great room, por su cocina)."""
    def humedo(x) -> bool:
        return any(t in humedos for t in x.tipos_cubiertos)
    filas = []
    for x in espacios:
        if x.planta > 1 and not x.varios_pisos and humedo(x):
            abajo = [y.id for y in espacios if y.planta == x.planta - 1 and not y.varios_pisos and humedo(y)]
            filas.append({"arriba": x.id, "abajo": abajo})
    return filas


def variante(e, humedos: tuple = ()) -> dict:
    """Fila de `variantes` para la variante elegida `e` (motor.Elegida).

    Es autocontenida: `espacios` y `relaciones` ya traen aplicados los `cambios` (el módulo 5 no necesita
    alternativas.yaml); `cambios` queda como traza de qué se hizo sobre el programa del 03. `fachadas` une
    espacios con las fachadas del lote (la implantación ya resuelta; todos del piso 1 salvo el que une un eje de un
    piso alto, como el dormitorio principal). `pisos` y `apilar` son el presupuesto por planta y los montantes
    húmedos posibles (D19). `clave_grafo` incluye las
    fachadas; `clave_topologia` no mira áreas (sí fachadas): variantes de programas distintos con la misma
    clave_topologia tienen la misma distribución a otra escala (el módulo 5 puede resolverla una vez).
    """
    c = e.candidato
    gv = c.grafo_variante
    return {
        "id": e.id,
        "programa": c.programa.id,
        "clave_grafo": e.clave,
        "clave_topologia": clave_topologia(gv.estado.espacios, gv.estado.relaciones, c.fachadas),
        "puntaje_programa": _r3(c.programa.puntaje),
        "evaluacion": {"puntaje": _r3(c.puntaje), **{k: _r3o(v) for k, v in c.componentes.items()}},
        "cambios": [dict(x) for x in gv.cambios],
        "implantacion": dict(c.implantacion),
        "fachadas": [list(x) for x in c.fachadas],
        "pisos": resumen_pisos(gv.estado.espacios, c.programa.factor_util),
        "apilar": apilar(gv.estado.espacios, humedos),
        "espacios": [espacio_a_dict(x) for x in gv.estado.espacios],
        "relaciones": [list(r) for r in gv.estado.relaciones],
    }


def construir(perfil: str, programas: int, resultado, generado: str, entradas: dict,
              advertencias: list | None = None, humedos: tuple = ()) -> dict:
    variantes = [variante(e, humedos) for _, elegidas in resultado.elegidas for e in elegidas]
    return {
        "meta": construir_meta(ESQUEMA, MODULO, generado, entradas),
        "perfil": perfil,
        "resumen": {"programas": programas, "candidatos": resultado.candidatos, "variantes": len(variantes),
                    "duplicados": len(resultado.duplicados), "descartadas": len(resultado.descartadas)},
        "advertencias": list(advertencias or []),
        "variantes": variantes,
        "duplicados": [dict(x) for x in resultado.duplicados],
        "descartadas": [dict(x) for x in resultado.descartadas],
    }


def a_yaml(variantes_dict: dict) -> str:
    return volcar(variantes_dict, COMENTARIO)
