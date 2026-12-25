"""Núcleo del módulo 1: del lote que describe el usuario a geometría medible (`sitio@1`).

Sin I/O y sin reloj. Pasos (spec del workflow, módulo 1; v1 sin pendiente ni orientación):
1. validar el polígono con shapely (sin autointersecciones, área > 0) y lo demás de la entrada;
2. medir el lote: área, frente, fondo y ancho mínimo (rectángulo mínimo rotado);
3. nombrar los lados L1..Ln en el orden de los vértices, con su tipo (`via`, `vecino`, `patio`) y su
   posición respecto a la vía principal (`frente`, `fondo`, `lateral`, `lateral_via` si es otra vía), que el
   módulo 2 usa para los retiros. Las vías se agrupan en calles (tramos seguidos sin quiebres de 45° o más); el
   frente es la calle más corta (la regla más común en las ordenanzas de California; `frente_esquina` de la
   normativa puede invertirla) o la del lado `frente` de la
   entrada, si se da; una vía opuesta al frente (lote pasante) es `fondo`, con aviso; `frente_m` es el largo de la
   calle del frente;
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
from programa_34.comun.normativa import validar_normativa
from programa_34.comun.numeros import r1, r2
from programa_34.comun.sitio import COS_FRENTE, TIPOS_LADO, normal_exterior
from programa_34.comun.sitio import punto as _punto
from programa_34.comun.perfil import PATRON_PERFIL
from programa_34.comun.validacion import agregar, es_numero, es_texto, validar_esquema

SERVICIOS = ("agua", "alcantarillado", "electricidad", "gas", "telecomunicaciones")
CLAVES_ENTRADA = {"meta", "normativa", "poligono_m", "tipos_lado", "frente", "arboles", "servidumbres", "accesos",
                  "servicios"}
TOL_M = 0.01           # un punto está "sobre" un lado o dentro del lote con esta holgura
COS_FONDO = -0.7       # un lado es fondo si su normal exterior se opone a la del frente (más de ~135°)
SEN_COLINEAL = 0.0175  # dos lados seguidos con menos de ~1° de quiebre son el mismo lado: un vértice de sobra
SEGMENTOS_CUARTO = 4   # vértices por cuarto de círculo en la zona de un árbol (16 en total)
GIRO_CALLE = 45.0      # dos lados de vía seguidos con un quiebre de esto o más son calles distintas (grados)
GIRO_ESQUINA = 60.0    # una calle que gira más que esto en total es una esquina redondeada: se parte a la mitad


def _coords(geom) -> list:
    """Vértices del anillo exterior, sin repetir el primero, redondeados a 0,01 m."""
    return [[r2(x), r2(y)] for x, y in list(geom.exterior.coords)[:-1]]


# --- validación ------------------------------------------------------------------------------------------------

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
    elif colineales := _colineales(pts):
        c.falla("poligono_m", "sin vértices en la mitad de un lado recto (quitar el vértice "
                              + ", ".join(str(i + 1) for i in colineales) + ")")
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
    if "frente" in d and not (isinstance(d["frente"], str) and tipos.get(d["frente"]) == "via"):
        c.falla("frente", "opcional: un lado L<n> de tipo via (fija el frente cuando la regla no basta)", d["frente"])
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

def _colineales(pts: list) -> list:
    """Índices de los vértices en los que el borde sigue recto (quiebre < ~1°)."""
    fuera = []
    for i, b in enumerate(pts):
        a, c = pts[i - 1], pts[(i + 1) % len(pts)]
        u, v = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1])
        nu, nv = math.hypot(*u), math.hypot(*v)
        if nu and nv and abs(u[0] * v[1] - u[1] * v[0]) / (nu * nv) < SEN_COLINEAL and u[0] * v[0] + u[1] * v[1] > 0:
            fuera.append(i)
    return fuera


def _lados(pts: list) -> dict:
    """{L<n>: LineString} del vértice n-1 al n (L1 va del primer vértice al segundo)."""
    return {f"L{i + 1}": LineString([pts[i], pts[(i + 1) % len(pts)]]) for i in range(len(pts))}


def _angulo(n) -> float:
    return math.degrees(math.atan2(n[1], n[0]))


def _giro(a, b) -> float:
    """Giro con signo (grados, -180 a 180) de la normal `a` a la `b`."""
    return (_angulo(b) - _angulo(a) + 180) % 360 - 180


def _calles(lados: list) -> list:
    """Las vías agrupadas en calles: tramos seguidos del anillo que no quiebran `GIRO_CALLE` o más; una calle que gira
    más de `GIRO_ESQUINA` en total (esquina redondeada) se parte donde el giro acumulado llega a la mitad."""
    n = len(lados)
    es_via = [x["tipo"] == "via" for x in lados]
    if all(es_via):
        corte = max(range(n), key=lambda i: abs(_giro(lados[i - 1]["_n"], lados[i]["_n"])))
    else:
        corte = next(i for i in range(n) if not es_via[i - 1])
    corridas, actual = [], []
    for k in range(n):
        x = lados[(corte + k) % n]
        if x["tipo"] == "via" and actual and abs(_giro(actual[-1]["_n"], x["_n"])) < GIRO_CALLE:
            actual.append(x)
            continue
        if actual:
            corridas.append(actual)
        actual = [x] if x["tipo"] == "via" else []
    if actual:
        corridas.append(actual)
    calles = []
    for c in corridas:
        acumulado = [0.0]
        for a, b in zip(c, c[1:]):
            acumulado.append(acumulado[-1] + _giro(a["_n"], b["_n"]))
        total = abs(acumulado[-1])
        if total > GIRO_ESQUINA + 1e-6:
            k = next(i for i, g in enumerate(acumulado) if abs(g) >= total / 2 - 1e-6)
            k = max(1, k)
            calles += [c[:k], c[k:]]
        else:
            calles.append(c)
    return calles


def _normal_media(calle: list) -> tuple:
    x = sum(t["_n"][0] * t["_largo"] for t in calle)
    y = sum(t["_n"][1] * t["_largo"] for t in calle)
    m = math.hypot(x, y) or 1.0
    return (x / m, y / m)


def _medir_lados(pts: list, tipos: dict, fijo: str | None = None,
                 esquina: str = "calle_corta") -> tuple[list, tuple, list, list, float]:
    """Lados con tipo y posición, la normal del frente, su punto de partida, los avisos y el largo de la calle.

    Las vías se agrupan en calles (`_calles`): un frente partido o curvo cuenta entero. El frente es la calle más
    corta, o la más larga con `esquina: calle_larga` (`frente_esquina` de la normativa), o la del lado `fijo`, si la
    entrada lo da; su lado es el de normal más cercana a la normal media de la
    calle, y las posiciones de los demás se miden contra esa normal media.
    """
    antihorario = Polygon(pts).exterior.is_ccw
    lados = []
    for i, de in enumerate(pts):
        a = pts[(i + 1) % len(pts)]
        lados.append({"id": f"L{i + 1}", "de": [r2(de[0]), r2(de[1])], "a": [r2(a[0]), r2(a[1])],
                      "longitud_m": r2(math.dist(de, a)), "tipo": tipos.get(f"L{i + 1}", "vecino"),
                      "_n": normal_exterior(de, a, antihorario), "_de": de, "_largo": math.dist(de, a)})

    def coseno(n, y):
        return n[0] * y["_n"][0] + n[1] * y["_n"][1]

    calles = _calles(lados)
    if fijo:
        calle = next(c for c in calles if any(x["id"] == fijo for x in c))
    else:
        signo = -1 if esquina == "calle_larga" else 1
        calle = min(calles, key=lambda c: (signo * round(sum(x["_largo"] for x in c), 2),
                                           min(lados.index(x) for x in c)))
    nf = _normal_media(calle)
    frente = next(x for x in calle if x["id"] == fijo) if fijo else min(
        calle, key=lambda x: (round(-coseno(nf, x), 6), -x["_largo"], lados.index(x)))
    avisos = []
    for x in lados:
        c = coseno(nf, x)
        if x is frente:
            x["posicion"] = "frente"
        elif c < COS_FONDO:
            x["posicion"] = "fondo"
            if x["tipo"] == "via":
                avisos.append(f"lado {x['id']}: vía opuesta al frente (lote pasante); se le aplica el retiro de fondo")
        elif x["tipo"] == "via":
            x["posicion"] = "lateral_via"        # otra vía (lote de esquina o tramo de la misma calle): su retiro
            if x in calle:
                avisos.append(f"lado {x['id']}: tramo de la calle del frente; el módulo 2 le aplica el retiro de "
                              "frente")
        else:
            x["posicion"] = "lateral"
            if c > COS_FRENTE:
                avisos.append(f"lado {x['id']}: vecino orientado hacia la calle (lote bandera o frente escalonado); "
                              "se le aplica el retiro lateral: revisar la ordenanza")
    return lados, nf, frente["_de"], avisos, sum(x["_largo"] for x in calle)


def _zonas(motivo: str, origen: str, geom, lote: Polygon) -> list:
    """Las piezas del recorte de `geom` con el lote, sin ids: una zona por pieza (un recorte en varias partes no se
    une con su envolvente convexa, que restaría terreno edificable entre ellas)."""
    recorte = geom.intersection(lote)
    piezas = [g for g in getattr(recorte, "geoms", [recorte]) if g.geom_type == "Polygon" and g.area >= 0.01]
    return [{"tipo": "no_construible", "motivo": motivo, "origen": origen,
             "area_m2": r1(g.area), "poligono_m": _coords(g)} for g in piezas]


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
    lados, nf, origen_frente, avisos, largo_calle = _medir_lados(pts, tipos, entrada.get("frente"),
                                                                  normativa.get("frente_esquina", "calle_corta"))
    fondo = max((p[0] - origen_frente[0]) * -nf[0] + (p[1] - origen_frente[1]) * -nf[1] for p in pts)
    rect = lote.minimum_rotated_rectangle
    lados_rect = [math.dist(a, b) for a, b in zip(rect.exterior.coords[:2], rect.exterior.coords[1:3])]

    margen = normativa["arboles"]["margen_raiz_m"]
    zonas = []
    for a in entrada.get("arboles") or []:
        if not a["conservar"]:
            continue
        geom = Point(a["centro_m"]).buffer(a["copa_radio_m"] + margen, quad_segs=SEGMENTOS_CUARTO)
        zs = _zonas("arbol_conservado", a["id"], geom, lote)
        if not zs:
            avisos.append(f"árbol {a['id']}: su zona queda fuera del lote (no se resta nada)")
        zonas += zs
    for s in entrada.get("servidumbres") or []:
        zs = _zonas("servidumbre", s["id"], Polygon(s["poligono_m"]), lote)
        if not zs:
            avisos.append(f"servidumbre {s['id']}: queda fuera del lote (no se resta nada)")
        zonas += zs
    zonas = [{"id": f"Z{i + 1}", **z} for i, z in enumerate(zonas)]
    avisos += [f"clave desconocida ignorada: {k}" for k in entrada if k not in CLAVES_ENTRADA]

    meta = construir_meta(esquemas.SITIO, 1, generado, entradas)
    return {
        "meta": meta,
        "normativa": entrada["normativa"],
        "lote": {"poligono_m": [[r2(x), r2(y)] for x, y in pts], "area_m2": r1(lote.area),
                 "frente_m": r2(largo_calle),
                 "fondo_m": r2(fondo), "ancho_min_m": r2(min(lados_rect))},
        "lados": [{k: v for k, v in x.items() if not k.startswith("_")} for x in lados],
        "pendiente": None,
        "zonas": zonas,
        "accesos": [{"lado": a["lado"], "punto_m": [r2(v) for v in a["punto_m"]]} for a in entrada.get("accesos") or []],
        "servicios": [{"tipo": s["tipo"], "punto_m": [r2(v) for v in s["punto_m"]]}
                      for s in entrada.get("servicios") or []],
        "advertencias": avisos,
    }
