"""Núcleo del módulo 7: filtra, puntúa y ordena las plantas, y propone factores medidos (`evaluacion@1`).

Sin I/O y sin reloj. Pasos (spec del workflow, módulo 7; decisiones 5 y 6 del plan):
1. filtro: fallas del 06 (acceso, puertas, luz, ventilación, egreso, lindero), norma del 02 (huella, índice de
   construcción, retiros), área y lado mínimos (catálogo del 04 a ejes; CRC R312 a luz libre: lado menos
   `muro_interior_m`), escalera y pasillos (R318.7 y R318.6, a luz libre), si el brief pide movilidad reducida, dormitorio y baño completo en el piso 1, y los cruces de los
   recorridos del 06; cada falla con su código, recinto y severidad: una dura y la planta no pasa, cada blanda
   (`severidad.blandas`) resta `descuento_blanda` del puntaje;
2. métricas blandas de 0 a 1 y puntaje con los pesos de `pesos_evaluacion.yaml`;
3. ranking por brief y nivel, y la mejor planta que pasa de cada grupo;
4. factores medidos por número de pisos (plantas que pasan) y la propuesta de `recalibrar` (el usuario la aplica:
   el 07 no escribe en datos/);
5. diagnóstico de los grupos sin ninguna planta que pase (qué falló y a qué módulo volver).
Fuera de la v1: costo, asoleamiento (sin norte, decisión del usuario) y DXF.
"""
from __future__ import annotations

import re
from datetime import datetime

from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from programa_34.comun import esquemas
from programa_34.comun.envolvente import validar_envolvente
from programa_34.comun.errores import Colector, ErrorValidacion, Falla
from programa_34.comun.factores import validar_factores
from programa_34.comun.meta import construir_meta
from programa_34.comun.numeros import INDICE_NIVEL, r1, r3
from programa_34.comun.plantas import pisos as pisos_de
from programa_34.comun.plantas import validar_plantas
from programa_34.comun.recalibrar import recalibrar
from programa_34.comun.codigos_falla import DEL_06
from programa_34.comun.codigos_falla import TODOS as CODIGOS
from programa_34.comun.sitio import punto
from programa_34.comun.validacion import es_entero, es_finito, es_numero, es_texto, validar_esquema

METRICAS = ("relaciones", "eficiencia", "circulacion", "ajuste_area", "compacidad", "ventilacion_cruzada", "programa",
            "distribucion", "fachadas")
OPCIONALES = ("fachadas",)          # métricas que un archivo de pesos anterior puede no tener (peso 0)
GENERADO = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
# lo que el 7 lee de `medido` del 05: (mínimo, máximo) de cada campo (null vale: sin dato)
MEDIDOS = {"circulacion_pct": (0, 100), "construida_exceso_pct": (-100, 1000),
           "relaciones_directas_cumplidas_pct": (0, 100), "muros_pct": (0, 100), "fachadas_cumplidas_pct": (0, 100)}


# --- validación ------------------------------------------------------------------------------------------------

def tipos_del_perfil(catalogo, alternativas) -> set:
    """Los tipos de recinto que puede tener una planta: los del catálogo y los fusionados de las alternativas."""
    tipos = set(catalogo.get("espacios") or {}) if isinstance(catalogo, dict) else set()
    fus = alternativas.get("fusiones") if isinstance(alternativas, dict) else None
    tipos |= {f["en"] for f in fus or [] if isinstance(f, dict) and es_texto(f.get("en"))}
    return tipos


def validar_pesos(d, archivo: str, perfil: str, tipos: set | None = None) -> list:
    """`tipos`: los tipos conocidos del perfil; si se dan, toda lista de tipos de los pesos debe estar en ellos (una
    errata apagaría una regla de norma sin aviso)."""
    c = Colector(archivo)
    if not isinstance(d, dict):
        c.falla("(raíz)", "un mapa YAML")
        return c.fallas
    validar_esquema(c, d, esquemas.PESOS_EVALUACION)
    if d.get("perfil") != perfil:
        c.falla("perfil", f"'{perfil}' (el perfil del 05)", d.get("perfil"))
    p = d.get("pesos")
    requeridas = set(METRICAS) - set(OPCIONALES)
    if not isinstance(p, dict) or not requeridas <= set(p) <= set(METRICAS):
        c.falla("pesos", f"mapa con {', '.join(sorted(requeridas))} (y opcionales {', '.join(OPCIONALES)})",
                sorted(p) if isinstance(p, dict) else p)
    else:
        for k, v in p.items():
            if not (es_numero(v) and v >= 0):
                c.falla(f"pesos.{k}", "número >= 0", v)
        if all(es_numero(v) for v in p.values()) and sum(p.values()) <= 0:
            c.falla("pesos", "al menos un peso > 0")
    n = _mapa(c, d, "normalizacion")
    for k in ("circulacion_max_pct", "circulacion_alerta_pct", "exceso_max_pct"):
        if not (es_numero(n.get(k)) and 0 < n[k] <= 100):
            c.falla(f"normalizacion.{k}", "porcentaje entre 0 (excluido) y 100", n.get(k))
    for k in ("circulacion_dura_pct", "exceso_alerta_pct"):
        if k in n and not (es_numero(n[k]) and 0 < n[k] <= 100):
            c.falla(f"normalizacion.{k}", "porcentaje entre 0 (excluido) y 100 (opcional)", n[k])
    e = n.get("eficiencia")
    if not (isinstance(e, list) and len(e) == 2 and all(es_numero(x) for x in e) and 0 <= e[0] < e[1] <= 1):
        c.falla("normalizacion.eficiencia", "[mínimo, máximo] con 0 <= mínimo < máximo <= 1", e)
    m = _mapa(c, d, "minimos")
    for k in ("habitable_area_m2", "habitable_lado_m"):
        if not (es_numero(m.get(k)) and m[k] > 0):
            c.falla(f"minimos.{k}", "número > 0", m.get(k))
    if not (isinstance(m.get("habitables"), list) and all(es_texto(x) for x in m["habitables"])):
        c.falla("minimos.habitables", "lista de tipos", m.get("habitables"))
    esc = _mapa(c, d, "escalera")
    for k in ("ancho_min_m", "largo_min_m"):
        if not (es_numero(esc.get(k)) and esc[k] > 0):
            c.falla(f"escalera.{k}", "número > 0", esc.get(k))
    circ = _mapa(c, d, "circulacion")
    if not (es_numero(circ.get("ancho_min_m")) and circ["ancho_min_m"] > 0):
        c.falla("circulacion.ancho_min_m", "número > 0", circ.get("ancho_min_m"))
    acc = _mapa(c, d, "accesibilidad")
    for k in ("dormitorios", "banos_completos"):
        if not (isinstance(acc.get(k), list) and acc[k] and all(es_texto(x) for x in acc[k])):
            c.falla(f"accesibilidad.{k}", "lista de tipos", acc.get(k))
    if not (isinstance(esc.get("tramos"), int) and esc["tramos"] in (1, 2)):
        c.falla("escalera.tramos", "1 o 2", esc.get("tramos"))
    sev = _mapa(c, d, "severidad")
    if tipos:
        listas = {"minimos.habitables": m.get("habitables"), "accesibilidad.dormitorios": acc.get("dormitorios"),
                  "accesibilidad.banos_completos": acc.get("banos_completos"),
                  "severidad.dura_por_tipo": sev.get("dura_por_tipo"),
                  "severidad.cruces.dura_en": (sev.get("cruces") or {}).get("dura_en")
                  if isinstance(sev.get("cruces"), dict) else None}
        for ruta, lista in listas.items():
            if isinstance(lista, list) and set(lista) - tipos:
                c.falla(ruta, "tipos del catálogo o de las alternativas", sorted(set(lista) - tipos, key=str))
    if not (isinstance(sev.get("blandas"), list) and all(es_texto(x) for x in sev["blandas"])):
        c.falla("severidad.blandas", "lista de códigos de falla", sev.get("blandas"))
    elif set(sev["blandas"]) - set(CODIGOS):
        c.falla("severidad.blandas", "códigos conocidos (comun/codigos_falla.py)", sorted(set(sev["blandas"]) - set(CODIGOS)))
    if not (isinstance(sev.get("dura_por_tipo", []), list) and all(es_texto(x) for x in sev.get("dura_por_tipo", []))):
        c.falla("severidad.dura_por_tipo", "lista de tipos (opcional)", sev.get("dura_por_tipo"))
    if not (es_numero(sev.get("descuento_blanda")) and 0 <= sev["descuento_blanda"] <= 1):
        c.falla("severidad.descuento_blanda", "número entre 0 y 1", sev.get("descuento_blanda"))
    cr = sev.get("cruces", {})
    if not isinstance(cr, dict):
        c.falla("severidad.cruces", "un mapa (opcional)", cr)
    else:
        dsc = cr.get("descuento", {})
        if not (isinstance(dsc, dict) and all(es_texto(k) and es_numero(v) and 0 <= v <= 1 for k, v in dsc.items())):
            c.falla("severidad.cruces.descuento", "mapa {recorrido: número entre 0 y 1}", dsc)
        if not (es_numero(cr.get("tope", 1)) and 0 <= cr.get("tope", 1) <= 1):
            c.falla("severidad.cruces.tope", "número entre 0 y 1", cr.get("tope"))
        for k in ("dura_en", "solo_blanda"):
            if not (isinstance(cr.get(k, []), list) and all(es_texto(x) for x in cr.get(k, []))):
                c.falla(f"severidad.cruces.{k}", "lista de " + ("tipos" if k == "dura_en" else "recorridos"), cr.get(k))
    for k in ("tolerancia_m2", "tolerancia_m"):
        if not (es_numero(d.get(k)) and d[k] >= 0):
            c.falla(k, "número >= 0", d.get(k))
    if not (es_numero(d.get("muro_interior_m", 0)) and 0 <= d.get("muro_interior_m", 0) <= 0.5):
        c.falla("muro_interior_m", "número entre 0 y 0,5 (opcional)", d.get("muro_interior_m"))
    return c.fallas


def _mapa(c: Colector, d: dict, clave: str) -> dict:
    v = d.get(clave)
    if not isinstance(v, dict):
        c.falla(clave, "un mapa", v)
        return {}
    return v


def _validar_aberturas(d, archivo: str) -> list:
    """Lo que el módulo 7 lee del 06: por planta, sus fallas, ventanas y cumplimiento."""
    fallas = _validar_salida(d, archivo, esquemas.ABERTURAS, 6, "plantas")
    if fallas:
        return fallas
    c = Colector(archivo)
    for i, p in enumerate(d["plantas"]):
        r = f"plantas[{i}]"
        for clave, ok, esperado in (
                ("fallas", lambda f: all(es_texto(f.get(k)) for k in ("regla", "recinto", "detalle"))
                 and f["regla"] in DEL_06, "{regla (un código de comun/codigos_falla.py), recinto, detalle}"),
                ("ventanas", lambda v: es_texto(v.get("recinto")) and punto(v.get("de_m")) and punto(v.get("a_m"))
                 and (v["de_m"][0] == v["a_m"][0] or v["de_m"][1] == v["a_m"][1]),
                 "{recinto, de_m: [x, y], a_m: [x, y]} sobre un muro horizontal o vertical"),
                ("cumplimiento", lambda x: es_texto(x.get("recinto")) and es_finito(x.get("luz_req_m2")),
                 "{recinto, luz_req_m2}"),
                ("aberturas", lambda a: isinstance(a.get("entre"), list) and len(a["entre"]) == 2
                 and all(es_texto(x) for x in a["entre"]) and es_texto(a.get("clase")), "{entre: [a, b], clase}")):
            lista = p.get(clave)
            if not isinstance(lista, list):
                c.falla(f"{r}.{clave}", "lista", lista)
                continue
            for j, x in enumerate(lista):
                if not (isinstance(x, dict) and ok(x)):
                    c.falla(f"{r}.{clave}[{j}]", esperado, x)
        rec = p.get("recorridos", [])            # opcional: 06 anteriores a la ronda 2 no lo tienen
        if not (isinstance(rec, list) and all(isinstance(x, dict) and es_texto(x.get("recorrido"))
                                               and es_texto(x.get("hacia")) and isinstance(x.get("cruza"), list)
                                               and all(es_texto(y) for y in x["cruza"]) for x in rec)):
            c.falla(f"{r}.recorridos", "lista de {recorrido, hacia, cruza: [recintos]}", rec)
    return c.fallas


def _validar_salida(d, archivo: str, esquema: str, modulo: int, lista: str) -> list:
    c = Colector(archivo)
    if not isinstance(d, dict):
        c.falla("(raíz)", "un mapa YAML")
        return c.fallas
    validar_esquema(c, d, esquema, modulo=modulo)
    if not isinstance(d.get(lista), list):
        c.falla(lista, "lista", d.get(lista))
    else:
        for i, x in enumerate(d[lista]):
            if not (isinstance(x, dict) and es_texto(x.get("id"))):
                c.falla(f"{lista}[{i}]", "un mapa con id", x)
    return c.fallas


def validar_entradas(datos: dict, archivos: dict) -> list:
    """Estructura mínima de lo que generaron los módulos 0 a 6 (cada uno ya validó lo suyo al escribirlo), y los
    campos que el módulo 7 lee de cada uno."""
    fallas = _validar_aberturas(datos["aberturas"], archivos["aberturas"])
    fallas += validar_plantas(datos["plantas"], archivos["plantas"])
    fallas += _validar_salida(datos["variantes"], archivos["variantes"], esquemas.VARIANTES, 4, "variantes")
    fallas += _validar_salida(datos["programa"], archivos["programa"], esquemas.PROGRAMA, 3, "programas")
    fallas += _validar_salida(datos["brief"], archivos["brief"], esquemas.BRIEF, 0, "briefs")
    fallas += validar_envolvente(datos["envolvente"], archivos["envolvente"])
    fallas += validar_factores(datos["factores"], archivos["factores"])
    if not fallas:
        fallas += _validar_campos_leidos(datos, archivos)
    return fallas


def _num_o_nulo(v, minimo: float = -1e9, maximo: float = 1e9) -> bool:
    return v is None or es_finito(v) and minimo <= v <= maximo


def _validar_campos_leidos(datos: dict, archivos: dict) -> list:
    """Los campos sueltos que lee el 7: medido y puntaje del 05, espacios y puntaje del 04, pisos del 03, campos
    del 00. Sin esto un texto donde va un número termina en TypeError en vez de ErrorValidacion."""
    c5, c4, c3, c0 = (Colector(archivos[k]) for k in ("plantas", "variantes", "programa", "brief"))
    for i, p in enumerate(datos["plantas"]["plantas"]):
        medido = p.get("medido") or {}
        if not isinstance(medido, dict):
            c5.falla(f"plantas[{i}].medido", "un mapa", medido)
            medido = {}
        for k, (lo, hi) in MEDIDOS.items():
            if not _num_o_nulo(medido.get(k), lo, hi):
                c5.falla(f"plantas[{i}].medido.{k}", f"número entre {lo} y {hi}, o null", medido.get(k))
        bajo = medido.get("bajo_lado_mobiliario", [])
        if not (bajo is None or isinstance(bajo, list) and all(es_texto(x) for x in bajo)):
            c5.falla(f"plantas[{i}].medido.bajo_lado_mobiliario", "lista de recintos", bajo)
        ev = p.get("evaluacion") or {}
        if not isinstance(ev, dict) or not _num_o_nulo(ev.get("puntaje"), 0, 100):
            c5.falla(f"plantas[{i}].evaluacion", "{puntaje: número entre 0 y 100 o null}", p.get("evaluacion"))
    for i, v in enumerate(datos["variantes"]["variantes"]):
        esp = v.get("espacios", [])
        if not (isinstance(esp, list) and all(isinstance(e, dict) and es_texto(e.get("id"))
                                              and _num_o_nulo(e.get("lado_min_m"), 0) for e in esp)):
            c4.falla(f"variantes[{i}].espacios", "lista de {id, lado_min_m: número o null}", esp)
        rel = v.get("relaciones", [])
        if not (isinstance(rel, list) and all(isinstance(r, list) and len(r) >= 3 and all(es_texto(x) for x in r[:3])
                                              for r in rel)):
            c4.falla(f"variantes[{i}].relaciones", "lista de [espacio, espacio, tipo]", rel)
        ev = v.get("evaluacion") or {}
        if not isinstance(ev, dict) or not _num_o_nulo(ev.get("puntaje"), 0, 100):
            c4.falla(f"variantes[{i}].evaluacion", "{puntaje: número entre 0 y 100 o null}", v.get("evaluacion"))
    for i, p in enumerate(datos["programa"]["programas"]):
        if not (p.get("pisos") is None or isinstance(p["pisos"], int) and not isinstance(p["pisos"], bool)
                and p["pisos"] >= 1):
            c3.falla(f"programas[{i}].pisos", "entero >= 1", p.get("pisos"))
    for i, b in enumerate(datos["brief"]["briefs"]):
        campos = b.get("campos", {})
        if not isinstance(campos, dict):
            c0.falla(f"briefs[{i}].campos", "un mapa", campos)
        elif "movilidad_reducida" in campos and campos["movilidad_reducida"] not in (0, 1) or isinstance(
                campos.get("movilidad_reducida"), bool):
            c0.falla(f"briefs[{i}].campos.movilidad_reducida", "0 o 1", campos.get("movilidad_reducida"))
    return c5.fallas + c4.fallas + c3.fallas + c0.fallas


def _validar_referencias(datos: dict, archivos: dict) -> list:
    """Cada planta del 05 (y cada fila de sin_planta) apunta a una variante del 04, cada variante a un programa del
    03 y cada programa a un brief del 00; cada planta del 05 tiene su fila en el 06."""
    variantes = {v["id"]: v for v in datos["variantes"]["variantes"]}
    programas = {p["id"]: p for p in datos["programa"]["programas"]}
    briefs = {b["id"] for b in datos["brief"]["briefs"]}
    p6 = {p["id"] for p in datos["aberturas"]["plantas"]}
    c5, c4, c3, c6 = (Colector(archivos[k]) for k in ("plantas", "variantes", "programa", "aberturas"))
    usadas = set()
    filas = [(f"plantas[{i}]", p, True) for i, p in enumerate(datos["plantas"]["plantas"])]
    filas += [(f"sin_planta[{i}]", s, False) for i, s in enumerate(datos["plantas"].get("sin_planta") or [])]
    for ruta, p, es_planta in filas:
        if es_planta and p["id"] not in p6:
            c6.falla("plantas", f"una fila para la planta {p['id']} del 05 (volver a correr el módulo 6)")
        if p.get("variante") not in variantes:
            c5.falla(f"{ruta}.variante", "una variante del 04", p.get("variante"))
        else:
            usadas.add(p["variante"])
    for vid in sorted(usadas):
        v = variantes[vid]
        if v.get("programa") not in programas:
            c4.falla(f"variantes.{vid}.programa", "un programa del 03", v.get("programa"))
        elif programas[v["programa"]].get("brief") not in briefs:
            c3.falla(f"programas.{v['programa']}.brief", "un brief del 00", programas[v["programa"]].get("brief"))
    return c5.fallas + c4.fallas + c3.fallas + c6.fallas


# --- geometría de una planta -----------------------------------------------------------------------------------

def _huella(piso: dict):
    """Polígono construido de un piso: la huella menos sus vacíos."""
    x, y, w, h = piso["huella_m"]
    geom = box(x, y, x + w, y + h)
    vacios = [box(v[0], v[1], v[0] + v[2], v[1] + v[3]) for v in piso.get("vacios_m") or []]
    return geom.difference(unary_union(vacios)) if vacios else geom


def _lados_de_fachada(rect: list, huella: list, tol: float = 0.01) -> int:
    """Cuántos lados distintos de la huella toca el rectángulo (2 o más: ventilación cruzada posible)."""
    x, y, w, h = rect
    hx, hy, hw, hh = huella
    return sum((abs(x - hx) <= tol, abs(x + w - hx - hw) <= tol, abs(y - hy) <= tol, abs(y + h - hy - hh) <= tol))


# --- evaluación de una planta ----------------------------------------------------------------------------------

def _fallas_planta(p5: dict, p6: dict, variante: dict, env: dict, brief: dict, pesos: dict) -> list:
    fallas = [{"codigo": f["regla"], "recinto": f["recinto"], "detalle": f["detalle"]} for f in p6["fallas"]]
    cr = pesos["severidad"].get("cruces") or {}
    tipo_de = {r["id"]: r["tipo"] for q in pisos_de(p5).values() for r in q["recintos"]}
    for r in p6.get("recorridos") or []:
        for x in r["cruza"]:
            dura = tipo_de.get(x) in (cr.get("dura_en") or []) and r["recorrido"] not in (cr.get("solo_blanda") or [])
            fallas.append({"codigo": "cruce_recorrido", "recinto": x, "recorrido": r["recorrido"],
                           "detalle": f"{r['recorrido']} hacia {r['hacia']} atraviesa {x}"
                                      + (" (recinto privado: falla dura)" if dura else ""),
                           **({"severidad": "dura"} if dura else {})})
    tol = pesos["tolerancia_m2"]
    pisos = pisos_de(p5)
    huellas = {k: _huella(q) for k, q in pisos.items()}
    garaje = sum(r["rect_m"][2] * r["rect_m"][3] for q in pisos.values() for r in q["recintos"] if r["tipo"] == "garaje")
    # norma: pisos, huella (ocupación: la proyección de todos los pisos), índice de construcción y retiros
    if len(pisos) > env["pisos_max"]:
        fallas.append({"codigo": "pisos_max", "recinto": "-", "detalle": f"{len(pisos)} pisos > {env['pisos_max']}"})
    cobertura = unary_union(list(huellas.values())).area
    if cobertura > env["huella_max_m2"] + tol:
        fallas.append({"codigo": "huella_max", "recinto": "-",
                       "detalle": f"huella {r1(cobertura)} m² > {env['huella_max_m2']} m²"})
    construida = sum(h.area for h in huellas.values())
    if not (env.get("reglas_computo") or {}).get("parqueadero_cuenta_ic", True):
        construida -= garaje
    if construida > env["area_construible_m2"] + tol:
        fallas.append({"codigo": "indice_construccion", "recinto": "-",
                       "detalle": f"construida {r1(construida)} m² > {env['area_construible_m2']} m² (IC)"})
    ppp = env.get("poligonos_por_piso_m") or {}
    for k, h in huellas.items():
        pol = ppp.get(k, ppp.get(str(k), env.get("poligono_edificable_m")))
        if pol and not Polygon(pol).buffer(0.01).contains(h):
            fallas.append({"codigo": "retiros", "recinto": "-", "detalle": f"la huella del piso {k} sale del polígono edificable"})
    # área y lado mínimos: catálogo (lado_min_m del 04) y R312 (antes R304) en habitables
    lado_min = {e["id"]: e.get("lado_min_m") for e in variante.get("espacios") or []}
    m, tm = pesos["minimos"], pesos["tolerancia_m"]
    t = pesos.get("muro_interior_m", 0)         # los mínimos de norma van a luz libre; el 05 dibuja a ejes
    duros = set(pesos["severidad"].get("dura_por_tipo") or [])
    for q in pisos.values():
        for r in q["recintos"]:
            corto = min(r["rect_m"][2], r["rect_m"][3])
            libre, area = r3(corto - t), (r["rect_m"][2] - t) * (r["rect_m"][3] - t)
            minimo = lado_min.get(r["id"])
            if es_numero(minimo) and corto < minimo - tm:
                fallas.append({"codigo": "lado_catalogo", "recinto": r["id"],
                               "detalle": f"lado {corto} m < {minimo} m (catálogo)",
                               **({"severidad": "dura"} if r["tipo"] in duros else {})})
            if r["tipo"] in m["habitables"]:
                if area < m["habitable_area_m2"] - pesos["tolerancia_m2"]:
                    fallas.append({"codigo": "area_min", "recinto": r["id"],
                                   "detalle": f"{r1(area)} m² libres < {m['habitable_area_m2']} m² (R312.1)"})
                if libre < m["habitable_lado_m"] - tm:
                    fallas.append({"codigo": "lado_min", "recinto": r["id"],
                                   "detalle": f"lado libre {libre} m < {m['habitable_lado_m']} m (R312.2)"})
        ancho_circ = pesos["circulacion"]["ancho_min_m"]
        for tr in q["circulacion"]["rects_m"]:
            if min(tr[2], tr[3]) - t < ancho_circ - tm:
                fallas.append({"codigo": "pasillo", "recinto": q["circulacion"]["id"],
                               "detalle": f"tramo de {r3(min(tr[2], tr[3]) - t)} m libres < {ancho_circ} m (R318.6)"})
    # lo que el 05 ya midió y un arquitecto castiga (blandas)
    medido = p5.get("medido") or {}
    negativas = {frozenset(r[:2]) for r in variante.get("relaciones") or [] if r[2] == "negativa"}
    vistas = set()
    for a in p6.get("aberturas") or []:
        par = frozenset(a.get("entre") or [])
        if par in negativas and par not in vistas:          # un muro sin abertura no molesta (y agrupa húmedos)
            vistas.add(par)
            fallas.append({"codigo": "negativa_adyacente", "recinto": "|".join(sorted(par)),
                           "detalle": f"relación negativa del 04 con {a.get('clase')} entre los dos (06)"})
    for rid in medido.get("bajo_lado_mobiliario") or []:
        fallas.append({"codigo": "bajo_mobiliario", "recinto": rid,
                       "detalle": "lado menor que el mínimo de su mobiliario (05)"})
    tope = pesos["normalizacion"].get("circulacion_dura_pct")
    if es_numero(tope) and es_numero(medido.get("circulacion_pct")) and medido["circulacion_pct"] > tope:
        fallas.append({"codigo": "circulacion_excesiva", "recinto": "-",
                       "detalle": f"circulación {medido['circulacion_pct']} % > {tope} % (volver al módulo 5)"})
    # escalera: en todos los pisos, apilada y con ancho para sus tramos
    if len(pisos) > 1:
        esc = {k: [r["rect_m"] for r in q["recintos"] if r["tipo"] == "escalera"] for k, q in pisos.items()}
        e = pesos["escalera"]
        if not all(esc.values()):
            fallas.append({"codigo": "escalera", "recinto": "-", "detalle": "falta la escalera en algún piso"})
        elif any(esc[k][0] != esc[min(esc)][0] for k in esc):
            fallas.append({"codigo": "escalera", "recinto": "-", "detalle": "la escalera no está apilada entre pisos"})
        elif min(esc[min(esc)][0][2:]) - t < e["ancho_min_m"] * e["tramos"] - tm:
            fallas.append({"codigo": "escalera", "recinto": "-",
                           "detalle": f"ancho libre menor que {e['tramos']} × {e['ancho_min_m']} m (R318.7)"})
        elif max(esc[min(esc)][0][2:]) < e["largo_min_m"] - tm:
            fallas.append({"codigo": "escalera", "recinto": "-",
                           "detalle": f"largo menor que {e['largo_min_m']} m (huellas, contrahuellas y descanso, R318)"})
    # accesibilidad: con movilidad reducida, dormitorio y baño completo en el piso 1
    if (brief.get("campos") or {}).get("movilidad_reducida") == 1:
        tipos1 = {r["tipo"] for r in pisos[min(pisos)]["recintos"]}
        acc = pesos["accesibilidad"]
        if not (tipos1 & set(acc["dormitorios"]) and tipos1 & set(acc["banos_completos"])):
            fallas.append({"codigo": "accesibilidad", "recinto": "-",
                           "detalle": "movilidad reducida sin dormitorio y baño completo en el piso 1"})
    return fallas


def _metricas(p5: dict, p6: dict, variante: dict, pesos: dict) -> dict:
    """Métricas de 0 a 1 de una planta; además eficiencia, circulación y muros en % (para los factores)."""
    n = pesos["normalizacion"]
    pisos = pisos_de(p5)
    huellas = {k: _huella(q) for k, q in pisos.items()}
    garaje = sum(r["rect_m"][2] * r["rect_m"][3] for q in pisos.values() for r in q["recintos"] if r["tipo"] == "garaje")
    recintos = sum(r["rect_m"][2] * r["rect_m"][3] for q in pisos.values() for r in q["recintos"] if r["tipo"] != "garaje")
    construida = sum(h.area for h in huellas.values()) - garaje
    eficiencia = recintos / construida if construida > 0 else 0.0
    e0, e1 = n["eficiencia"]
    total = sum(h.area for h in huellas.values())
    compacidad = sum(16 * h.area / h.length ** 2 * h.area for h in huellas.values()) / total if total else 0.0
    habitables = {c["recinto"] for c in p6["cumplimiento"] if c["luz_req_m2"] > 0}
    cruzada = (sum(1 for k, q in pisos.items() for r in q["recintos"] if r["id"] in habitables
                   and _lados_de_fachada(r["rect_m"], q["huella_m"]) >= 2) / len(habitables)) if habitables else 0.0
    medido = p5.get("medido") or {}
    crudo = {
        "relaciones": (medido.get("relaciones_directas_cumplidas_pct") or 0) / 100,
        "eficiencia": (eficiencia - e0) / (e1 - e0),
        "circulacion": 1 - (medido.get("circulacion_pct") or 0) / n["circulacion_max_pct"],
        "ajuste_area": 1 - max(0.0, medido.get("construida_exceso_pct") or 0) / n["exceso_max_pct"],
        "compacidad": compacidad,
        "ventilacion_cruzada": cruzada,
        "programa": ((variante.get("evaluacion") or {}).get("puntaje") or 0) / 100,
        "distribucion": ((p5.get("evaluacion") or {}).get("puntaje") or 0) / 100,
        "fachadas": (medido.get("fachadas_cumplidas_pct") or 0) / 100,
    }
    salida = {k: r3(min(1.0, max(0.0, v))) for k, v in crudo.items()}
    salida.update(eficiencia_pct=r1(100 * eficiencia), circulacion_pct=medido.get("circulacion_pct"),
                  muros_pct=medido.get("muros_pct"), construida_exceso_pct=medido.get("construida_exceso_pct"))
    return salida


def _fecha_ok(generado) -> bool:
    if not (isinstance(generado, str) and GENERADO.fullmatch(generado)):
        return False
    try:
        datetime.strptime(generado, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return False
    return True


def _descuento(fallas: list, descuento: float, cruces: dict) -> float:
    """Lo que restan las blandas: los cruces según su recorrido (con tope), las demás `descuento` cada una."""
    por_recorrido, tope = cruces.get("descuento") or {}, cruces.get("tope", 1.0)
    de_cruces = sum(por_recorrido.get(f.get("recorrido"), descuento) for f in fallas
                    if f["severidad"] == "blanda" and f["codigo"] == "cruce_recorrido")
    otras = sum(descuento for f in fallas if f["severidad"] == "blanda" and f["codigo"] != "cruce_recorrido")
    return min(de_cruces, tope) + otras


def _alertas(fila: dict, n: dict) -> list:
    """Por qué conviene volver al 05 aunque la planta gane su grupo (decisión 17)."""
    salida = []
    circ, exceso = fila["metricas"]["circulacion_pct"], fila["metricas"]["construida_exceso_pct"]
    if es_numero(circ) and circ > n["circulacion_alerta_pct"]:
        salida.append(f"circulación {circ} % > {n['circulacion_alerta_pct']} %")
    if es_numero(exceso) and "exceso_alerta_pct" in n and exceso > n["exceso_alerta_pct"]:
        salida.append(f"construida {exceso} % sobre el programa > {n['exceso_alerta_pct']} %")
    return salida


def evaluar(datos: dict, generado: str, entradas: dict, archivos: dict) -> dict:
    """El contenido de 07_evaluacion.yaml.

    `datos` = {aberturas (06), plantas (05), variantes (04), programa (03), envolvente (02), brief (00), pesos,
    factores}. Lanza ErrorValidacion con todas las fallas de las entradas.
    """
    perfil = datos["plantas"].get("perfil") if isinstance(datos["plantas"], dict) else None
    tipos = tipos_del_perfil(datos.get("catalogo"), datos.get("alternativas"))
    fallas = validar_entradas(datos, archivos) + validar_pesos(datos["pesos"], archivos["pesos"], perfil, tipos)
    if not _fecha_ok(generado):
        fallas.append(Falla("--generado", "generado", "fecha ISO AAAA-MM-DDTHH:MM:SSZ", generado))
    if fallas:
        raise ErrorValidacion(fallas)
    fallas = _validar_referencias(datos, archivos)
    if fallas:
        raise ErrorValidacion(fallas)
    pesos = datos["pesos"]
    p6 = {p["id"]: p for p in datos["aberturas"]["plantas"]}
    variantes = {v["id"]: v for v in datos["variantes"]["variantes"]}
    programas = {p["id"]: p for p in datos["programa"]["programas"]}
    briefs = {b["id"]: b for b in datos["brief"]["briefs"]}

    w = {k: pesos["pesos"].get(k, 0) for k in METRICAS}
    suma_w = sum(w.values())
    blandas, descuento = set(pesos["severidad"]["blandas"]), pesos["severidad"]["descuento_blanda"]
    cruces = pesos["severidad"].get("cruces") or {}
    filas = []
    for p in datos["plantas"]["plantas"]:
        variante = variantes[p["variante"]]
        prog = programas[variante["programa"]]
        brief = briefs[prog["brief"]]
        fallas_p = _fallas_planta(p, p6[p["id"]], variante, datos["envolvente"], brief, pesos)
        for f in fallas_p:
            sev = f.pop("severidad", None)
            f["severidad"] = sev or ("blanda" if f["codigo"] in blandas else "dura")
        metricas = _metricas(p, p6[p["id"]], variante, pesos)
        pasa = not any(f["severidad"] == "dura" for f in fallas_p)
        resta = _descuento(fallas_p, descuento, cruces)
        score = r3(max(0.0, sum(metricas[k] * w[k] for k in METRICAS) / suma_w - resta)) if pasa else None
        filas.append({"planta": p["id"], "brief": prog.get("brief"), "pisos": prog.get("pisos"),
                      "nivel": prog.get("nivel"), "pasa": pasa, "score": score, "fallas": fallas_p,
                      "metricas": metricas})
    filas.sort(key=lambda f: (str(f["brief"]), INDICE_NIVEL.get(f["nivel"], 9), not f["pasa"],
                              -(f["score"] or 0), f["planta"]))

    grupos = {}
    for f in filas:
        grupos.setdefault((f["brief"], f["nivel"]), []).append(f)
    mejores, diagnostico = [], []
    sin_planta = {}
    for s in datos["plantas"].get("sin_planta") or []:
        prog = programas[variantes[s["variante"]]["programa"]]
        sin_planta[(prog.get("brief"), prog.get("nivel"))] = sin_planta.get((prog.get("brief"), prog.get("nivel")), 0) + 1
    claves = sorted(set(grupos) | set(sin_planta), key=lambda k: (str(k[0]), INDICE_NIVEL.get(k[1], 9)))
    for k in claves:
        g = grupos.get(k, [])
        buenas = [f for f in g if f["pasa"]]
        if buenas:
            mejores.append({"brief": k[0], "nivel": k[1], "planta": buenas[0]["planta"], "pisos": buenas[0]["pisos"],
                            "score": buenas[0]["score"], "alertas": _alertas(buenas[0], pesos["normalizacion"])})
            continue
        conteo = {}
        for f in g:
            for x in f["fallas"]:
                conteo[x["codigo"]] = conteo.get(x["codigo"], 0) + 1
        diagnostico.append({"brief": k[0], "nivel": k[1], "plantas": len(g), "sin_planta_05": sin_planta.get(k, 0),
                            "fallas_por_codigo": dict(sorted(conteo.items(), key=lambda t: (-t[1], t[0]))),
                            "volver_a": 5 if g else 4})

    # los factores medidos salen de las plantas que pasan y no tienen circulación excesiva (no se legitima un
    # pasillo de más en la próxima estimación del programa)
    alerta = pesos["normalizacion"]["circulacion_alerta_pct"]
    altas = [f["planta"] for f in filas if (f["metricas"]["circulacion_pct"] or 0) > alerta]
    advertencias = [f"{len(altas)} plantas con circulación > {alerta} % (volver al módulo 5; no entran en los "
                    f"factores medidos): {', '.join(altas)}"] if altas else []
    sin_dato = [f["planta"] for f in filas if f["metricas"]["circulacion_pct"] is None]
    if sin_dato:
        advertencias.append(f"{len(sin_dato)} plantas sin circulacion_pct en el 05 (la métrica de circulación vale "
                            f"1 y no entran en los factores medidos): {', '.join(sin_dato)}")
    mediciones = [{"pisos": f["pisos"], "muros_pct": f["metricas"]["muros_pct"],
                   "circulacion_pct": f["metricas"]["circulacion_pct"]}
                  for f in filas if f["pasa"] and f["metricas"]["muros_pct"] is not None
                  and f["metricas"]["circulacion_pct"] is not None and f["pisos"] is not None
                  and f["metricas"]["circulacion_pct"] <= alerta]
    medidos = []
    for pisos in sorted({m["pisos"] for m in mediciones}):
        filas_p = [m for m in mediciones if m["pisos"] == pisos]
        medidos.append({"pisos": pisos, "muros_pct": r3(sum(m["muros_pct"] for m in filas_p) / len(filas_p)),
                        "circulacion_pct": r3(sum(m["circulacion_pct"] for m in filas_p) / len(filas_p)),
                        "plantas_usadas": len(filas_p)})
    propuesta = recalibrar(datos["factores"], mediciones, generado[:10])
    nuevos = propuesta["historial"][len(datos["factores"].get("historial") or []):]

    return {
        "meta": construir_meta(esquemas.EVALUACION, 7, generado, entradas),
        "perfil": perfil,
        "resumen": {"plantas": len(filas), "pasan": sum(1 for f in filas if f["pasa"]),
                    "no_pasan": sum(1 for f in filas if not f["pasa"]), "grupos_sin_planta": len(diagnostico)},
        "mejores": mejores,
        "ranking": filas,
        "factores_medidos": medidos,
        "factores_propuestos": {"cambios": nuevos,
                                "nota": "propuesta: no se aplica sola; el usuario la copia a factores.yaml"},
        "diagnostico": diagnostico,
        "advertencias": advertencias,
    }
