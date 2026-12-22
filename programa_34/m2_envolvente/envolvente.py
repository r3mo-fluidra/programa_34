"""Núcleo del módulo 2: del sitio y la normativa a dónde y cuánto se puede construir (`envolvente@1`).

Sin I/O y sin reloj. Pasos (spec del workflow, módulo 2; v1 sin voladizos ni retrocesos por piso):
1. retiros: se quita del lote la franja a menos de `retiros_m[posicion]` de cada lado (distancia al lado, con
   esquinas redondeadas en los quiebres hacia adentro); un tramo de vía que mira como el frente (calle quebrada o
   curva) lleva el retiro de frente y la vía de fondo de un lote pasante, `fondo_via`;
2. se restan las zonas `no_construible` del sitio; las `costo_extra` se recortan al polígono y pasan adelante;
3. huella_max_m2 = min(ocupación × lote, polígono) y area_construible_m2 = min(IC × lote, huella × pisos);
4. el mismo polígono en cada piso;
5. ancho_util_m: lado corto del rectángulo más grande inscrito (exacto si el polígono es un rectángulo);
6. polígono vacío o ancho útil < mínimo habitable de la norma: `edificable: false` con el motivo;
7. frente: el lado del lote a la vía principal, su normal exterior (hacia la calle) y el borde del polígono
   edificable que la mira (el módulo 5 supone la calle en y mínima; con esto lo puede comprobar).
"""
from __future__ import annotations

import math

import numpy as np
from shapely import affinity, contains_xy
from shapely.geometry import LineString, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

from programa_34.comun import esquemas
from programa_34.comun.errores import ErrorValidacion
from programa_34.comun.meta import construir_meta, fallas_de_vigencia
from programa_34.comun.normativa import (ANCHO_GARAJE_M, SEPARACION_R302_M, SEPARACION_SIN_ABERTURAS_M, retiro,
                                         validar_normativa)
from programa_34.comun.numeros import r1, r2
from programa_34.comun.sitio import COS_FRENTE, normal_exterior, validar_sitio

AREA_MIN_M2 = 0.01      # menos que esto es un polígono vacío
PASO_RASTER_M = 0.05    # resolución del ancho útil en polígonos que no son rectángulos


# --- geometría -------------------------------------------------------------------------------------------------

def _frente(sitio: dict, pol) -> dict:
    """{lado, normal, borde_m} del frente: el borde es el más largo del polígono edificable que mira a la calle
    (normal a < ~45° de la del frente, `COS_FRENTE`)."""
    lado = next(x for x in sitio["lados"] if x["posicion"] == "frente")
    n = normal_exterior(lado["de"], lado["a"], Polygon(sitio["lote"]["poligono_m"]).exterior.is_ccw)
    borde = None
    if pol is not None:
        pts = _normalizar(pol)
        bordes = [(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))]
        mira = [(a, b) for a, b in bordes if math.dist(a, b) > 0
                and sum(u * v for u, v in zip(normal_exterior(a, b, True), n)) > COS_FRENTE]
        if mira:
            borde = [list(p) for p in max(mira, key=lambda ab: math.dist(*ab))]
    return {"lado": lado["id"], "normal": [round(n[0] + 0.0, 3) + 0.0, round(n[1] + 0.0, 3) + 0.0], "borde_m": borde}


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
    ret_lado, tramos = _retiros_por_lado(sitio, retiros)
    franjas = [LineString([x["de"], x["a"]]).buffer(ret_lado[x["id"]]) for x in sitio["lados"] if ret_lado[x["id"]] > 0]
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
    salida["frente"] = _frente(sitio, pol)
    salida["reglas_computo"] = dict(normativa["reglas_computo"])
    salida["exigencias"] = dict(normativa["exigencias"])
    avisos = ([f"el polígono edificable quedó en {piezas} partes: se usa la mayor"]
              if pol is not None and piezas > 1 else [])
    avisos += _avisos_separacion(sitio["lados"], ret_lado, normativa.get("rociadores", False))
    avisos += [f"lado {k}: tramo de la calle del frente (lateral_via en el 01): se le aplica el retiro de frente"
               for k in sorted(tramos)]
    autos = min(normativa["exigencias"]["parqueaderos_min"], max(ANCHO_GARAJE_M))
    if salida["edificable"] and autos and ancho < ANCHO_GARAJE_M[autos]:
        avisos.append(f"ancho útil {r2(ancho)} m menor que un garaje de {autos} auto(s) lado a lado "
                      f"({ANCHO_GARAJE_M[autos]} m): el estacionamiento exigido tendría que ir en tándem o fuera "
                      "de la casa")
    salida["advertencias"] = avisos
    return salida


def _retiros_por_lado(sitio: dict, retiros: dict) -> tuple[dict, set]:
    """({lado: retiro}, tramos de frente): el de su posición, salvo un tramo de vía que mira como el frente (normal a < ~45°: la misma
    calle, quebrada o curva), que lleva el retiro de frente, y la vía de fondo (lote pasante), que lleva `fondo_via`."""
    ccw = Polygon(sitio["lote"]["poligono_m"]).exterior.is_ccw
    frente = next(x for x in sitio["lados"] if x["posicion"] == "frente")
    nf = normal_exterior(frente["de"], frente["a"], ccw)
    salida, tramos = {}, set()
    for x in sitio["lados"]:
        pos = x["posicion"]
        if x["tipo"] == "via" and pos == "lateral_via":
            n = normal_exterior(x["de"], x["a"], ccw)
            if n[0] * nf[0] + n[1] * nf[1] > COS_FRENTE:
                pos = "frente"
                tramos.add(x["id"])
        elif x["tipo"] == "via" and pos == "fondo":
            pos = "fondo_via"
        salida[x["id"]] = retiro(retiros, pos)
    return salida, tramos


def _avisos_separacion(lados: list, ret_lado: dict, rociadores: bool) -> list:
    """CRC R302.1 en los linderos vecinos (lateral o fondo). Sin rociadores (tabla R302.1(1)): a menos de 5 ft, muro de
    1 h y aberturas limitadas (prohibidas a menos de 3 ft). Con rociadores (tabla R302.1(2), R309.2): solo a menos
    de 3 ft, y ahí sin aberturas."""
    avisos = []
    for x in lados:
        if x["tipo"] == "via":
            continue           # la separación a la calle se mide al eje de la vía (R302.1): no aplica el lindero
        r = ret_lado[x["id"]]
        if r < SEPARACION_SIN_ABERTURAS_M - 0.01:
            tabla = "R302.1(2)" if rociadores else "R302.1(1)"
            avisos.append(f"lado {x['id']}: retiro {r2(r)} m < 3 ft (CRC {tabla}): el muro puede exigir 1 h y no "
                          "admite aberturas")
        elif r < SEPARACION_R302_M - 0.01 and not rociadores:
            avisos.append(f"lado {x['id']}: retiro {r2(r)} m < 5 ft (CRC R302.1(1), sin rociadores): el muro puede "
                          "exigir 1 h y aberturas limitadas")
    return avisos
