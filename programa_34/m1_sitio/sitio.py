"""Núcleo del módulo 1: del lote que describe el usuario a geometría medible (`sitio@1`).

Sin I/O y sin reloj. Pasos (spec del workflow, módulo 1; v1 sin pendiente ni orientación):
1. validar el polígono con shapely (sin autointersecciones, área > 0) y lo demás de la entrada;
2. medir el lote: área, frente, fondo y ancho mínimo (rectángulo mínimo rotado);
3. nombrar los lados L1..Ln en el orden de los vértices, con su tipo (`via`, `vecino`, `patio`) y su
   posición respecto a la vía principal (`frente`, `fondo`, `lateral`), que el módulo 2 usa para los retiros;
4. convertir cada árbol que se conserva (copa + margen de raíz de la normativa) y cada servidumbre en una zona
   `no_construible`, recortada al lote;
5. copiar accesos y acometidas, verificando que estén sobre el lote.
Fuera de la v1 (decisiones 3 y `norte_deg` del plan): pendiente, plataformas y orientación.
"""
from __future__ import annotations

import math

from shapely.geometry import LineString, Point, Polygon
from shapely.validation import explain_validity

from programa_34.comun import esquemas
from programa_34.comun.errores import Colector, ErrorValidacion
from programa_34.comun.meta import construir_meta
from programa_34.comun.numeros import r1
from programa_34.comun.perfil import PATRON_PERFIL
from programa_34.comun.validacion import agregar, es_numero, es_texto, validar_esquema

TIPOS_LADO = ("via", "vecino", "patio")
SERVICIOS = ("agua", "alcantarillado", "electricidad", "gas", "telecomunicaciones")
CLAVES_ENTRADA = {"meta", "normativa", "poligono_m", "tipos_lado", "arboles", "servidumbres", "accesos", "servicios"}
TOL_M = 0.01           # un punto está "sobre" un lado o dentro del lote con esta holgura
COS_FONDO = -0.7       # un lado es fondo si su normal exterior se opone a la del frente (más de ~135°)
SEGMENTOS_CUARTO = 4   # vértices por cuarto de círculo en la zona de un árbol (16 en total)


def r2(x: float) -> float:
    """Redondeo a 0,01 m (coordenadas y longitudes)."""
    return round(x + 0.0, 2) + 0.0


def _punto(p) -> bool:
    return isinstance(p, list) and len(p) == 2 and all(es_numero(v) and math.isfinite(v) for v in p)


def _coords(geom) -> list:
    """Vértices del anillo exterior, sin repetir el primero, redondeados a 0,01 m."""
    return [[r2(x), r2(y)] for x, y in list(geom.exterior.coords)[:-1]]


# --- validación ------------------------------------------------------------------------------------------------

def validar_normativa(d, archivo: str) -> list:
    """Lo que el módulo 1 usa de la normativa (el resto lo valida el módulo 2)."""
    c = Colector(archivo)
    validar_esquema(c, d, esquemas.NORMATIVA)
    arb = d.get("arboles") if isinstance(d, dict) else None
    margen = arb.get("margen_raiz_m") if isinstance(arb, dict) else None
    if not (es_numero(margen) and 0 <= margen <= 20):
        c.falla("arboles.margen_raiz_m", "número entre 0 y 20 (m que se suman a la copa)", margen)
    return c.fallas


def poligono_lote(d) -> list | None:
    """Los vértices del lote sin el cierre repetido, o None si no tienen forma de lista de puntos."""
    pts = d.get("poligono_m") if isinstance(d, dict) else None
    if not (isinstance(pts, list) and all(_punto(p) for p in pts)):
        return None
    if len(pts) > 1 and pts[0] == pts[-1]:
        pts = pts[:-1]
    return pts


def validar_entrada(d, archivo: str) -> list:
    c = Colector(archivo)
    if not isinstance(d, dict):
        c.falla("(raíz)", "un mapa YAML")
        return c.fallas
    validar_esquema(c, d, esquemas.ENTRADA_SITIO)
    if not (isinstance(d.get("normativa"), str) and PATRON_PERFIL.fullmatch(d["normativa"])):
        c.falla("normativa", "el nombre de un archivo de datos/normativa/ sin .yaml ([a-z0-9_-]+)", d.get("normativa"))
    pts = poligono_lote(d)
    lote = None
    if pts is None:
        c.falla("poligono_m", "lista de puntos [x, y] en metros", d.get("poligono_m"))
    elif len(pts) < 3:
        c.falla("poligono_m", "al menos 3 vértices distintos", len(pts))
    elif any(pts[i] == pts[i - 1] for i in range(len(pts))):
        c.falla("poligono_m", "vértices consecutivos distintos")
    else:
        lote = Polygon(pts)
        if not lote.is_valid or lote.area <= 0:
            c.falla("poligono_m", "un polígono simple con área > 0 (sin autointersecciones)", explain_validity(lote))
            lote = None
    ids_lado = {f"L{i + 1}" for i in range(len(pts))} if lote is not None else set()
    tipos = d.get("tipos_lado", {}) or {}
    if not isinstance(tipos, dict):
        c.falla("tipos_lado", "mapa {L<n>: via|vecino|patio}", tipos)
        tipos = {}
    for k, v in tipos.items():
        if lote is not None and k not in ids_lado:
            c.falla(f"tipos_lado.{k}", f"un lado del polígono (L1..L{len(ids_lado)})", k)
        if v not in TIPOS_LADO:
            c.falla(f"tipos_lado.{k}", " | ".join(TIPOS_LADO), v)
    if "via" not in tipos.values():
        c.falla("tipos_lado", "al menos un lado via (el frente del lote)")
    ids = set()
    for lista, claves in (("arboles", ("centro_m", "copa_radio_m")), ("servidumbres", ("poligono_m",))):
        items = d.get(lista, []) or []
        if not isinstance(items, list):
            c.falla(lista, "lista", items)
            continue
        for i, x in enumerate(items):
            r = f"{lista}[{i}]"
            if not isinstance(x, dict):
                c.falla(r, "un mapa", x)
                continue
            if not es_texto(x.get("id")) or x["id"] in ids:
                c.falla(f"{r}.id", "texto único entre árboles y servidumbres", x.get("id"))
            agregar(ids, x.get("id"))
            if lista == "arboles":
                if not _punto(x.get("centro_m")):
                    c.falla(f"{r}.centro_m", "punto [x, y] en metros", x.get("centro_m"))
                if not (es_numero(x.get("copa_radio_m")) and 0 < x["copa_radio_m"] <= 30):
                    c.falla(f"{r}.copa_radio_m", "número entre 0 y 30 (radio de la copa)", x.get("copa_radio_m"))
                if not isinstance(x.get("conservar"), bool):
                    c.falla(f"{r}.conservar", "true o false", x.get("conservar"))
            else:
                p = x.get("poligono_m")
                ok = isinstance(p, list) and len(p) >= 3 and all(_punto(q) for q in p)
                if not ok or not Polygon(p).is_valid or Polygon(p).area <= 0:
                    c.falla(f"{r}.poligono_m", "polígono simple con área > 0 ([[x, y], ...] en metros)", p)
    lados = _lados(pts) if lote is not None else {}
    for i, a in enumerate(_lista(c, d, "accesos")):
        r = f"accesos[{i}]"
        if not (isinstance(a, dict) and _punto(a.get("punto_m"))):
            c.falla(f"{r}.punto_m", "punto [x, y] en metros", a.get("punto_m") if isinstance(a, dict) else a)
            continue
        if not isinstance(a.get("lado"), str) or tipos.get(a["lado"]) != "via":
            c.falla(f"{r}.lado", "un lado de tipo via", a.get("lado"))
        elif a["lado"] in lados and lados[a["lado"]].distance(Point(a["punto_m"])) > TOL_M:
            c.falla(f"{r}.punto_m", f"un punto sobre el lado {a['lado']}", a["punto_m"])
    for i, s in enumerate(_lista(c, d, "servicios")):
        r = f"servicios[{i}]"
        if not isinstance(s, dict) or s.get("tipo") not in SERVICIOS:
            c.falla(f"{r}.tipo", " | ".join(SERVICIOS), s.get("tipo") if isinstance(s, dict) else s)
            continue
        if not _punto(s.get("punto_m")):
            c.falla(f"{r}.punto_m", "punto [x, y] en metros", s.get("punto_m"))
        elif lote is not None and lote.distance(Point(s["punto_m"])) > TOL_M:
            c.falla(f"{r}.punto_m", "un punto dentro del lote o en su borde", s["punto_m"])
    return c.fallas


def _lista(c: Colector, d: dict, clave: str) -> list:
    v = d.get(clave, []) or []
    if not isinstance(v, list):
        c.falla(clave, "lista", v)
        return []
    return v


# --- geometría -------------------------------------------------------------------------------------------------

def _lados(pts: list) -> dict:
    """{L<n>: LineString} del vértice n-1 al n (L1 va del primer vértice al segundo)."""
    return {f"L{i + 1}": LineString([pts[i], pts[(i + 1) % len(pts)]]) for i in range(len(pts))}


def _normal_exterior(de, a, antihorario: bool) -> tuple:
    dx, dy = a[0] - de[0], a[1] - de[1]
    n = math.hypot(dx, dy)
    return (dy / n, -dx / n) if antihorario else (-dy / n, dx / n)


def _medir_lados(pts: list, tipos: dict) -> tuple[list, tuple, list]:
    """Lados con tipo y posición, la normal exterior del frente y su punto de partida."""
    antihorario = Polygon(pts).exterior.is_ccw
    lados = []
    for i, de in enumerate(pts):
        a = pts[(i + 1) % len(pts)]
        lados.append({"id": f"L{i + 1}", "de": [r2(de[0]), r2(de[1])], "a": [r2(a[0]), r2(a[1])],
                      "longitud_m": r2(math.dist(de, a)), "tipo": tipos.get(f"L{i + 1}", "vecino"),
                      "_n": _normal_exterior(de, a, antihorario), "_de": de})
    frente = max((x for x in lados if x["tipo"] == "via"), key=lambda x: x["longitud_m"])
    nf = frente["_n"]
    for x in lados:
        if x is frente:
            x["posicion"] = "frente"
        elif x["tipo"] != "via" and x["_n"][0] * nf[0] + x["_n"][1] * nf[1] < COS_FONDO:
            x["posicion"] = "fondo"
        else:
            x["posicion"] = "lateral"
    return lados, nf, frente["_de"]


def _zona(zid: str, motivo: str, origen: str, geom, lote: Polygon) -> dict | None:
    recorte = geom.intersection(lote)
    if recorte.is_empty or recorte.area < 0.01:
        return None
    if recorte.geom_type != "Polygon":     # un recorte en varias partes: se toma su envolvente convexa
        recorte = recorte.convex_hull
    return {"id": zid, "tipo": "no_construible", "motivo": motivo, "origen": origen,
            "area_m2": r1(recorte.area), "poligono_m": _coords(recorte)}


def analizar_sitio(entrada: dict, normativa: dict, generado: str, entradas: dict, archivos: dict) -> dict:
    """El contenido de 01_sitio.yaml. Lanza ErrorValidacion con todas las fallas de la entrada y la normativa.

    `archivos` = {lote, normativa} -> ruta, para los mensajes.
    """
    fallas = validar_entrada(entrada, archivos["lote"]) + validar_normativa(normativa, archivos["normativa"])
    if fallas:
        raise ErrorValidacion(fallas)
    pts = poligono_lote(entrada)
    lote = Polygon(pts)
    tipos = entrada.get("tipos_lado") or {}
    lados, nf, origen_frente = _medir_lados(pts, tipos)
    fondo = max((p[0] - origen_frente[0]) * -nf[0] + (p[1] - origen_frente[1]) * -nf[1] for p in pts)
    rect = lote.minimum_rotated_rectangle
    lados_rect = [math.dist(a, b) for a, b in zip(rect.exterior.coords[:2], rect.exterior.coords[1:3])]

    margen = normativa["arboles"]["margen_raiz_m"]
    zonas, avisos, n = [], [], 0
    for a in entrada.get("arboles") or []:
        if not a["conservar"]:
            continue
        geom = Point(a["centro_m"]).buffer(a["copa_radio_m"] + margen, quad_segs=SEGMENTOS_CUARTO)
        z = _zona(f"Z{n + 1}", "arbol_conservado", a["id"], geom, lote)
        if z is None:
            avisos.append(f"árbol {a['id']}: su zona queda fuera del lote (no se resta nada)")
            continue
        zonas.append(z)
        n += 1
    for s in entrada.get("servidumbres") or []:
        z = _zona(f"Z{n + 1}", "servidumbre", s["id"], Polygon(s["poligono_m"]), lote)
        if z is None:
            avisos.append(f"servidumbre {s['id']}: queda fuera del lote (no se resta nada)")
            continue
        zonas.append(z)
        n += 1
    avisos += [f"clave desconocida ignorada: {k}" for k in entrada if k not in CLAVES_ENTRADA]

    meta = construir_meta(esquemas.SITIO, 1, generado, entradas)
    return {
        "meta": meta,
        "normativa": entrada["normativa"],
        "lote": {"poligono_m": [[r2(x), r2(y)] for x, y in pts], "area_m2": r1(lote.area),
                 "frente_m": r2(sum(x["longitud_m"] for x in lados if x["tipo"] == "via")),
                 "fondo_m": r2(fondo), "ancho_min_m": r2(min(lados_rect))},
        "lados": [{k: v for k, v in x.items() if not k.startswith("_")} for x in lados],
        "pendiente": None,
        "zonas": zonas,
        "accesos": [{"lado": a["lado"], "punto_m": [r2(v) for v in a["punto_m"]]} for a in entrada.get("accesos") or []],
        "servicios": [{"tipo": s["tipo"], "punto_m": [r2(v) for v in s["punto_m"]]}
                      for s in entrada.get("servicios") or []],
        "advertencias": avisos,
    }
