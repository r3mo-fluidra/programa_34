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
COORD_MAX_M = 1e5      # |x|, |y| <= 100 km: más es un error de unidades o de origen
COS_FRENTE = 0.7       # dos normales miran al mismo lado si se apartan < ~45° (frente, calle, borde que mira a la vía)
TOL_LADO_M = 0.01      # un lado del 01 empieza en su vértice del lote con esta holgura
TOL_AREA = 0.005       # area_m2 del 01 frente al área del polígono (0,5 %)


def punto(p) -> bool:
    return (isinstance(p, list) and len(p) == 2
            and all(es_numero(v) and math.isfinite(v) and abs(v) <= COORD_MAX_M for v in p))


def normal_exterior(de, a, antihorario: bool) -> tuple:
    """Normal unitaria del lado de -> a que apunta fuera de un polígono recorrido en ese sentido."""
    dx, dy = a[0] - de[0], a[1] - de[1]
    n = math.hypot(dx, dy)
    return (dy / n, -dx / n) if antihorario else (-dy / n, dx / n)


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
    vertices = None
    if not (isinstance(lote, dict) and poligono_simple(lote.get("poligono_m")) and es_numero(lote.get("area_m2"))
            and math.isfinite(lote["area_m2"]) and lote["area_m2"] > 0):
        c.falla("lote", "{poligono_m: polígono simple, area_m2 > 0 finita}", lote)
    else:
        vertices = lote["poligono_m"]
        area = Polygon(vertices).area
        if abs(lote["area_m2"] - area) > max(TOL_AREA * area, 0.1):
            c.falla("lote.area_m2", f"el área del polígono ({area:.1f} m², ±0,5 %)", lote["area_m2"])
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
            elif x["posicion"] == "lateral_via" and x["tipo"] != "via":
                c.falla(f"lados[{i}].posicion", "lateral_via solo en un lado de tipo via", x["tipo"])
        ids = [x.get("id") for x in lados if isinstance(x, dict)]
        if len(set(ids)) != len(ids):
            c.falla("lados", "ids únicos", ids)
        frentes = [x for x in lados if isinstance(x, dict) and x.get("posicion") == "frente"]
        if len(frentes) != 1 or frentes[0].get("tipo") != "via":
            c.falla("lados", "exactamente un lado con posicion frente, a la vía", len(frentes))
        if vertices is not None and not _anillo(lados, vertices):
            c.falla("lados", f"un lado por arista del lote, en orden: lados[i] va del vértice i al i+1 "
                             f"(±{TOL_LADO_M} m)", len(lados))
    zonas = d.get("zonas")
    if not isinstance(zonas, list):
        c.falla("zonas", "lista (puede ser vacía)", zonas)
    else:
        for i, z in enumerate(zonas):
            ok = (isinstance(z, dict) and es_texto(z.get("id")) and z.get("tipo") in ("no_construible", "costo_extra")
                  and poligono_simple(z.get("poligono_m"))
                  and (z["tipo"] == "no_construible" or (es_numero(z.get("sobrecosto_pct"))
                                                           and 0 <= z["sobrecosto_pct"] <= 1000)))
            if not ok:
                c.falla(f"zonas[{i}]",
                        "{id, tipo: no_construible|costo_extra (con sobrecosto_pct de 0 a 1000), poligono_m}", z)
    return c.fallas


def _anillo(lados: list, vertices: list) -> bool:
    if len(lados) != len(vertices):
        return False
    n = len(vertices)
    for i, x in enumerate(lados):
        if not (isinstance(x, dict) and punto(x.get("de")) and punto(x.get("a"))):
            return True        # ya fallado arriba
        if math.dist(x["de"], vertices[i]) > TOL_LADO_M or math.dist(x["a"], vertices[(i + 1) % n]) > TOL_LADO_M:
            return False
    return True
