"""Núcleo del módulo 2: del sitio y la normativa a dónde y cuánto se puede construir (`envolvente@1`).

Sin I/O y sin reloj. Pasos (spec del workflow, módulo 2; v1 sin voladizos ni retrocesos por piso):
1. retiros: se quita del lote la franja a menos de `retiros_m[posicion]` de cada lado (distancia al lado, con
   esquinas redondeadas en los quiebres hacia adentro);
2. se restan las zonas `no_construible` del sitio; las `costo_extra` se recortan al polígono y pasan adelante;
3. huella_max_m2 = min(ocupación × lote, polígono) y area_construible_m2 = min(IC × lote, huella × pisos);
4. el mismo polígono en cada piso;
5. ancho_util_m: lado corto del rectángulo más grande inscrito (exacto si el polígono es un rectángulo);
6. polígono vacío o ancho útil < mínimo habitable de la norma: `edificable: false` con el motivo.
"""
from __future__ import annotations

import math

import numpy as np
from shapely import affinity, contains_xy
from shapely.geometry import LineString, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

from programa_34.comun import esquemas
from programa_34.comun.errores import Colector, ErrorValidacion
from programa_34.comun.meta import construir_meta, fallas_de_vigencia
from programa_34.comun.numeros import r1
from programa_34.comun.validacion import es_entero, es_numero, validar_esquema

POSICIONES = ("frente", "fondo", "lateral")
AREA_MIN_M2 = 0.01      # menos que esto es un polígono vacío
PASO_RASTER_M = 0.05    # resolución del ancho útil en polígonos que no son rectángulos


def r2(x: float) -> float:
    return round(x + 0.0, 2) + 0.0


def _poligono(p) -> bool:
    return (isinstance(p, list) and len(p) >= 3
            and all(isinstance(q, list) and len(q) == 2 and all(es_numero(v) for v in q) for q in p))


# --- validación ------------------------------------------------------------------------------------------------

def validar_normativa(d, archivo: str) -> list:
    c = Colector(archivo)
    if not isinstance(d, dict):
        c.falla("(raíz)", "un mapa YAML")
        return c.fallas
    validar_esquema(c, d, esquemas.NORMATIVA)
    ret = d.get("retiros_m")
    if not isinstance(ret, dict):
        c.falla("retiros_m", "mapa {frente, fondo, lateral} en metros", ret)
    else:
        for k in POSICIONES:
            if not (es_numero(ret.get(k)) and 0 <= ret[k] <= 50):
                c.falla(f"retiros_m.{k}", "número entre 0 y 50", ret.get(k))
    if not (es_numero(d.get("ocupacion_max_pct")) and 0 < d["ocupacion_max_pct"] <= 100):
        c.falla("ocupacion_max_pct", "número entre 0 (excluido) y 100", d.get("ocupacion_max_pct"))
    if not (es_numero(d.get("indice_construccion_max")) and d["indice_construccion_max"] > 0):
        c.falla("indice_construccion_max", "número > 0", d.get("indice_construccion_max"))
    if not (es_entero(d.get("pisos_max")) and 1 <= d["pisos_max"] <= 10):
        c.falla("pisos_max", "entero entre 1 y 10", d.get("pisos_max"))
    if not (es_numero(d.get("ancho_min_habitable_m")) and d["ancho_min_habitable_m"] >= 0):
        c.falla("ancho_min_habitable_m", "número >= 0", d.get("ancho_min_habitable_m"))
    rc = d.get("reglas_computo")
    if not (isinstance(rc, dict) and all(isinstance(rc.get(k), bool)
                                         for k in ("parqueadero_cuenta_ic", "escalera_cuenta_ic"))):
        c.falla("reglas_computo", "{parqueadero_cuenta_ic, escalera_cuenta_ic} true o false", rc)
    ex = d.get("exigencias")
    if not (isinstance(ex, dict) and es_entero(ex.get("parqueaderos_min")) and ex["parqueaderos_min"] >= 0
            and es_numero(ex.get("patio_min_m2")) and ex["patio_min_m2"] >= 0):
        c.falla("exigencias", "{parqueaderos_min: entero >= 0, patio_min_m2: número >= 0}", ex)
    return c.fallas


def validar_sitio(d, archivo: str) -> list:
    """Lo que el módulo 2 usa del 01 (lo escribe el módulo 1, que ya lo validó al generarlo)."""
    c = Colector(archivo)
    if not isinstance(d, dict):
        c.falla("(raíz)", "un mapa YAML")
        return c.fallas
    validar_esquema(c, d, esquemas.SITIO, modulo=1)
    lote = d.get("lote")
    if not (isinstance(lote, dict) and _poligono(lote.get("poligono_m")) and es_numero(lote.get("area_m2"))
            and lote["area_m2"] > 0):
        c.falla("lote", "{poligono_m, area_m2 > 0}", lote)
    lados = d.get("lados")
    if not (isinstance(lados, list) and lados):
        c.falla("lados", "lista de lados", lados)
    else:
        for i, x in enumerate(lados):
            ok = (isinstance(x, dict) and all(isinstance(x.get(k), list) and len(x[k]) == 2
                                              and all(es_numero(v) for v in x[k]) for k in ("de", "a"))
                  and x.get("posicion") in POSICIONES)
            if not ok:
                c.falla(f"lados[{i}]", "{de, a, posicion: frente|fondo|lateral}", x)
    zonas = d.get("zonas")
    if not isinstance(zonas, list):
        c.falla("zonas", "lista (puede ser vacía)", zonas)
    else:
        for i, z in enumerate(zonas):
            ok = (isinstance(z, dict) and z.get("tipo") in ("no_construible", "costo_extra")
                  and _poligono(z.get("poligono_m"))
                  and (z["tipo"] == "no_construible" or es_numero(z.get("sobrecosto_pct"))))
            if not ok:
                c.falla(f"zonas[{i}]", "{id, tipo: no_construible|costo_extra (con sobrecosto_pct), poligono_m}", z)
    return c.fallas


# --- geometría -------------------------------------------------------------------------------------------------

def _normalizar(geom: Polygon) -> list:
    """Vértices en sentido antihorario, sin colineales, empezando por el de menor (y, x), a 0,01 m."""
    g = orient(geom.simplify(0.001), sign=1.0)
    pts = [[r2(x), r2(y)] for x, y in list(g.exterior.coords)[:-1]]
    i = min(range(len(pts)), key=lambda k: (pts[k][1], pts[k][0]))
    return pts[i:] + pts[:i]


def _mayor_pieza(geom):
    if geom.is_empty:
        return None
    piezas = list(geom.geoms) if hasattr(geom, "geoms") else [geom]
    piezas = [p for p in piezas if p.geom_type == "Polygon" and p.area >= AREA_MIN_M2]
    return max(piezas, key=lambda p: p.area) if piezas else None


def _ancho_util(pol: Polygon) -> float:
    """Lado corto del rectángulo más grande inscrito en `pol`."""
    rect = pol.minimum_rotated_rectangle
    c = list(rect.exterior.coords)
    lados = [math.dist(c[0], c[1]), math.dist(c[1], c[2])]
    if abs(rect.area - pol.area) <= 1e-6 * max(rect.area, 1):
        return min(lados)
    # polígono que no es un rectángulo: rasterizar en el marco del rectángulo mínimo y buscar el mayor rectángulo
    angulo = math.degrees(math.atan2(c[1][1] - c[0][1], c[1][0] - c[0][0]))
    g = affinity.rotate(pol, -angulo, origin=(0, 0))
    x0, y0, x1, y1 = g.bounds
    nx, ny = int((x1 - x0) / PASO_RASTER_M), int((y1 - y0) / PASO_RASTER_M)
    xs = x0 + (np.arange(nx) + 0.5) * PASO_RASTER_M
    ys = y0 + (np.arange(ny) + 0.5) * PASO_RASTER_M
    mx, my = np.meshgrid(xs, ys)
    dentro = contains_xy(g, mx, my)
    alturas = np.zeros(nx, dtype=int)
    mejor = (0, 0, 0)   # área, ancho, alto (en celdas)
    for fila in dentro:
        alturas = np.where(fila, alturas + 1, 0)
        pila = []
        for i, h in enumerate(list(alturas) + [0]):
            inicio = i
            while pila and pila[-1][1] >= h:
                inicio, hp = pila.pop()
                ancho = i - inicio
                if ancho * hp > mejor[0]:
                    mejor = (ancho * hp, ancho, hp)
            pila.append((inicio, h))
    return min(mejor[1], mejor[2]) * PASO_RASTER_M


def calcular_envolvente(sitio: dict, normativa: dict, generado: str, entradas: dict, archivos: dict) -> dict:
    """El contenido de 02_envolvente.yaml. Lanza ErrorValidacion con todas las fallas de las dos entradas.

    `archivos` = {sitio, normativa} -> ruta. `entradas` = {sitio, normativa} -> {archivo, sha256_12}: la normativa
    debe ser la misma que leyó el módulo 1 (si cambió, hay que volver a correrlo).
    """
    fallas = validar_sitio(sitio, archivos["sitio"]) + validar_normativa(normativa, archivos["normativa"])
    if not fallas and "normativa" in entradas:
        fallas += fallas_de_vigencia(sitio["meta"], {"normativa": entradas["normativa"]}, archivos["sitio"])
    if fallas:
        raise ErrorValidacion(fallas)

    lote = Polygon(sitio["lote"]["poligono_m"])
    area_lote = sitio["lote"]["area_m2"]
    retiros = normativa["retiros_m"]
    franjas = [LineString([x["de"], x["a"]]).buffer(retiros[x["posicion"]])
               for x in sitio["lados"] if retiros[x["posicion"]] > 0]
    edificable = lote.difference(unary_union(franjas)) if franjas else lote
    no_construible = [Polygon(z["poligono_m"]) for z in sitio["zonas"] if z["tipo"] == "no_construible"]
    if no_construible:
        edificable = edificable.difference(unary_union(no_construible))
    piezas = len(getattr(edificable, "geoms", [edificable]))
    pol = _mayor_pieza(edificable)

    pisos = normativa["pisos_max"]
    salida = {"meta": construir_meta(esquemas.ENVOLVENTE, 2, generado, entradas), "edificable": True,
              "motivo": None, "area_lote_m2": r1(area_lote)}
    ancho = _ancho_util(pol) if pol is not None else 0.0
    if pol is None or ancho < normativa["ancho_min_habitable_m"]:
        motivo = ("los retiros y las zonas no construibles no dejan área" if pol is None else
                  f"ancho útil {r2(ancho)} m menor que el mínimo habitable "
                  f"({normativa['ancho_min_habitable_m']} m)")
        salida.update(edificable=False, motivo=motivo, poligono_edificable_m=None, poligonos_por_piso_m={},
                      huella_max_m2=0.0, area_construible_m2=0.0, pisos_max=pisos, ancho_util_m=r2(ancho),
                      zonas_costo_extra=[])
    else:
        huella = min(normativa["ocupacion_max_pct"] / 100 * area_lote, pol.area)
        construible = min(normativa["indice_construccion_max"] * area_lote, huella * pisos)
        coords = _normalizar(pol)
        costo = []
        for z in sitio["zonas"]:
            if z["tipo"] == "costo_extra":
                a = Polygon(z["poligono_m"]).intersection(pol).area
                if a >= AREA_MIN_M2:
                    costo.append({"id": z["id"], "sobrecosto_pct": z["sobrecosto_pct"], "area_m2": r1(a)})
        salida.update(poligono_edificable_m=coords, poligonos_por_piso_m={p: coords for p in range(1, pisos + 1)},
                      huella_max_m2=r1(huella), area_construible_m2=r1(construible), pisos_max=pisos,
                      ancho_util_m=r2(ancho), zonas_costo_extra=costo)
    salida["reglas_computo"] = dict(normativa["reglas_computo"])
    salida["exigencias"] = dict(normativa["exigencias"])
    salida["advertencias"] = ([f"el polígono edificable quedó en {piezas} partes: se usa la mayor"]
                              if pol is not None and piezas > 1 else [])
    return salida
