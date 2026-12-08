"""Serialización al esquema `esquemas.VARIANTES` (dicts ordenados y redondeados)."""
from __future__ import annotations

from programa_34.comun import esquemas
from programa_34.comun.meta import construir_meta
from programa_34.comun.numeros import r3 as _r3
from programa_34.comun.yaml_io import volcar
from programa_34.m4_variantes.modelos import espacio_a_dict, id_variante

ESQUEMA = esquemas.VARIANTES
MODULO = 4
COMENTARIO = ("Salida del módulo 4. No editar a mano: editar 03_programa.yaml o "
              "datos/perfiles/<perfil>/alternativas.yaml y volver a correr.")


def variante(c, n: int) -> dict:
    """Fila de `variantes` para el candidato `c`, elegido en el lugar `n` de su programa.

    Es autocontenida: `espacios` y `relaciones` ya traen aplicados los `cambios` (el módulo 5 no necesita
    alternativas.yaml); `cambios` queda como traza de qué se hizo sobre el programa del 03.
    """
    gv = c.grafo_variante
    return {
        "id": id_variante(c.programa.id, n),
        "programa": c.programa.id,
        "clave_grafo": c.clave,
        "puntaje_programa": _r3(c.programa.puntaje),
        "cambios": [dict(x) for x in gv.cambios],
        "implantacion": dict(c.implantacion),
        "rasgos": {"apertura_social": gv.fusiones, "intercambios": gv.intercambios},
        "espacios": [espacio_a_dict(e) for e in gv.estado.espacios],
        "relaciones": [list(r) for r in gv.estado.relaciones],
    }


def construir(perfil: str, programas: int, resultado, generado: str, entradas: dict,
              advertencias: list | None = None) -> dict:
    variantes = [variante(c, n) for _, elegidos in resultado.elegidas
                 for n, c in enumerate(elegidos, start=1)]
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
