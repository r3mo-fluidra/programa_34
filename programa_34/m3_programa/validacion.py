"""Validación de las cuatro entradas del módulo 3.

Cada función devuelve la lista de fallas (no lanza); `validar_entradas` junta las de
todos los archivos y lanza `ErrorValidacion` una sola vez con todas.
"""
from __future__ import annotations

from programa_34.comun import esquemas
from programa_34.comun.errores import Colector, ErrorValidacion, Falla
from programa_34.comun.catalogo import validar_catalogo
from programa_34.comun.validacion import agregar, en, textos, validar_esquema
from programa_34.comun.validacion import es_entero as _ent
from programa_34.comun.validacion import es_numero as _num


def campos_de_brief_usados(catalogo: dict) -> list[tuple[str, str]]:
    """(campo del brief, ruta en el catálogo) que el catálogo lee del brief."""
    usados = []
    espacios = catalogo.get("espacios") if isinstance(catalogo, dict) else None
    for eid, e in (espacios if isinstance(espacios, dict) else {}).items():
        if not isinstance(e, dict):
            continue
        for clave in ("cantidad", "activa", "planta_si", "nucleo"):
            v = e.get(clave)
            if isinstance(v, dict) and isinstance(v.get("campo"), str):
                usados.append((v["campo"], f"espacios.{eid}.{clave}.campo"))
    return usados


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
