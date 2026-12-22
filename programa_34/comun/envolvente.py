"""02_envolvente.yaml (`envolvente@1`): nombre y validación, comunes a los módulos 3 y 4.

El módulo 3 usa toda la envolvente; el módulo 4 solo su `ancho_util_m` (limita la implantación). Los dos
validan igual para que un 02 aceptado por uno no lo rechace el otro.
"""
from __future__ import annotations

import math

from programa_34.comun import esquemas
from programa_34.comun.errores import Colector, Falla
from programa_34.comun.validacion import es_entero as _ent
from programa_34.comun.validacion import es_numero as _es_numero
from programa_34.comun.validacion import validar_esquema

NOMBRE = "02_envolvente.yaml"


def validar_envolvente(d, archivo: str) -> list[Falla]:
    c = Colector(archivo)
    if not isinstance(d, dict):
        c.falla("(raíz)", "un mapa YAML")
        return c.fallas
    validar_esquema(c, d, esquemas.ENVOLVENTE)
    if not isinstance(d.get("edificable"), bool):
        c.falla("edificable", "true o false", d.get("edificable"))
    for campo in ("huella_max_m2", "area_construible_m2", "ancho_util_m"):
        if not (_num(d.get(campo)) and d.get(campo) >= 0):
            c.falla(campo, "número >= 0", d.get(campo))
    if "area_lote_m2" in d and not (_num(d["area_lote_m2"]) and d["area_lote_m2"] > 0):
        c.falla("area_lote_m2", "número > 0", d["area_lote_m2"])
    if not (_ent(d.get("pisos_max")) and d.get("pisos_max") >= 1):
        c.falla("pisos_max", "entero >= 1", d.get("pisos_max"))
    ppp = d.get("poligonos_por_piso_m")
    if ppp is not None and not isinstance(ppp, dict):
        c.falla("poligonos_por_piso_m", "mapa {piso: [[x, y], ...]}", ppp)
    elif ppp:
        for k, pol in ppp.items():
            if not _poligono_ok(pol):
                c.falla(f"poligonos_por_piso_m.{k}", "lista de al menos 3 puntos [x, y]", pol)
    pe = d.get("poligono_edificable_m")
    if pe is not None and not _poligono_ok(pe):
        c.falla("poligono_edificable_m", "lista de al menos 3 puntos [x, y]", pe)
    rc = d.get("reglas_computo") or {}
    if not isinstance(rc, dict):
        c.falla("reglas_computo", "un mapa", rc)
        rc = {}
    for campo in ("parqueadero_cuenta_ic", "escalera_cuenta_ic"):
        if campo in rc and not isinstance(rc[campo], bool):
            c.falla(f"reglas_computo.{campo}", "true o false", rc[campo])
    fr = d.get("frente")       # opcional (02 anteriores a la ronda 2)
    if fr is not None and not (isinstance(fr, dict) and isinstance(fr.get("lado"), str)
                               and isinstance(fr.get("normal"), list) and len(fr["normal"]) == 2
                               and all(_num(x) for x in fr["normal"])
                               and (fr.get("borde_m") is None or isinstance(fr["borde_m"], list)
                                    and len(fr["borde_m"]) == 2 and all(_punto(p) for p in fr["borde_m"]))):
        c.falla("frente", "{lado, normal: [x, y], borde_m: [[x, y], [x, y]] o null}", fr)
    ex = d.get("exigencias") or {}
    if not isinstance(ex, dict):
        c.falla("exigencias", "un mapa", ex)
        ex = {}
    if "parqueaderos_min" in ex and not (_ent(ex["parqueaderos_min"]) and ex["parqueaderos_min"] >= 0):
        c.falla("exigencias.parqueaderos_min", "entero >= 0", ex["parqueaderos_min"])
    return c.fallas


def _num(v) -> bool:
    """Número finito (un .inf o .nan del YAML no pasa)."""
    return _es_numero(v) and math.isfinite(v)


def _punto(p) -> bool:
    return isinstance(p, list) and len(p) == 2 and all(_num(x) for x in p)


def _poligono_ok(pol) -> bool:
    return isinstance(pol, list) and len(pol) >= 3 and all(_punto(p) for p in pol)
