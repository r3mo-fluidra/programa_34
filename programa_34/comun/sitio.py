"""01_sitio.yaml (`sitio@1`): nombre y validación de lo que leen los módulos 2 y 6 (lo escribe el módulo 1)."""
from __future__ import annotations

import math

from shapely.geometry import Polygon

from programa_34.comun import esquemas
from programa_34.comun.errores import Colector
from programa_34.comun.normativa import POSICIONES
from programa_34.comun.validacion import es_numero, es_texto, validar_esquema

NOMBRE = "01_sitio.yaml"
TIPOS_LADO = ("via", "vecino", "patio")


def punto(p) -> bool:
    return isinstance(p, list) and len(p) == 2 and all(es_numero(v) and math.isfinite(v) for v in p)


def poligono_simple(p) -> bool:
    """Lista de >= 3 puntos que forman un polígono simple con área > 0."""
    if not (isinstance(p, list) and len(p) >= 3 and all(punto(q) for q in p)):
        return False
    g = Polygon(p)
    return g.is_valid and g.area > 0


def validar_sitio(d, archivo: str) -> list:
    c = Colector(archivo)
    if not isinstance(d, dict):
        c.falla("(raíz)", "un mapa YAML")
        return c.fallas
    validar_esquema(c, d, esquemas.SITIO, modulo=1)
    lote = d.get("lote")
    if not (isinstance(lote, dict) and poligono_simple(lote.get("poligono_m")) and es_numero(lote.get("area_m2"))
            and lote["area_m2"] > 0):
        c.falla("lote", "{poligono_m: polígono simple, area_m2 > 0}", lote)
    lados = d.get("lados")
    if not (isinstance(lados, list) and lados):
        c.falla("lados", "lista de lados", lados)
    else:
        for i, x in enumerate(lados):
            ok = (isinstance(x, dict) and es_texto(x.get("id")) and punto(x.get("de")) and punto(x.get("a"))
                  and x["de"] != x["a"] and x.get("posicion") in POSICIONES and x.get("tipo") in TIPOS_LADO)
            if not ok:
                c.falla(f"lados[{i}]", "{id, de != a, tipo: via|vecino|patio, posicion: " + "|".join(POSICIONES) + "}",
                        x)
        frentes = [x for x in lados if isinstance(x, dict) and x.get("posicion") == "frente"]
        if len(frentes) != 1 or frentes[0].get("tipo") != "via":
            c.falla("lados", "exactamente un lado con posicion frente, a la vía", len(frentes))
    zonas = d.get("zonas")
    if not isinstance(zonas, list):
        c.falla("zonas", "lista (puede ser vacía)", zonas)
    else:
        for i, z in enumerate(zonas):
            ok = (isinstance(z, dict) and es_texto(z.get("id")) and z.get("tipo") in ("no_construible", "costo_extra")
                  and poligono_simple(z.get("poligono_m"))
                  and (z["tipo"] == "no_construible" or es_numero(z.get("sobrecosto_pct"))))
            if not ok:
                c.falla(f"zonas[{i}]", "{id, tipo: no_construible|costo_extra (con sobrecosto_pct), poligono_m}", z)
    return c.fallas
