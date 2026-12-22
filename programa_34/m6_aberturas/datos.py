"""Validación de datos/perfiles/<perfil>/aberturas.yaml (el 05 lo valida comun.plantas)."""
from __future__ import annotations

from programa_34.comun import esquemas
from programa_34.comun.errores import Colector
from programa_34.comun.validacion import es_numero, es_texto, validar_esquema

CLASES_CIRCULACION = ("puerta", "vano", "abierto")
OPERACIONES = ("batiente", "corrediza")
VENTANAS = ("corrediza", "abatible")
LUZ = ("requerida", "opcional", "ninguna")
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
    defecto = d.get("por_defecto")
    _espacio(c, defecto, "por_defecto", completo=True)
    esp = d.get("espacios")
    if not isinstance(esp, dict):
        c.falla("espacios", "mapa {tipo: {...}}", esp)
    else:
        for k, e in esp.items():
            _espacio(c, e, f"espacios.{k}", completo=False)
            if isinstance(e, dict) and isinstance(defecto, dict):
                _ventana(c, {**defecto, **e}, f"espacios.{k}")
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
    if completo:
        _ventana(c, e, ruta)


def _ventana(c: Colector, e: dict, ruta: str) -> None:
    """Un recinto con luz o egreso lleva `ventana` (propia o de por_defecto: cada tipo se lee combinado)."""
    if (e.get("luz") in ("requerida", "opcional") or e.get("egreso") is True) and "ventana" not in e:
        c.falla(f"{ruta}.ventana", "corrediza | abatible (el recinto lleva ventanas: luz o egreso)")
