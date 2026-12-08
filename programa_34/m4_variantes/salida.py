"""Serialización al esquema `esquemas.VARIANTES` (dicts ordenados y redondeados)."""
from __future__ import annotations

from programa_34.comun import esquemas
from programa_34.comun.meta import construir_meta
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


def variante(e) -> dict:
    """Fila de `variantes` para la variante elegida `e` (motor.Elegida).

    Es autocontenida: `espacios` y `relaciones` ya traen aplicados los `cambios` (el módulo 5 no necesita
    alternativas.yaml); `cambios` queda como traza de qué se hizo sobre el programa del 03. `fachadas` une
    espacios del piso 1 con las fachadas del lote (la implantación ya resuelta). `clave_grafo` incluye las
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
        "espacios": [espacio_a_dict(x) for x in gv.estado.espacios],
        "relaciones": [list(r) for r in gv.estado.relaciones],
    }


def construir(perfil: str, programas: int, resultado, generado: str, entradas: dict,
              advertencias: list | None = None) -> dict:
    variantes = [variante(e) for _, elegidas in resultado.elegidas for e in elegidas]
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
