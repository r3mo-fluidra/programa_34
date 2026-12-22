"""Serialización al esquema `esquemas.PLANTAS` (05_plantas.yaml)."""
from __future__ import annotations

from programa_34.comun import esquemas
from programa_34.comun.meta import construir_meta
from programa_34.comun.yaml_io import volcar

ESQUEMA = esquemas.PLANTAS
MODULO = 5
COMENTARIO = ("Salida del módulo 5. No editar a mano: editar 04_variantes.yaml o "
              "datos/perfiles/<perfil>/distribucion.yaml y volver a correr.")


def planta(variante_id: str, grilla_m: float, p: dict) -> dict:
    """Fila de `plantas` (D-M5-7: una por variante, `<variante>-d1`)."""
    return {
        "id": f"{variante_id}-d1",
        "variante": variante_id,
        "grilla_m": grilla_m,
        "evaluacion": dict(p["evaluacion"]),
        "pisos": {piso: {"huella_m": list(q["huella_m"]), "recintos": [dict(r) for r in q["recintos"]],
                         "circulacion": dict(q["circulacion"]), "sobrante": dict(q["sobrante"]),
                         **({"vacios_m": [list(v) for v in q["vacios_m"]]} if q.get("vacios_m") else {})}
                  for piso, q in sorted(p["pisos"].items())},
        "adyacencias": [list(a) for a in p["adyacencias"]],
        "medido": dict(p["medido"]),
    }


def construir(perfil: str, filas: list, sin_planta: list, generado: str, entradas: dict,
              advertencias: list | None = None) -> dict:
    return {
        "meta": construir_meta(ESQUEMA, MODULO, generado, entradas),
        "perfil": perfil,
        "resumen": {"variantes": len(filas) + len(sin_planta), "plantas": len(filas), "sin_planta": len(sin_planta)},
        "advertencias": list(advertencias or []),
        "plantas": filas,
        "sin_planta": sin_planta,
    }


def a_yaml(plantas: dict) -> str:
    return volcar(plantas, COMENTARIO)
