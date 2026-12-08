"""Validación de las cuatro entradas del módulo 3.

Cada función devuelve la lista de fallas (no lanza); `validar_entradas` junta las de
todos los archivos y lanza `ErrorValidacion` una sola vez con todas.
"""
from __future__ import annotations

from programa_34.comun import esquemas
from programa_34.comun.errores import Colector, ErrorValidacion, Falla
from programa_34.comun.validacion import PASOS, PLANTAS, RELACIONES, ZONAS, agregar, en, textos, validar_esquema
from programa_34.comun.validacion import es_entero as _ent
from programa_34.comun.validacion import es_numero as _num
from programa_34.m3_programa.modelos import (NIVELES, POR_DEFECTO_ESPACIO, dependencias_de, es_en_todas,
                                             orden_topologico)

def campos_de_brief_usados(catalogo: dict) -> list[tuple[str, str]]:
    """(campo del brief, ruta en el catálogo) que el catálogo lee del brief."""
    usados = []
    espacios = catalogo.get("espacios") if isinstance(catalogo, dict) else None
    for eid, e in (espacios if isinstance(espacios, dict) else {}).items():
        if not isinstance(e, dict):
            continue
        for clave in ("cantidad", "activa", "planta_si"):
            v = e.get(clave)
            if isinstance(v, dict) and isinstance(v.get("campo"), str):
                usados.append((v["campo"], f"espacios.{eid}.{clave}.campo"))
    return usados


def _parametros(c: Colector, p) -> None:
    if not isinstance(p, dict):
        c.falla("parametros", "un mapa")
        p = {}
    if not (_num(p.get("ancho_pasillo_m")) and p.get("ancho_pasillo_m") >= 0):
        c.falla("parametros.ancho_pasillo_m", "número >= 0", p.get("ancho_pasillo_m"))
    umb = p.get("umbral_prioridad")
    if not isinstance(umb, dict):
        c.falla("parametros.umbral_prioridad", "mapa {min, opt, max}", umb)
    else:
        for n in NIVELES:
            if n not in umb or not (umb[n] is None or _ent(umb[n])):
                c.falla(f"parametros.umbral_prioridad.{n}", "entero o null", umb.get(n))
    if not (_ent(p.get("ancho_haz")) and p.get("ancho_haz") >= 1):
        c.falla("parametros.ancho_haz", "entero >= 1", p.get("ancho_haz"))
    if not (_ent(p.get("max_opcionales_completa")) and p.get("max_opcionales_completa") >= 0):
        c.falla("parametros.max_opcionales_completa", "entero >= 0", p.get("max_opcionales_completa"))
    if not _num(p.get("peso_afinidad")):
        c.falla("parametros.peso_afinidad", "número", p.get("peso_afinidad"))
    vr = p.get("valor_relacion")
    if not isinstance(vr, dict) or set(vr) != RELACIONES or not all(_num(x) for x in vr.values()):
        c.falla("parametros.valor_relacion", f"números para {sorted(RELACIONES)}", vr)


def _norma(c: Colector, norma) -> dict:
    """Valida norma_minimos y la devuelve como mapa (vacío si falta o está mal)."""
    if norma is not None and not isinstance(norma, dict):
        c.falla("norma_minimos", "un mapa", norma)
        norma = None
    norma = norma or {}
    for campo in ("area_habitable_m2", "lado_habitable_m", "ancho_pasillo_m", "ancho_escalera_m"):
        if campo in norma and not _num(norma[campo]):
            c.falla(f"norma_minimos.{campo}", "número", norma[campo])
    return norma


def _espacio(c: Colector, eid: str, e: dict, ids: set, norma: dict) -> list[str]:
    """Valida un espacio y devuelve sus dependencias válidas (para buscar ciclos)."""
    r = f"espacios.{eid}"
    if not en(e.get("zona"), ZONAS):
        c.falla(f"{r}.zona", f"uno de {sorted(ZONAS)}", e.get("zona"))
    a = e.get("area_m2")
    if not (isinstance(a, list) and len(a) == 3 and all(_num(x) for x in a)):
        c.falla(f"{r}.area_m2", "lista [min, opt, max] de números", a)
        a = None
    elif not (0 < a[0] <= a[1] <= a[2]):
        c.falla(f"{r}.area_m2", "0 < min <= opt <= max", a)
    if not (_num(e.get("lado_min_m")) and e.get("lado_min_m") > 0):
        c.falla(f"{r}.lado_min_m", "número > 0", e.get("lado_min_m"))
    if not en(e.get("paso"), PASOS):
        c.falla(f"{r}.paso", f"uno de {sorted(PASOS)}", e.get("paso"))
    mpq = e.get("misma_planta_que")
    if mpq is not None and not en(mpq, ids):
        c.falla(f"{r}.misma_planta_que", "id de un espacio del catálogo", mpq)
    if mpq is None and not en(e.get("planta"), PLANTAS):
        c.falla(f"{r}.planta", f"uno de {sorted(PLANTAS)} (o misma_planta_que)", e.get("planta"))
    elif mpq is not None and e.get("planta") is not None and not en(e.get("planta"), PLANTAS):
        c.falla(f"{r}.planta", f"uno de {sorted(PLANTAS)}", e.get("planta"))
    ps = e.get("planta_si")
    if ps is not None and not (isinstance(ps, dict) and isinstance(ps.get("campo"), str)
                               and "valor" in ps and en(ps.get("planta"), PLANTAS - {"todas"})):
        c.falla(f"{r}.planta_si", "{campo, valor, planta} con planta baja | alta | cualquiera", ps)
    for campo in ("nucleo", "habitable", "computa_util"):
        if campo in e and not isinstance(e[campo], bool):
            c.falla(f"{r}.{campo}", "true o false", e[campo])
    for campo in ("nucleo_desde_pisos", "existe_desde_pisos"):
        if e.get(campo) is not None and not (_ent(e[campo]) and e[campo] >= 1):
            c.falla(f"{r}.{campo}", "entero >= 1", e[campo])
    cant = e.get("cantidad", POR_DEFECTO_ESPACIO["cantidad"])
    if isinstance(cant, dict):
        if not (isinstance(cant.get("campo"), str) and _ent(cant.get("min")) and _ent(cant.get("max"))
                and 0 <= cant["min"] <= cant["max"]):
            c.falla(f"{r}.cantidad", "{campo, min, max} con 0 <= min <= max enteros", cant)
    elif not (_ent(cant) and cant >= 0):
        c.falla(f"{r}.cantidad", "entero >= 0 o {campo, min, max}", cant)
    req = e.get("requiere", [])
    if not isinstance(req, list):
        c.falla(f"{r}.requiere", "lista de ids", req)
        req = []
    for x in req:
        if not en(x, ids):
            c.falla(f"{r}.requiere", "ids de espacios del catálogo", x)
        if x == eid:
            c.falla(f"{r}.requiere", "no requerirse a sí mismo", x)
    if not (_ent(e.get("prioridad")) and 1 <= e.get("prioridad") <= 10):
        c.falla(f"{r}.prioridad", "entero entre 1 y 10", e.get("prioridad"))
    act = e.get("activa", POR_DEFECTO_ESPACIO["activa"])
    if not (isinstance(act, bool) or (isinstance(act, dict) and isinstance(act.get("campo"), str)
                                      and _num(act.get("min")))):
        c.falla(f"{r}.activa", "true, false o {campo, min}", act)
    if e.get("cuenta_como") is not None and not isinstance(e.get("cuenta_como"), str):
        c.falla(f"{r}.cuenta_como", "texto", e.get("cuenta_como"))
    _norma_del_espacio(c, r, e, a, mpq, norma)
    return dependencias_de([x for x in req if en(x, ids)], mpq if en(mpq, ids) else None)


def _norma_del_espacio(c: Colector, r: str, e: dict, a, mpq, norma: dict) -> None:
    """Mínimos de la norma del perfil: habitables y lo que ocupa todas las plantas."""
    if e.get("habitable") is True and a is not None:
        amin, lmin = norma.get("area_habitable_m2"), norma.get("lado_habitable_m")
        if _num(amin) and a[0] < amin:
            c.falla(f"{r}.area_m2[0]", f">= {amin} m² (norma_minimos.area_habitable_m2) por ser habitable", a[0])
        if _num(lmin) and _num(e.get("lado_min_m")) and e["lado_min_m"] < lmin:
            c.falla(f"{r}.lado_min_m", f">= {lmin} m (norma_minimos.lado_habitable_m) por ser habitable",
                    e["lado_min_m"])
    if es_en_todas(e.get("planta"), mpq):
        aesc = norma.get("ancho_escalera_m")
        if _num(aesc) and _num(e.get("lado_min_m")) and e["lado_min_m"] < aesc:
            c.falla(f"{r}.lado_min_m", f">= {aesc} m (norma_minimos.ancho_escalera_m) por ocupar todas las plantas",
                    e["lado_min_m"])


def _relaciones(c: Colector, rels, ids: set) -> None:
    if not isinstance(rels, list):
        c.falla("relaciones", "lista de [a, b, tipo]", rels)
        rels = []
    vistos = set()
    for i, rel in enumerate(rels):
        if not (isinstance(rel, list) and len(rel) == 3):
            c.falla(f"relaciones[{i}]", "[a, b, tipo]", rel)
            continue
        a_, b_, t_ = rel
        if not en(a_, ids) or not en(b_, ids):
            c.falla(f"relaciones[{i}]", "ids de espacios del catálogo", rel)
        if a_ == b_:
            c.falla(f"relaciones[{i}]", "dos tipos distintos", rel)
        if not en(t_, RELACIONES):
            c.falla(f"relaciones[{i}][2]", f"uno de {sorted(RELACIONES)}", t_)
        if not (isinstance(a_, str) and isinstance(b_, str)):
            continue
        par = frozenset((a_, b_))
        if par in vistos:
            c.falla(f"relaciones[{i}]", "un solo valor por par de tipos", rel)
        vistos.add(par)


def validar_catalogo(d, archivo: str) -> list[Falla]:
    c = Colector(archivo)
    if not isinstance(d, dict):
        c.falla("(raíz)", "un mapa YAML", type(d).__name__)
        return c.fallas
    validar_esquema(c, d, esquemas.CATALOGO)
    if not isinstance(d.get("perfil"), str) or not d.get("perfil"):
        c.falla("perfil", "texto con el nombre del perfil", d.get("perfil"))
    _parametros(c, d.get("parametros"))
    norma = _norma(c, d.get("norma_minimos"))

    espacios = d.get("espacios")
    if not isinstance(espacios, dict) or not espacios:
        c.falla("espacios", "un mapa no vacío de espacios")
        return c.fallas
    ids = set(espacios)
    dependencias: dict[str, list[str]] = {}
    for eid, e in espacios.items():
        if not isinstance(e, dict):
            c.falla(f"espacios.{eid}", "un mapa con los campos del espacio", e)
            continue
        dependencias[eid] = _espacio(c, eid, e, ids, norma)
    _, ciclo = orden_topologico(dependencias)
    if ciclo:
        c.falla("espacios.*.requiere / misma_planta_que", "dependencias sin ciclos", sorted(ciclo))
    _relaciones(c, d.get("relaciones") or [], ids)
    return c.fallas


def validar_factores(d, archivo: str) -> list[Falla]:
    c = Colector(archivo)
    validar_esquema(c, d, esquemas.FACTORES)
    if not isinstance(d, dict) or not isinstance(d.get("factores"), dict) or not d["factores"]:
        c.falla("factores", "mapa {pisos: {muros_pct, circulacion_pct}}")
        return c.fallas
    for k, v in d["factores"].items():
        if not (_ent(k) and k >= 1):
            c.falla(f"factores.{k}", "clave entera >= 1 (número de pisos)", k)
        if not isinstance(v, dict):
            c.falla(f"factores.{k}", "mapa {muros_pct, circulacion_pct}", v)
            continue
        m, ci = v.get("muros_pct"), v.get("circulacion_pct")
        if not (_num(m) and _num(ci) and m >= 0 and ci >= 0 and m + ci < 100):
            c.falla(f"factores.{k}", "muros_pct y circulacion_pct >= 0 con suma < 100", v)
    return c.fallas


def validar_brief(d, archivo: str) -> list[Falla]:
    c = Colector(archivo)
    if not isinstance(d, dict):
        c.falla("(raíz)", "un mapa YAML")
        return c.fallas
    validar_esquema(c, d, esquemas.BRIEF)
    if not isinstance(d.get("perfil"), str) or not d.get("perfil"):
        c.falla("perfil", "texto con el perfil (carpeta datos/perfiles/<perfil>/)", d.get("perfil"))
    briefs = d.get("briefs")
    if not isinstance(briefs, list) or not briefs:
        c.falla("briefs", "lista no vacía de briefs", briefs)
        return c.fallas
    ids = set()
    for i, b in enumerate(briefs):
        r = f"briefs[{i}]"
        if not isinstance(b, dict):
            c.falla(r, "un mapa", b)
            continue
        if not isinstance(b.get("id"), str) or not b.get("id"):
            c.falla(f"{r}.id", "texto", b.get("id"))
        elif b["id"] in ids:
            c.falla(f"{r}.id", "id único", b["id"])
        agregar(ids, b.get("id"))
        campos = b.get("campos")
        if not isinstance(campos, dict):
            c.falla(f"{r}.campos", "mapa de campos numéricos", campos)
        else:
            for k, v in campos.items():
                if not _num(v):
                    c.falla(f"{r}.campos.{k}", "número", v)
        for lista in ("forzar", "excluir"):
            if not isinstance(b.get(lista, []) or [], list):
                c.falla(f"{r}.{lista}", "lista de ids", b.get(lista))
        comunes = textos(b.get("forzar")) & textos(b.get("excluir"))
        if comunes:
            c.falla(f"{r}.forzar / excluir", "un tipo no puede estar en forzar y excluir a la vez", sorted(comunes))
        if "presupuesto_construida_m2" in b:
            c.falla(f"{r}.presupuesto_construida_m2", "tope_construida_m2 (renombrado en brief@3)")
        tope = b.get("tope_construida_m2")
        if tope is not None and not (_num(tope) and tope > 0):
            c.falla(f"{r}.tope_construida_m2", "null o número > 0", tope)
    return c.fallas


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
    ex = d.get("exigencias") or {}
    if not isinstance(ex, dict):
        c.falla("exigencias", "un mapa", ex)
        ex = {}
    if "parqueaderos_min" in ex and not (_ent(ex["parqueaderos_min"]) and ex["parqueaderos_min"] >= 0):
        c.falla("exigencias.parqueaderos_min", "entero >= 0", ex["parqueaderos_min"])
    return c.fallas


def _poligono_ok(pol) -> bool:
    return (isinstance(pol, list) and len(pol) >= 3
            and all(isinstance(p, list) and len(p) == 2 and all(_num(x) for x in p) for p in pol))


def validar_cruzado(brief: dict, envolvente: dict, catalogo: dict, factores: dict,
                    archivos: dict) -> list[Falla]:
    """Reglas que cruzan archivos: perfil, ids de forzar/excluir, campos del brief, factores por piso."""
    fallas: list[Falla] = []
    brief = brief if isinstance(brief, dict) else {}
    perfil = brief.get("perfil")
    for nombre, d in (("catalogo", catalogo), ("factores", factores)):
        if isinstance(d, dict) and d.get("perfil") != perfil:
            fallas.append(Falla(archivos[nombre], "perfil", f"'{perfil}' (el perfil del brief)", d.get("perfil")))
    espacios = catalogo.get("espacios") if isinstance(catalogo, dict) else None
    ids = set(espacios) if isinstance(espacios, dict) else set()
    usados = campos_de_brief_usados(catalogo)
    briefs = brief.get("briefs")
    for i, b in enumerate(briefs if isinstance(briefs, list) else []):
        if not isinstance(b, dict):
            continue
        for lista in ("forzar", "excluir"):
            for x in b.get(lista) if isinstance(b.get(lista), list) else []:
                if not en(x, ids):
                    fallas.append(Falla(archivos["brief"], f"briefs[{i}].{lista}", "id de un espacio del catálogo", x))
        campos = b.get("campos") if isinstance(b.get("campos"), dict) else {}
        for campo, ruta in usados:
            if campo not in campos:
                fallas.append(Falla(archivos["brief"], f"briefs[{i}].campos.{campo}",
                                    f"número (lo usa {ruta} del catálogo)"))
    if isinstance(envolvente, dict) and _ent(envolvente.get("pisos_max")) and isinstance(factores, dict) \
            and isinstance(factores.get("factores"), dict):
        for pisos in range(1, envolvente["pisos_max"] + 1):
            if pisos not in factores["factores"]:
                fallas.append(Falla(archivos["factores"], f"factores.{pisos}",
                                    f"factores para {pisos} piso(s) (pisos_max de la envolvente)"))
    return fallas


def validar_entradas(brief: dict, envolvente: dict, catalogo: dict, factores: dict,
                     archivos: dict) -> None:
    """Valida todo y lanza `ErrorValidacion` con todas las fallas juntas.

    `archivos` = {brief, envolvente, catalogo, factores} -> ruta para los mensajes.
    """
    fallas = (validar_brief(brief, archivos["brief"])
              + validar_envolvente(envolvente, archivos["envolvente"])
              + validar_catalogo(catalogo, archivos["catalogo"])
              + validar_factores(factores, archivos["factores"]))
    fallas += validar_cruzado(brief, envolvente, catalogo, factores, archivos)
    if fallas:
        raise ErrorValidacion(fallas)
