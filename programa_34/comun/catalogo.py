"""Contrato del catálogo de espacios (`esquemas.CATALOGO`): un solo validador para todos los módulos.

El módulo 3 lo usa entero; el 4 lee el mismo archivo y lo valida con las mismas reglas, así un catálogo
que el 3 rechaza no pasa por el 4 (ni con `--aceptar-desactualizado`).
"""
from __future__ import annotations

from programa_34.comun import esquemas
from programa_34.comun.errores import Colector, Falla
from programa_34.comun.numeros import NIVELES
from programa_34.comun.validacion import PASOS, PLANTAS, RELACIONES, ZONAS, en, validar_esquema
from programa_34.comun.validacion import es_entero as _ent
from programa_34.comun.validacion import es_numero as _num

NOMBRE = "catalogo_espacios.yaml"   # en datos/perfiles/<perfil>/

# Valores por defecto de los campos opcionales de un espacio del catálogo (los usan modelos y validación).
POR_DEFECTO_ESPACIO = {"cantidad": 1, "activa": True, "nucleo": False, "habitable": False, "computa_util": True,
                       "agrupar": False}


def cumple(condicion: dict, campos: dict) -> bool:
    """Condición sobre un campo del brief: {campo, min?, max?} (los límites son inclusivos)."""
    valor = campos.get(condicion["campo"], 0)
    return ((condicion.get("min") is None or valor >= condicion["min"])
            and (condicion.get("max") is None or valor <= condicion["max"]))


def condicion_valida(v) -> bool:
    """{campo, min?, max?} con un campo de texto y al menos un límite numérico."""
    return (isinstance(v, dict) and isinstance(v.get("campo"), str) and set(v) <= {"campo", "min", "max"}
            and any(k in v for k in ("min", "max")) and all(_num(v[k]) for k in ("min", "max") if k in v))


def es_en_todas(planta, misma_planta_que) -> bool:
    """Ocupa todos los pisos (la escalera): `planta: todas` sin `misma_planta_que`."""
    return planta == "todas" and misma_planta_que is None


def dependencias_de(requiere, misma_planta_que) -> list:
    """Lo que debe ubicarse antes que el espacio: lo que requiere y su referencia de planta."""
    return list(requiere) + ([misma_planta_que] if misma_planta_que else [])


def orden_topologico(dependencias: dict) -> tuple[list[str], list[str]]:
    """Kahn estable por el orden de las claves. Devuelve (orden, ids en ciclo)."""
    pendientes = {k: [d for d in v if d in dependencias] for k, v in dependencias.items()}
    orden: list[str] = []
    hechos: set[str] = set()
    avanzo = True
    while avanzo:
        avanzo = False
        for k in dependencias:
            if k not in hechos and all(d in hechos for d in pendientes[k]):
                orden.append(k)
                hechos.add(k)
                avanzo = True
    return orden, [k for k in dependencias if k not in hechos]


def relacion_valida(rel, ids: set) -> bool:
    """[a, b, tipo] con dos ids distintos de `ids` y un tipo de relación conocido."""
    return (isinstance(rel, list) and len(rel) == 3 and en(rel[0], ids) and en(rel[1], ids)
            and rel[0] != rel[1] and en(rel[2], RELACIONES))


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
    mpg = p.get("max_por_grupo", {})
    if not (isinstance(mpg, dict) and all(isinstance(k, str) and _ent(v) and v >= 1 for k, v in mpg.items())):
        c.falla("parametros.max_por_grupo", "mapa {grupo: entero >= 1}", mpg)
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
    for campo in ("habitable", "computa_util", "agrupar"):
        if campo in e and not isinstance(e[campo], bool):
            c.falla(f"{r}.{campo}", "true o false", e[campo])
    if "nucleo" in e and not (isinstance(e["nucleo"], bool) or condicion_valida(e["nucleo"])):
        c.falla(f"{r}.nucleo", "true, false o {campo, min?, max?}", e["nucleo"])
    if e.get("grupo") is not None and not (isinstance(e["grupo"], str) and e["grupo"]):
        c.falla(f"{r}.grupo", "texto (p. ej. estar) o null", e["grupo"])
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


def siempre_presente(e) -> bool:
    """El tipo entra en todo programa: núcleo incondicional, activo, una unidad y en cualquier número de pisos.

    Es la misma semántica que aplica el módulo 3 al elegir el núcleo (`m3_programa.espacios.es_nucleo`)."""
    return (isinstance(e, dict) and e.get("nucleo") is True
            and e.get("activa", POR_DEFECTO_ESPACIO["activa"]) is True
            and e.get("cantidad", POR_DEFECTO_ESPACIO["cantidad"]) == 1 and e.get("existe_desde_pisos") is None
            and e.get("nucleo_desde_pisos") is None)


def _planta_fija(espacios: dict, eid: str):
    """`baja` o `alta` si el tipo tiene esa planta (directa o por misma_planta_que); si no, None."""
    e = espacios[eid]
    ref = e.get("misma_planta_que")
    planta = espacios.get(ref, {}).get("planta") if ref else e.get("planta")
    return planta if planta in ("baja", "alta") else None


def revisar_catalogo(d: dict) -> list[str]:
    """Avisos sobre un catálogo ya válido (`validar_catalogo` sin fallas): no impiden correr los módulos.

    Señalan datos que casi seguro son un descuido: un espacio que nunca entra, que no se relaciona con nada,
    que no cabe en su propio lado mínimo, una puerta imposible entre plantas o un recinto sin acceso.
    """
    espacios = d["espacios"]
    rels = [r for r in d.get("relaciones") or [] if r[2] != "nula"]
    umbrales = [u for u in d["parametros"]["umbral_prioridad"].values() if u is not None]
    vecinos: dict[str, set] = {eid: set() for eid in espacios}
    for a, b, _ in rels:
        vecinos[a].add(b)
        vecinos[b].add(a)
    avisos = []
    for eid, e in espacios.items():
        r = f"espacios.{eid}"
        nucleo = e.get("nucleo", POR_DEFECTO_ESPACIO["nucleo"])
        elegible = (nucleo is not False or e.get("nucleo_desde_pisos") is not None
                    or (umbrales and e["prioridad"] >= min(umbrales)))
        if (e.get("activa", POR_DEFECTO_ESPACIO["activa"]) is False
                or e.get("cantidad", POR_DEFECTO_ESPACIO["cantidad"]) == 0 or not elegible):
            avisos.append(f"{r}: nada lo activa (activa false, cantidad 0 o sin núcleo y bajo todo umbral)")
        if not vecinos[eid]:
            avisos.append(f"{r}: sin relaciones con otros espacios")
        if e["lado_min_m"] ** 2 > e["area_m2"][0]:
            avisos.append(f"{r}: lado_min_m² ({e['lado_min_m'] ** 2:.2f} m²) mayor que el área mínima "
                          f"({e['area_m2'][0]} m²)")
        if e["paso"] == "propio" and not any(espacios[v]["paso"] == "atravesable" or espacios[v]["zona"] == "circulacion"
                                             for v in vecinos[eid]):
            avisos.append(f"{r}: paso propio sin relación con un espacio atravesable o de circulación "
                          "(quedaría sin acceso)")
    for a, b, t in rels:
        pa, pb = _planta_fija(espacios, a), _planta_fija(espacios, b)
        if t == "directa" and pa and pb and pa != pb:
            avisos.append(f"relaciones [{a}, {b}, directa]: plantas fijas distintas ({pa} y {pb})")
    return avisos
