"""Validación de las entradas del módulo 4: 03_programa.yaml y el catálogo del perfil.

Cada función devuelve la lista de fallas (no lanza); `validar_entradas` junta las de
los dos archivos y lanza `ErrorValidacion` una sola vez con todas.
"""
from __future__ import annotations

from programa_34.comun.errores import Colector, ErrorValidacion, Falla
from programa_34.comun.validacion import PASOS, PLANTAS, RELACIONES, ZONAS
from programa_34.comun.validacion import es_entero as _ent
from programa_34.comun.validacion import es_numero as _num
from programa_34.comun.validacion import es_texto as _texto
from programa_34.m4_variantes.modelos import NIVELES


def _relacion_valida(rel, ids: set) -> bool:
    """[a, b, tipo] con dos ids distintos de `ids` y un tipo de relación conocido."""
    return (isinstance(rel, list) and len(rel) == 3 and rel[0] in ids and rel[1] in ids
            and rel[0] != rel[1] and rel[2] in RELACIONES)


def validar_catalogo(d, archivo: str) -> list[Falla]:
    """Revisa `espacios` y `relaciones` (lo que usa un intercambio) y la sección `alternativas`."""
    c = Colector(archivo)
    if not isinstance(d, dict):
        c.falla("(raíz)", "un mapa YAML", type(d).__name__)
        return c.fallas
    if not _texto(d.get("perfil")):
        c.falla("perfil", "texto con el nombre del perfil", d.get("perfil"))

    espacios = d.get("espacios")
    if not isinstance(espacios, dict) or not espacios:
        c.falla("espacios", "un mapa no vacío de espacios")
        espacios = {}
    ids = set(espacios)
    for eid, e in espacios.items():
        r = f"espacios.{eid}"
        if not isinstance(e, dict):
            c.falla(r, "un mapa con los campos del espacio", e)
            continue
        if e.get("zona") not in ZONAS:
            c.falla(f"{r}.zona", f"uno de {sorted(ZONAS)}", e.get("zona"))
        a = e.get("area_m2")
        if not (isinstance(a, list) and len(a) == 3 and all(_num(x) and x > 0 for x in a)):
            c.falla(f"{r}.area_m2", "lista [min, opt, max] de números > 0", a)
        if not (_num(e.get("lado_min_m")) and e.get("lado_min_m") > 0):
            c.falla(f"{r}.lado_min_m", "número > 0", e.get("lado_min_m"))
        if e.get("paso") not in PASOS:
            c.falla(f"{r}.paso", f"uno de {sorted(PASOS)}", e.get("paso"))
        mpq = e.get("misma_planta_que")
        if mpq is not None and mpq not in ids:
            c.falla(f"{r}.misma_planta_que", "id de un espacio del catálogo", mpq)
        if e.get("planta") is not None and e.get("planta") not in PLANTAS:
            c.falla(f"{r}.planta", f"uno de {sorted(PLANTAS)}", e.get("planta"))
        if mpq is None and e.get("planta") is None:
            c.falla(f"{r}.planta", f"uno de {sorted(PLANTAS)} (o misma_planta_que)")
        req = e.get("requiere", [])
        if not isinstance(req, list) or any(x not in ids for x in req):
            c.falla(f"{r}.requiere", "lista de ids de espacios del catálogo", req)
        if "computa_util" in e and not isinstance(e["computa_util"], bool):
            c.falla(f"{r}.computa_util", "true o false", e["computa_util"])

    rels = d.get("relaciones") or []
    if not isinstance(rels, list):
        c.falla("relaciones", "lista de [a, b, tipo]", rels)
        rels = []
    for i, rel in enumerate(rels):
        if not _relacion_valida(rel, ids):
            c.falla(f"relaciones[{i}]", f"[a, b, tipo] con ids del catálogo y tipo en {sorted(RELACIONES)}", rel)

    _validar_alternativas(c, d.get("alternativas"), espacios if isinstance(espacios, dict) else {})
    return c.fallas


def _validar_alternativas(c: Colector, alt, espacios: dict) -> None:
    ids = set(espacios)
    r = "alternativas"
    if not isinstance(alt, dict):
        c.falla(r, "un mapa {n_max, redondeo_area_hash_m2, fusiones, intercambios, implantacion}", alt)
        return
    if not (_ent(alt.get("n_max")) and alt["n_max"] >= 1):
        c.falla(f"{r}.n_max", "entero >= 1", alt.get("n_max"))
    if not (_num(alt.get("redondeo_area_hash_m2")) and alt["redondeo_area_hash_m2"] > 0):
        c.falla(f"{r}.redondeo_area_hash_m2", "número > 0", alt.get("redondeo_area_hash_m2"))

    fusiones = alt.get("fusiones", [])
    if not isinstance(fusiones, list):
        c.falla(f"{r}.fusiones", "lista de fusiones", fusiones)
        fusiones = []
    vistos, destinos = set(), set()
    for i, f in enumerate(fusiones):
        rf = f"{r}.fusiones[{i}]"
        if not isinstance(f, dict):
            c.falla(rf, "{id, tipos, en, zona, lado_min_m, paso}", f)
            continue
        if not _texto(f.get("id")):
            c.falla(f"{rf}.id", "texto", f.get("id"))
        elif f["id"] in vistos:
            c.falla(f"{rf}.id", "id único entre las fusiones", f["id"])
        vistos.add(f.get("id"))
        tipos = f.get("tipos")
        if not (isinstance(tipos, list) and len(tipos) >= 2 and len(set(tipos)) == len(tipos)
                and all(t in ids for t in tipos)):
            c.falla(f"{rf}.tipos", "lista de 2 o más ids distintos del catálogo", tipos)
        if not _texto(f.get("en")):
            c.falla(f"{rf}.en", "texto con el tipo del espacio fusionado", f.get("en"))
        elif f["en"] in ids or f["en"] in destinos:
            c.falla(f"{rf}.en", "un tipo nuevo: ni un id de espacios ni el `en` de otra fusión", f["en"])
        destinos.add(f.get("en"))
        if isinstance(tipos, list) and all(t in ids for t in tipos):
            utiles = {bool((espacios[t] or {}).get("computa_util", True)) if isinstance(espacios[t], dict) else True
                      for t in tipos}
            if len(utiles) > 1:
                c.falla(f"{rf}.tipos", "partes con el mismo computa_util (no se fusiona lo útil con lo no útil)",
                        tipos)
        if f.get("zona") not in ZONAS:
            c.falla(f"{rf}.zona", f"uno de {sorted(ZONAS)}", f.get("zona"))
        if not (_num(f.get("lado_min_m")) and f["lado_min_m"] > 0):
            c.falla(f"{rf}.lado_min_m", "número > 0", f.get("lado_min_m"))
        if f.get("paso") not in PASOS:
            c.falla(f"{rf}.paso", f"uno de {sorted(PASOS)}", f.get("paso"))

    intercambios = alt.get("intercambios", [])
    if not isinstance(intercambios, list):
        c.falla(f"{r}.intercambios", "lista de {de, a}", intercambios)
        intercambios = []
    for i, x in enumerate(intercambios):
        ri = f"{r}.intercambios[{i}]"
        if not (isinstance(x, dict) and x.get("de") in ids and x.get("a") in ids and x["de"] != x["a"]):
            c.falla(ri, "{de, a} con dos ids distintos del catálogo", x)

    imp = alt.get("implantacion", {})
    if not isinstance(imp, dict):
        c.falla(f"{r}.implantacion", "mapa {parametro: [valores]}", imp)
        return
    for k, v in imp.items():
        if not (isinstance(v, list) and v and all(_texto(x) for x in v) and len(set(v)) == len(v)):
            c.falla(f"{r}.implantacion.{k}", "lista no vacía de textos distintos", v)


def _validar_espacios(c: Colector, rp: str, p: dict, tipos: set) -> set:
    """Revisa `espacios` de un programa y devuelve sus ids."""
    pisos = p.get("pisos") if _ent(p.get("pisos")) else None
    espacios = p.get("espacios")
    if not isinstance(espacios, list) or not espacios:
        c.falla(f"{rp}.espacios", "lista no vacía de espacios", espacios)
        return set()
    ids = set()
    for j, e in enumerate(espacios):
        re_ = f"{rp}.espacios[{j}]"
        if not isinstance(e, dict):
            c.falla(re_, "un mapa con los campos del espacio", e)
            continue
        if not _texto(e.get("id")):
            c.falla(f"{re_}.id", "texto", e.get("id"))
        elif e["id"] in ids:
            c.falla(f"{re_}.id", "id único en el programa", e["id"])
        ids.add(e.get("id"))
        if e.get("tipo") not in tipos:
            c.falla(f"{re_}.tipo", "id de un espacio del catálogo del perfil", e.get("tipo"))
        if e.get("zona") not in ZONAS:
            c.falla(f"{re_}.zona", f"uno de {sorted(ZONAS)}", e.get("zona"))
        if not (_num(e.get("area_m2")) and e["area_m2"] > 0):
            c.falla(f"{re_}.area_m2", "número > 0", e.get("area_m2"))
        pl = e.get("planta")
        rango = range(1, pisos + 1) if pisos else None
        if isinstance(pl, list):
            ok = len(pl) >= 2 and all(_ent(x) for x in pl) and (rango is None or all(x in rango for x in pl))
        else:
            ok = _ent(pl) and (rango is None or pl in rango)
        if not ok:
            c.falla(f"{re_}.planta", "piso entre 1 y pisos, o lista de 2 o más pisos", pl)
        if not (_num(e.get("lado_min_m")) and e["lado_min_m"] > 0):
            c.falla(f"{re_}.lado_min_m", "número > 0", e.get("lado_min_m"))
        if e.get("paso") not in PASOS:
            c.falla(f"{re_}.paso", f"uno de {sorted(PASOS)}", e.get("paso"))
        if not isinstance(e.get("computa_util"), bool):
            c.falla(f"{re_}.computa_util", "true o false", e.get("computa_util"))
    return ids


def _validar_plantas(c: Colector, rp: str, p: dict) -> None:
    plantas = p.get("plantas")
    if not isinstance(plantas, dict) or not plantas:
        c.falla(f"{rp}.plantas", "mapa {piso: {util_m2, capacidad_util_m2}}", plantas)
        return
    if _ent(p.get("pisos")) and sorted(plantas) != list(range(1, p["pisos"] + 1)):
        c.falla(f"{rp}.plantas", f"una entrada por piso, de 1 a {p['pisos']}", sorted(plantas, key=str))
    for k, v in plantas.items():
        if not (isinstance(v, dict) and _num(v.get("util_m2")) and _num(v.get("capacidad_util_m2"))):
            c.falla(f"{rp}.plantas.{k}", "{util_m2, capacidad_util_m2} numéricos", v)


def _validar_relaciones(c: Colector, rp: str, rels, ids: set) -> None:
    if not isinstance(rels, list):
        c.falla(f"{rp}.relaciones", "lista de [a, b, tipo]", rels)
        return
    for j, rel in enumerate(rels):
        if not _relacion_valida(rel, ids):
            c.falla(f"{rp}.relaciones[{j}]",
                    f"[a, b, tipo] con ids de espacios del programa y tipo en {sorted(RELACIONES)}", rel)


def _validar_un_programa(c: Colector, rp: str, p: dict, tipos: set, vistos: set) -> None:
    """Un programa viable: id, pisos, nivel, números, plantas, espacios y relaciones."""
    if not _texto(p.get("id")):
        c.falla(f"{rp}.id", "texto", p.get("id"))
    elif p["id"] in vistos:
        c.falla(f"{rp}.id", "id único entre los programas", p["id"])
    vistos.add(p.get("id"))
    if not (_ent(p.get("pisos")) and p["pisos"] >= 1):
        c.falla(f"{rp}.pisos", "entero >= 1", p.get("pisos"))
    if p.get("nivel") not in NIVELES:
        c.falla(f"{rp}.nivel", f"uno de {list(NIVELES)}", p.get("nivel"))
    for campo in ("puntaje", "tope_util_m2", "util_m2"):
        if not _num(p.get(campo)):
            c.falla(f"{rp}.{campo}", "número", p.get(campo))
    _validar_plantas(c, rp, p)
    ids = _validar_espacios(c, rp, p, tipos)
    _validar_relaciones(c, rp, p.get("relaciones"), ids)


def validar_programa(d, archivo: str, tipos: set) -> list[Falla]:
    """Revisa 03_programa.yaml. `tipos` = ids de espacios del catálogo del perfil."""
    c = Colector(archivo)
    if not isinstance(d, dict):
        c.falla("(raíz)", "un mapa YAML", type(d).__name__)
        return c.fallas
    if not _texto(d.get("perfil")):
        c.falla("perfil", "texto con el perfil (carpeta datos/perfiles/<perfil>/)", d.get("perfil"))
    programas = d.get("programas")
    if not isinstance(programas, list):
        c.falla("programas", "lista de programas", programas)
        return c.fallas
    vistos: set = set()
    for i, p in enumerate(programas):
        rp = f"programas[{i}]"
        if not isinstance(p, dict):
            c.falla(rp, "un mapa", p)
            continue
        if not isinstance(p.get("viable"), bool):
            c.falla(f"{rp}.viable", "true o false", p.get("viable"))
        if p.get("viable") is True:
            _validar_un_programa(c, rp, p, tipos, vistos)
    return c.fallas


def validar_entradas(programa: dict, catalogo: dict, archivos: dict) -> None:
    """Valida las dos entradas y lanza `ErrorValidacion` con todas las fallas juntas."""
    fallas = validar_catalogo(catalogo, archivos["catalogo"])
    tipos = set((catalogo or {}).get("espacios") or {}) if isinstance(catalogo, dict) else set()
    fallas += validar_programa(programa, archivos["programa"], tipos)
    if isinstance(programa, dict) and isinstance(catalogo, dict) and programa.get("perfil") != catalogo.get("perfil"):
        fallas.append(Falla(archivos["catalogo"], "perfil",
                            f"el mismo perfil que {archivos['programa']}", catalogo.get("perfil")))
    if fallas:
        raise ErrorValidacion(fallas)
