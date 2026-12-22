"""Validación de datos/perfiles/<perfil>/aberturas.yaml y de lo que el módulo 6 usa del 05."""
from __future__ import annotations

from programa_34.comun import esquemas
from programa_34.comun.errores import Colector
from programa_34.comun.validacion import es_numero, es_texto, validar_esquema

CLASES_CIRCULACION = ("puerta", "vano", "abierto")
OPERACIONES = ("batiente", "corrediza")
VENTANAS = ("corrediza", "abatible")
LUZ = ("requerida", "opcional", "ninguna")
VINCULOS = (None, "puerta", "vano", "abierto")
CLAVES_ESPACIO = {"hacia_circulacion", "puerta_m", "operacion", "una_abertura", "luz", "egreso", "ventana",
                  "solo_lado_corto"}


def _positivos(c: Colector, d, ruta: str, claves) -> None:
    for k in claves:
        v = d.get(k) if isinstance(d, dict) else None
        if not (es_numero(v) and v > 0):
            c.falla(f"{ruta}.{k}", "número > 0", v)


def validar_aberturas(d, archivo: str, perfil: str) -> list:
    c = Colector(archivo)
    if not isinstance(d, dict):
        c.falla("(raíz)", "un mapa YAML")
        return c.fallas
    validar_esquema(c, d, esquemas.DATOS_ABERTURAS)
    if d.get("perfil") != perfil:
        c.falla("perfil", f"'{perfil}' (el perfil del 05)", d.get("perfil"))
    g = d.get("general")
    _positivos(c, g, "general", ("marco_m", "paso_m", "altura_muro_m", "luz_pct", "ventilacion_pct"))
    sl = g.get("separacion_lindero") if isinstance(g, dict) else None
    _positivos(c, sl, "general.separacion_lindero", ("sin_aberturas_m", "limitado_m", "limitado_pct"))
    p = d.get("puertas")
    if not isinstance(p, dict):
        c.falla("puertas", "mapa", p)
    else:
        for k in ("principal", "exterior", "cortafuego"):
            _positivos(c, p.get(k), f"puertas.{k}", ("ancho_m",))
            if not (isinstance(p.get(k), dict) and p[k].get("operacion") in OPERACIONES):
                c.falla(f"puertas.{k}.operacion", " | ".join(OPERACIONES), (p.get(k) or {}).get("operacion")
                        if isinstance(p.get(k), dict) else None)
        _positivos(c, p, "puertas", ("porton_por_auto_m", "vano_ancho_max_m"))
    v = d.get("ventanas")
    _positivos(c, v, "ventanas", ("alto_m", "antepecho_m", "ancho_min_m", "ancho_max_m", "marco_m"))
    if isinstance(v, dict):
        for k in ("fraccion_operable", "neto"):
            m = v.get(k)
            if not isinstance(m, dict) or set(m) != set(VENTANAS):
                c.falla(f"ventanas.{k}", f"mapa con {', '.join(VENTANAS)}", m)
                continue
            for op, x in m.items():
                vals = x if k == "neto" else [x]
                if not (isinstance(vals, list) and vals and all(es_numero(t) and 0 < t <= 1 for t in vals)
                        and (k != "neto" or len(vals) == 2)):
                    c.falla(f"ventanas.{k}.{op}", "fracción entre 0 y 1" + (" ([ancho, alto])" if k == "neto" else ""), x)
        _positivos(c, v.get("egreso"), "ventanas.egreso", ("area_neta_min_m2", "area_neta_min_suelo_m2",
                                                           "ancho_neto_min_m", "alto_neto_min_m", "antepecho_max_m"))
    _espacio(c, d.get("por_defecto"), "por_defecto", completo=True)
    esp = d.get("espacios")
    if not isinstance(esp, dict):
        c.falla("espacios", "mapa {tipo: {...}}", esp)
    else:
        for k, e in esp.items():
            _espacio(c, e, f"espacios.{k}", completo=False)
    pp = d.get("puerta_patio")
    if not (isinstance(pp, list) and all(es_texto(x) for x in pp)):
        c.falla("puerta_patio", "lista de tipos", pp)
    return c.fallas


def _espacio(c: Colector, e, ruta: str, completo: bool) -> None:
    if not isinstance(e, dict):
        c.falla(ruta, "mapa", e)
        return
    for k in e:
        if k not in CLAVES_ESPACIO:
            c.falla(f"{ruta}.{k}", f"una de {', '.join(sorted(CLAVES_ESPACIO))}", k)
    requeridas = ("hacia_circulacion", "puerta_m", "operacion", "una_abertura", "luz") if completo else ()
    for k in requeridas:
        if k not in e:
            c.falla(f"{ruta}.{k}", "presente")
    reglas = {"hacia_circulacion": CLASES_CIRCULACION, "operacion": OPERACIONES, "luz": LUZ, "ventana": VENTANAS}
    for k, ok in reglas.items():
        if k in e and e[k] not in ok:
            c.falla(f"{ruta}.{k}", " | ".join(ok), e[k])
    if "puerta_m" in e and not (es_numero(e["puerta_m"]) and 0.4 <= e["puerta_m"] <= 1.5):
        c.falla(f"{ruta}.puerta_m", "número entre 0,4 y 1,5", e["puerta_m"])
    for k in ("una_abertura", "egreso", "solo_lado_corto"):
        if k in e and not isinstance(e[k], bool):
            c.falla(f"{ruta}.{k}", "true o false", e[k])
    if e.get("luz") in ("requerida", "opcional") and "ventana" not in e:
        c.falla(f"{ruta}.ventana", "corrediza | abatible (el recinto lleva ventanas)")


def _rect(r) -> bool:
    return isinstance(r, list) and len(r) == 4 and all(es_numero(v) for v in r) and r[2] > 0 and r[3] > 0


def validar_plantas(d, archivo: str) -> list:
    """Estructura que el módulo 6 lee del 05 (lo generó el módulo 5, que ya validó la geometría)."""
    c = Colector(archivo)
    if not isinstance(d, dict):
        c.falla("(raíz)", "un mapa YAML")
        return c.fallas
    validar_esquema(c, d, esquemas.PLANTAS, modulo=5)
    if not es_texto(d.get("perfil")):
        c.falla("perfil", "texto", d.get("perfil"))
    plantas = d.get("plantas")
    if not isinstance(plantas, list):
        c.falla("plantas", "lista", plantas)
        return c.fallas
    for i, p in enumerate(plantas):
        r = f"plantas[{i}]"
        if not (isinstance(p, dict) and es_texto(p.get("id")) and isinstance(p.get("pisos"), dict)
                and isinstance(p.get("adyacencias"), list)):
            c.falla(r, "{id, pisos, adyacencias}", p if not isinstance(p, dict) else sorted(p))
            continue
        for piso, q in p["pisos"].items():
            rp = f"{r}.pisos.{piso}"
            if not (isinstance(q, dict) and _rect(q.get("huella_m")) and isinstance(q.get("recintos"), list)
                    and isinstance(q.get("circulacion"), dict)):
                c.falla(rp, "{huella_m, recintos, circulacion}", q)
                continue
            for j, x in enumerate(q["recintos"]):
                if not (isinstance(x, dict) and es_texto(x.get("id")) and es_texto(x.get("tipo")) and _rect(x.get("rect_m"))):
                    c.falla(f"{rp}.recintos[{j}]", "{id, tipo, rect_m: [x, y, ancho, alto]}", x)
            circ = q["circulacion"]
            if not (es_texto(circ.get("id")) and isinstance(circ.get("rects_m"), list)
                    and all(_rect(t) for t in circ["rects_m"])):
                c.falla(f"{rp}.circulacion", "{id, rects_m}", circ)
            for k in ("sobrante", "vacios_m"):
                rects = (q.get(k) or {}).get("rects_m", []) if k == "sobrante" else q.get(k, [])
                if not (isinstance(rects, list) and all(_rect(t) for t in rects)):
                    c.falla(f"{rp}.{k}", "rectángulos [x, y, ancho, alto]", rects)
        for j, a in enumerate(p["adyacencias"]):
            if not (isinstance(a, list) and len(a) == 4 and es_texto(a[0]) and es_texto(a[1]) and a[3] in VINCULOS):
                c.falla(f"{r}.adyacencias[{j}]", "[a, b, largo_m, puerta|vano|abierto|null]", a)
    return c.fallas
