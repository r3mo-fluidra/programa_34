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
                  "solo_lado_corto", "anfitriones", "puerta_frente_pct", "puerta_max_m", "ventilacion_mecanica"}
VENTILACION_MECANICA = ("cocina", "bano")
CLASES_SALIDA = ("principal", "porton", "exterior")     # puertas exteriores de las que sale un recorrido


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
    _positivos(c, g, "general", ("marco_m", "marco_exterior_m", "paso_m", "altura_muro_m", "altura_puerta_m",
                                 "manija_m", "bolsillo_m", "tramo_escalera_m", "paso_min_m", "luz_pct",
                                 "ventilacion_pct"))
    if isinstance(g, dict) and es_numero(g.get("paso_m")) and not 0.05 <= g["paso_m"] <= 1.0:
        c.falla("general.paso_m", "entre 0,05 y 1,0 m (más fino no termina; más grueso pierde posiciones)", g["paso_m"])
    if isinstance(g, dict) and es_numero(g.get("paso_min_m")) and not 0.3 <= g["paso_min_m"] <= 1.5:
        c.falla("general.paso_min_m", "entre 0,3 y 1,5 m (el ancho de un paso por la circulación)", g["paso_min_m"])
    if not (isinstance(g, dict) and es_texto(g.get("ventilacion_mecanica_norma"))):
        c.falla("general.ventilacion_mecanica_norma", "texto (la norma que pide la extracción local)",
                g.get("ventilacion_mecanica_norma") if isinstance(g, dict) else None)
    vmt = g.get("ventilacion_mecanica_norma_tipo", {}) if isinstance(g, dict) else {}
    if not (isinstance(vmt, dict) and all(es_texto(k) and es_texto(x) for k, x in vmt.items())):
        c.falla("general.ventilacion_mecanica_norma_tipo", "mapa {tipo: texto} (opcional)", vmt)
    sl = g.get("separacion_lindero") if isinstance(g, dict) else None
    _positivos(c, sl, "general.separacion_lindero", ("sin_aberturas_m", "limitado_m", "limitado_pct"))
    p = d.get("puertas")
    if not isinstance(p, dict):
        c.falla("puertas", "mapa", p)
    else:
        for k in ("principal", "exterior", "patio", "cortafuego"):
            _positivos(c, p.get(k), f"puertas.{k}", ("ancho_m",))
            if not (isinstance(p.get(k), dict) and p[k].get("operacion") in OPERACIONES):
                c.falla(f"puertas.{k}.operacion", " | ".join(OPERACIONES), (p.get(k) or {}).get("operacion")
                        if isinstance(p.get(k), dict) else None)
        for k in ("principal", "exterior", "patio", "cortafuego"):
            vid = p[k].get("vidriada", False) if isinstance(p.get(k), dict) else False
            if not isinstance(vid, bool):
                c.falla(f"puertas.{k}.vidriada", "true o false (opcional)", vid)
        _positivos(c, p, "puertas", ("porton_por_auto_m", "porton_alto_m", "vano_ancho_max_m", "dos_hojas_min_m"))
        cf = p.get("cortafuego")
        if isinstance(cf, dict):
            if cf.get("operacion") != "batiente":
                c.falla("puertas.cortafuego.operacion", "batiente (R302.5.1: cierra sola)", cf.get("operacion"))
            for k in ("autocierre", "autotrabado"):
                if k in cf and not isinstance(cf[k], bool):
                    c.falla(f"puertas.cortafuego.{k}", "true o false (opcional)", cf[k])
            if "hoja" in cf and not es_texto(cf["hoja"]):
                c.falla("puertas.cortafuego.hoja", "texto (opcional)", cf["hoja"])
        dpl = p.get("descuento_paso_libre_m", {})
        if not (isinstance(dpl, dict) and all(k in OPERACIONES and es_numero(x) and 0 <= x <= 0.3
                                              for k, x in dpl.items())):
            c.falla("puertas.descuento_paso_libre_m", "mapa {batiente|corrediza: número entre 0 y 0,3} (opcional)", dpl)
    v = d.get("ventanas")
    _positivos(c, v, "ventanas", ("alto_m", "antepecho_m", "ancho_min_m", "ancho_max_m", "marco_m"))
    if isinstance(v, dict):
        hm = v.get("hoja_max_m", {})
        if not (isinstance(hm, dict) and all(k in VENTANAS and es_numero(x) and x > 0 for k, x in hm.items())):
            c.falla("ventanas.hoja_max_m", "mapa {corrediza|abatible: ancho máximo de una hoja > 0}", hm)
        if "hoja_egreso_min_m" in v and not (es_numero(v["hoja_egreso_min_m"]) and 0 < v["hoja_egreso_min_m"] <= 2):
            c.falla("ventanas.hoja_egreso_min_m", "número entre 0 y 2 (opcional)", v["hoja_egreso_min_m"])
        if not (es_numero(v.get("vidrio_fraccion")) and 0 < v["vidrio_fraccion"] <= 1):
            c.falla("ventanas.vidrio_fraccion", "fracción entre 0 y 1 (vidrio / ancho × alto)", v.get("vidrio_fraccion"))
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
    conocidos = set(esp) if isinstance(esp, dict) else set()     # los tipos de las listas deben estar en espacios

    def tipos(ruta: str, lista, vacia: bool = False) -> None:
        if not (isinstance(lista, list) and all(es_texto(x) for x in lista) and (lista or vacia)):
            c.falla(ruta, "lista de tipos", lista)
        elif conocidos and set(lista) - conocidos:
            c.falla(ruta, "tipos de espacios (una errata apagaría la regla sin aviso)", sorted(set(lista) - conocidos))

    rec = d.get("recorridos")
    if not isinstance(rec, dict):
        c.falla("recorridos", "mapa {nombre: {desde | desde_tipos, hacia | hacia_salidas, evitar}}", rec)
    else:
        for nombre, r in rec.items():
            ruta = f"recorridos.{nombre}"
            if not isinstance(r, dict) or ("desde" in r) == ("desde_tipos" in r) or ("hacia" in r) == (
                    "hacia_salidas" in r) or ("hacia_salidas" in r and "desde" in r):
                c.falla(ruta, "mapa con desde o desde_tipos, hacia o hacia_salidas (solo con desde_tipos) y evitar", r)
                continue
            for k in ("desde", "hacia_salidas"):
                if k in r and not (isinstance(r[k], list) and r[k] and set(r[k]) <= set(CLASES_SALIDA)):
                    c.falla(f"{ruta}.{k}", "lista de clases de puerta exterior: " + " | ".join(CLASES_SALIDA), r[k])
            for k in ("desde_tipos", "hacia"):
                if k in r:
                    tipos(f"{ruta}.{k}", r[k])
            tipos(f"{ruta}.evitar", r.get("evitar"), vacia=True)
    pa = d.get("puerta_accesible")
    if pa is not None:
        if not isinstance(pa, dict):
            c.falla("puerta_accesible", "mapa {paso_libre_min_m, hoja_m, dormitorios, banos} (opcional)", pa)
        else:
            for k in ("paso_libre_min_m", "hoja_m"):
                if not (es_numero(pa.get(k)) and 0.5 <= pa[k] <= 1.5):
                    c.falla(f"puerta_accesible.{k}", "número entre 0,5 y 1,5", pa.get(k))
            for k in ("dormitorios", "banos"):
                tipos(f"puerta_accesible.{k}", pa.get(k))
    for regla in ("bano_de_dormitorio", "bano_de_habitable"):
        bd = d.get(regla)
        if bd is None and regla == "bano_de_habitable":
            continue
        if not isinstance(bd, dict):
            c.falla(regla, "mapa {dormitorios, banos, no_cruzar}", bd)
            continue
        for k in ("dormitorios", "banos", "no_cruzar"):
            tipos(f"{regla}.{k}", bd.get(k))
    for k in ("puerta_patio", "puerta_patio_servicio"):
        tipos(k, d.get(k), vacia=True)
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
    reglas = {"hacia_circulacion": CLASES_CIRCULACION, "operacion": OPERACIONES, "luz": LUZ, "ventana": VENTANAS,
              "ventilacion_mecanica": VENTILACION_MECANICA}
    for k, ok in reglas.items():
        if k in e and e[k] not in ok:
            c.falla(f"{ruta}.{k}", " | ".join(ok), e[k])
    if "puerta_m" in e and not (es_numero(e["puerta_m"]) and 0.4 <= e["puerta_m"] <= 1.5):
        c.falla(f"{ruta}.puerta_m", "número entre 0,4 y 1,5", e["puerta_m"])
    if "anfitriones" in e and not (isinstance(e["anfitriones"], list) and all(es_texto(x) for x in e["anfitriones"])):
        c.falla(f"{ruta}.anfitriones", "lista de tipos", e["anfitriones"])
    if "puerta_frente_pct" in e and not (es_numero(e["puerta_frente_pct"]) and 0 < e["puerta_frente_pct"] <= 100):
        c.falla(f"{ruta}.puerta_frente_pct", "número entre 0 (excluido) y 100", e["puerta_frente_pct"])
    if "puerta_max_m" in e and not (es_numero(e["puerta_max_m"]) and 0.4 <= e["puerta_max_m"] <= 3):
        c.falla(f"{ruta}.puerta_max_m", "número entre 0,4 y 3", e["puerta_max_m"])
    for k in ("una_abertura", "egreso", "solo_lado_corto"):
        if k in e and not isinstance(e[k], bool):
            c.falla(f"{ruta}.{k}", "true o false", e[k])
    if completo:
        _ventana(c, e, ruta)


def _ventana(c: Colector, e: dict, ruta: str) -> None:
    """Un recinto con luz o egreso lleva `ventana` (propia o de por_defecto: cada tipo se lee combinado)."""
    if (e.get("luz") in ("requerida", "opcional") or e.get("egreso") is True) and "ventana" not in e:
        c.falla(f"{ruta}.ventana", "corrediza | abatible (el recinto lleva ventanas: luz o egreso)")
