"""datos/normativa/<nombre>.yaml (`normativa@1`): ruta y único validador, común a los módulos 1, 2 y 6.

El módulo 1 la lee por `arboles.margen_raiz_m` y la registra en su `meta`; el módulo 2 usa todo lo demás. Validar
todo en los dos evita que una normativa que el 1 aceptó rompa recién al correr el 2.
"""
from __future__ import annotations

import math

from programa_34.comun import esquemas
from programa_34.comun.errores import Colector, ErrorValidacion, Falla
from programa_34.comun.perfil import PATRON_PERFIL
from programa_34.comun.validacion import es_entero, es_numero, validar_esquema

POSICIONES = ("frente", "fondo", "lateral", "lateral_via", "fondo_via")   # lateral_via: a una vía, sin ser el frente
# (esquina); fondo_via: la vía opuesta al frente de un lote pasante (sin dato vale el fondo)
REQUERIDAS = ("frente", "fondo", "lateral")                     # sin retiros_m.lateral_via vale el lateral
# CRC R302.1: sin rociadores (tabla R302.1(1)) un muro exterior a menos de 5 ft del lindero va con 1 h y aberturas
# limitadas; con rociadores en toda la casa (tabla R302.1(2), R309.2: obligatorios en vivienda nueva en California)
# solo a menos de 3 ft, y ahí sin aberturas. El m2 lo avisa; el m6 limita las ventanas de cada muro.
SEPARACION_R302_M = 1.524        # 5 ft
SEPARACION_SIN_ABERTURAS_M = 0.914   # 3 ft
# Lote de esquina (dos calles o más): cuál es el frente. `calle_corta` (por defecto) es la regla más común en las
# ordenanzas de California; `calle_larga` la invierte. El módulo 1 la aplica al elegir el frente.
FRENTES_ESQUINA = ("calle_corta", "calle_larga")
# Ancho libre de un garaje por número de autos (práctica de mercado: 12 ft para uno, 20 ft para dos lado a lado).
ANCHO_GARAJE_M = {1: 3.66, 2: 6.10}


def retiro(retiros: dict, posicion: str) -> float:
    """El retiro de un lado según su posición; `lateral_via` sin dato usa el lateral y `fondo_via`, el fondo."""
    if posicion == "lateral_via":
        return retiros.get(posicion, retiros["lateral"])
    if posicion == "fondo_via":
        return retiros.get(posicion, retiros["fondo"])
    return retiros[posicion]


def ruta_normativa(entrada, archivo: str) -> str:
    """datos/normativa/<normativa>.yaml desde el campo `normativa` de una entrada; ErrorValidacion si no es simple."""
    nombre = entrada.get("normativa") if isinstance(entrada, dict) else None
    if not isinstance(nombre, str) or not PATRON_PERFIL.fullmatch(nombre):
        raise ErrorValidacion([Falla(archivo, "normativa",
                                     "el nombre de un archivo de datos/normativa/ sin .yaml ([a-z0-9_-]+)", nombre)])
    return f"datos/normativa/{nombre}.yaml"


def _num(v, minimo=-math.inf, maximo=math.inf) -> bool:
    return es_numero(v) and math.isfinite(v) and minimo <= v <= maximo


def validar_normativa(d, archivo: str) -> list:
    c = Colector(archivo)
    if not isinstance(d, dict):
        c.falla("(raíz)", "un mapa YAML")
        return c.fallas
    validar_esquema(c, d, esquemas.NORMATIVA)
    ret = d.get("retiros_m")
    if not isinstance(ret, dict):
        c.falla("retiros_m", "mapa {frente, fondo, lateral[, lateral_via]} en metros", ret)
    else:
        for k in POSICIONES:
            if (k in REQUERIDAS or k in ret) and not _num(ret.get(k), 0, 50):
                c.falla(f"retiros_m.{k}", "número entre 0 y 50", ret.get(k))
    if not (_num(d.get("ocupacion_max_pct"), 0, 100) and d["ocupacion_max_pct"] > 0):
        c.falla("ocupacion_max_pct", "número entre 0 (excluido) y 100", d.get("ocupacion_max_pct"))
    if not (_num(d.get("indice_construccion_max")) and d["indice_construccion_max"] > 0):
        c.falla("indice_construccion_max", "número > 0", d.get("indice_construccion_max"))
    if not (es_entero(d.get("pisos_max")) and 1 <= d["pisos_max"] <= 10):
        c.falla("pisos_max", "entero entre 1 y 10", d.get("pisos_max"))
    if not _num(d.get("ancho_min_habitable_m"), 0):
        c.falla("ancho_min_habitable_m", "número >= 0", d.get("ancho_min_habitable_m"))
    rc = d.get("reglas_computo")
    if not (isinstance(rc, dict) and all(isinstance(rc.get(k), bool)
                                         for k in ("parqueadero_cuenta_ic", "escalera_cuenta_ic"))):
        c.falla("reglas_computo", "{parqueadero_cuenta_ic, escalera_cuenta_ic} true o false", rc)
    ex = d.get("exigencias")
    if not (isinstance(ex, dict) and es_entero(ex.get("parqueaderos_min")) and ex["parqueaderos_min"] >= 0
            and _num(ex.get("patio_min_m2"), 0)):
        c.falla("exigencias", "{parqueaderos_min: entero >= 0, patio_min_m2: número >= 0}", ex)
    ref = d.get("norma_ref")
    if ref is not None and not (isinstance(ref, dict) and isinstance(ref.get("codigo"), str) and ref["codigo"]
                                and es_entero(ref.get("edicion")) and 1990 <= ref["edicion"] <= 2100):
        c.falla("norma_ref", "opcional: {codigo: texto, edicion: año} (la edición que citan los datos)", ref)
    if "rociadores" in d and not isinstance(d["rociadores"], bool):
        c.falla("rociadores", "opcional: true o false (casa con rociadores en toda la vivienda)", d["rociadores"])
    if "frente_esquina" in d and d["frente_esquina"] not in FRENTES_ESQUINA:
        c.falla("frente_esquina", "opcional: " + " o ".join(FRENTES_ESQUINA) + " (el frente de un lote de esquina)",
                d["frente_esquina"])
    arb = d.get("arboles")
    if not (isinstance(arb, dict) and _num(arb.get("margen_raiz_m"), 0, 20)):
        c.falla("arboles.margen_raiz_m", "número entre 0 y 20 (m que se suman a la copa)",
                arb.get("margen_raiz_m") if isinstance(arb, dict) else arb)
    return c.fallas
