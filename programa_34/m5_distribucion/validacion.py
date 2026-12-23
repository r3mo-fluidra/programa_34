"""Validación de las entradas del módulo 5: distribucion.yaml, 04_variantes.yaml, la envolvente y la vigencia.

Cada función devuelve la lista de fallas (no lanza); `validar_entradas` las junta y lanza `ErrorValidacion`
una sola vez con todas.
"""
from __future__ import annotations

from programa_34.comun import esquemas
from programa_34.comun.catalogo import validar_catalogo
from programa_34.comun.envolvente import validar_envolvente
from programa_34.comun.errores import Colector, ErrorValidacion, Falla
from programa_34.comun.meta import fallas_de_vigencia
from programa_34.comun.validacion import PASOS, RELACIONES, ZONAS, en, validar_esquema
from programa_34.comun.validacion import es_entero as _ent
from programa_34.comun.validacion import es_numero as _num
from programa_34.comun.validacion import es_texto as _texto

PESOS = ("directas", "negativas", "circulacion", "compacidad", "fachadas", "apilar")
PESOS_OPCIONALES = ("cruces", "puertas_privadas", "mobiliario", "apoyo")   # etapa 3: un distribucion.yaml sin ellos sigue siendo válido
VINCULOS = ("puerta", "vano", "abierto")
FACHADAS = ("via", "fondo", "lateral")
# Entradas del 04 que el 05 también lee: deben ser las mismas con las que se generó el 04 (D-M5-10).
COMPARTIDAS = ("programa", "envolvente", "catalogo")


def _multiplo(v: float, g: float) -> bool:
    return abs(v / g - round(v / g)) < 1e-6


ESQUEMA_NUMEROS = ("luz_max_m", "luz_garaje_m", "arriostramiento_max_m", "proporcion_max", "rectangular_min_pct",
                   "porton_m", "porton_margen_m", "entrada_min_m2", "entrada_lado_min_m", "patio_lado_min_m")
ESQUEMA_CONEXIONES = ("interior", "principal", "patio", "servicio_social")
ESQUEMA_PUNTAJE = ("area_pct", "crujia_m", "muro_alto_m", "conexion", "forma", "implantacion", "apilar",
                   "sobre_garaje", "circulacion_pct", "patio")


def _validar_esquema_z1(e, archivo: str, ids: set) -> list[Falla]:
    """Sección opcional `esquema` (etapa Z1 del plan por zonas): solo la usa `m5_distribucion.esquema`."""
    c = Colector(archivo)
    if e is None:
        return c.fallas
    if not isinstance(e, dict):
        c.falla("esquema", "un mapa (opcional)", e)
        return c.fallas
    if not isinstance(e.get("activo"), bool):
        c.falla("esquema.activo", "true o false", e.get("activo"))
    for campo in ("bloque_de", "zona_a_bloque", "circulacion", "conexion_min_m", "puntaje"):
        if not isinstance(e.get(campo), dict):
            c.falla(f"esquema.{campo}", "un mapa", e.get(campo))
    for t in e.get("bloque_de") or {}:
        if ids and t not in ids:
            c.falla(f"esquema.bloque_de.{t}", "un id de espacios del catálogo", t)
    for t in e.get("flex_piso_1") or []:
        if ids and t not in ids:
            c.falla("esquema.flex_piso_1", "ids de espacios del catálogo", t)
    for campo in ESQUEMA_NUMEROS:
        if not (_num(e.get(campo)) and e[campo] > 0):
            c.falla(f"esquema.{campo}", "número > 0", e.get(campo))
    conex = e.get("conexion_min_m") if isinstance(e.get("conexion_min_m"), dict) else {}
    for campo in ESQUEMA_CONEXIONES:
        if not (_num(conex.get(campo)) and conex[campo] > 0):
            c.falla(f"esquema.conexion_min_m.{campo}", "número > 0", conex.get(campo))
    pts = e.get("puntaje") if isinstance(e.get("puntaje"), dict) else {}
    for campo in ESQUEMA_PUNTAJE:
        if not (_num(pts.get(campo)) and pts[campo] >= 0):
            c.falla(f"esquema.puntaje.{campo}", "número >= 0", pts.get(campo))
    circ = e.get("circulacion") if isinstance(e.get("circulacion"), dict) else {}
    for campo in ("pasillo_ancho_m", "pasillo_descuento_m", "holgura_pct", "meta_min_pct", "meta_max_pct"):
        if not (_num(circ.get(campo)) and circ[campo] >= 0):
            c.falla(f"esquema.circulacion.{campo}", "número >= 0", circ.get(campo))
    for campo in ("max_candidatos", "max_tipologias"):
        if not (_ent(e.get(campo)) and e[campo] >= 1):
            c.falla(f"esquema.{campo}", "entero >= 1", e.get(campo))
    return c.fallas


def validar_distribucion(d, archivo: str, catalogo: dict) -> list[Falla]:
    """distribucion.yaml (`distribucion@1`) contra los ids y las relaciones negativa del catálogo."""
    c = Colector(archivo)
    if not isinstance(d, dict):
        c.falla("(raíz)", "un mapa {perfil, fuente, algoritmo, formas_escalera, espacios, vinculos}", type(d).__name__)
        return c.fallas
    validar_esquema(c, d, esquemas.DISTRIBUCION)
    for campo in ("perfil", "fuente"):
        if not _texto(d.get(campo)):
            c.falla(campo, "texto", d.get(campo))
    catalogo = catalogo if isinstance(catalogo, dict) else {}
    ids = set(catalogo.get("espacios") or {}) if isinstance(catalogo.get("espacios"), dict) else set()
    norma = catalogo.get("norma_minimos") if isinstance(catalogo.get("norma_minimos"), dict) else {}

    a = d.get("algoritmo")
    if not isinstance(a, dict):
        c.falla("algoritmo", "un mapa con los parámetros del algoritmo", a)
        a = {}
    positivos = ("grilla_m", "tolerancia_area_min_m2", "ancho_pasillo_m", "puerta_min_m", "muro_exterior_m",
                 "muro_interior_m")
    for campo in positivos:
        if not (_num(a.get(campo)) and a[campo] > 0):
            c.falla(f"algoritmo.{campo}", "número > 0", a.get(campo))
    if not (_num(a.get("tolerancia_area_pct")) and 0 < a["tolerancia_area_pct"] <= 50):
        c.falla("algoritmo.tolerancia_area_pct", "número en (0, 50]", a.get("tolerancia_area_pct"))
    if not (_num(a.get("proporcion_max")) and a["proporcion_max"] >= 1):
        c.falla("algoritmo.proporcion_max", "número >= 1", a.get("proporcion_max"))
    if not (_num(a.get("tolerancia_construida_pct")) and a["tolerancia_construida_pct"] >= 0):
        c.falla("algoritmo.tolerancia_construida_pct", "número >= 0", a.get("tolerancia_construida_pct"))
    if not (_num(a.get("circulacion_max_pct")) and 0 < a["circulacion_max_pct"] <= 100):
        c.falla("algoritmo.circulacion_max_pct", "número en (0, 100]", a.get("circulacion_max_pct"))
    if a.get("semilla") is not None and not isinstance(a["semilla"], str):
        c.falla("algoritmo.semilla", "texto (sal de la semilla; opcional)", a.get("semilla"))
    if not (_ent(a.get("intentos")) and a["intentos"] >= 1):
        c.falla("algoritmo.intentos", "entero >= 1", a.get("intentos"))
    g = a.get("grilla_m") if _num(a.get("grilla_m")) and a["grilla_m"] > 0 else None
    ap = a.get("ancho_pasillo_m")
    if g and _num(ap) and ap > 0:
        if not _multiplo(ap, g):
            c.falla("algoritmo.ancho_pasillo_m", f"múltiplo de grilla_m ({g})", ap)
        minimo = norma.get("ancho_pasillo_m")
        if _num(minimo) and ap < minimo:
            c.falla("algoritmo.ancho_pasillo_m", f">= norma_minimos.ancho_pasillo_m del catálogo ({minimo})", ap)
    pesos = a.get("pesos")
    if not (isinstance(pesos, dict) and set(PESOS) <= set(pesos) <= set(PESOS) | set(PESOS_OPCIONALES)
            and all(_num(v) and v >= 0 for v in pesos.values()) and sum(pesos.values()) > 0):
        c.falla("algoritmo.pesos", f"un mapa con {list(PESOS)} (y opcionales {list(PESOS_OPCIONALES)}), números >= 0 "
                "de suma > 0", pesos)

    formas = d.get("formas_escalera")
    if not (isinstance(formas, dict) and formas):
        c.falla("formas_escalera", "un mapa no vacío {nombre: [lado_corto_m, lado_largo_m]}", formas)
        formas = {}
    for nombre, f in formas.items():
        if not (isinstance(f, list) and len(f) == 2 and all(_num(x) and x > 0 for x in f)
                and (g is None or all(_multiplo(x, g) for x in f))):
            c.falla(f"formas_escalera.{nombre}", "[ancho_m, largo_m] > 0, múltiplos de grilla_m", f)

    est = d.get("estructura")   # opcional (rediseño R2): sin ella, 6,6 y 2,4
    if est is not None:
        if not isinstance(est, dict):
            c.falla("estructura", "un mapa {viga_max_m, dintel_max_m} (opcional)", est)
            est = {}
        for campo in ("viga_max_m", "dintel_max_m"):
            if campo in est and not (_num(est[campo]) and est[campo] > 0):
                c.falla(f"estructura.{campo}", "número > 0", est[campo])
        if (_num(est.get("viga_max_m")) and _num(est.get("dintel_max_m"))
                and est["dintel_max_m"] >= est["viga_max_m"]):
            c.falla("estructura.dintel_max_m", "menor que estructura.viga_max_m", est["dintel_max_m"])
    c.fallas.extend(_validar_esquema_z1(d.get("esquema"), archivo, ids))
    espacios = d.get("espacios") or {}
    if not isinstance(espacios, dict):
        c.falla("espacios", "un mapa {tipo: {exige_fachada, proporcion_max, formas}}", espacios)
        espacios = {}
    for tipo, v in espacios.items():
        r = f"espacios.{tipo}"
        if tipo not in ids:
            c.falla(r, "un id de espacios del catálogo", tipo)
        if not isinstance(v, dict):
            c.falla(r, "un mapa {exige_fachada, proporcion_max, formas}", v)
            continue
        if not isinstance(v.get("exige_fachada", False), bool):
            c.falla(f"{r}.exige_fachada", "true o false", v.get("exige_fachada"))
        if "proporcion_max" in v and not (_num(v["proporcion_max"]) and v["proporcion_max"] >= 1):
            c.falla(f"{r}.proporcion_max", "número >= 1", v["proporcion_max"])
        if "lado_min_m" in v and not (_num(v["lado_min_m"]) and v["lado_min_m"] > 0):
            c.falla(f"{r}.lado_min_m", "número > 0 (opcional)", v["lado_min_m"])
        if "mobiliario_regla" in v and not isinstance(v["mobiliario_regla"], bool):
            c.falla(f"{r}.mobiliario_regla", "true o false (opcional)", v["mobiliario_regla"])
        if "abre_lado_largo" in v and not isinstance(v["abre_lado_largo"], bool):
            c.falla(f"{r}.abre_lado_largo", "true o false (opcional)", v["abre_lado_largo"])
        if "largo_min_m" in v and not (_num(v["largo_min_m"]) and v["largo_min_m"] > 0
                                       and v["largo_min_m"] >= (v.get("lado_min_m") if _num(v.get("lado_min_m")) else 0)):
            c.falla(f"{r}.largo_min_m", "número > 0 y >= lado_min_m (opcional)", v["largo_min_m"])
        if not isinstance(v.get("fachada_04", False), bool):
            c.falla(f"{r}.fachada_04", "true o false", v.get("fachada_04"))
        if "en_suite" in v and not (en(v["en_suite"], ids) and v["en_suite"] != tipo):
            c.falla(f"{r}.en_suite", "un id del catálogo distinto del propio tipo", v["en_suite"])
        if "formas" in v:
            zona = ((catalogo.get("espacios") or {}).get(tipo) or {}).get("zona") if tipo in ids else None
            fs = v["formas"]
            if not (isinstance(fs, list) and fs and all(en(f, formas) for f in fs)) or zona != "circulacion":
                c.falla(f"{r}.formas", "lista no vacía de nombres de formas_escalera, solo en tipos de zona "
                        "circulacion", fs)

    negativas = {frozenset(x[:2]) for x in catalogo.get("relaciones") or []
                 if isinstance(x, list) and len(x) == 3 and x[2] == "negativa" and all(isinstance(t, str) for t in x)}
    vinculos = d.get("vinculos") or []
    if not isinstance(vinculos, list):
        c.falla("vinculos", "lista de [tipo_a, tipo_b, puerta|vano|abierto]", vinculos)
        vinculos = []
    vistos: set = set()
    for i, v in enumerate(vinculos):
        r = f"vinculos[{i}]"
        if not (isinstance(v, list) and len(v) == 3 and en(v[0], ids) and en(v[1], ids) and v[0] != v[1]
                and en(v[2], VINCULOS)):
            c.falla(r, "[tipo_a, tipo_b, puerta|vano|abierto] con dos ids distintos del catálogo", v)
            continue
        par = frozenset(v[:2])
        if par in vistos:
            c.falla(r, "un par que no esté repetido", v)
        if par in negativas:
            c.falla(r, "un par que el catálogo no marque negativa", v)
        vistos.add(par)
    return c.fallas


def validar_variantes(d, archivo: str) -> list[Falla]:
    """Lo que el 05 consume de 04_variantes.yaml (`variantes@5`)."""
    c = Colector(archivo)
    if not isinstance(d, dict):
        c.falla("(raíz)", "un mapa YAML", type(d).__name__)
        return c.fallas
    validar_esquema(c, d, esquemas.VARIANTES, modulo=4)
    variantes = d.get("variantes")
    if not isinstance(variantes, list):
        c.falla("variantes", "lista de variantes", variantes)
        return c.fallas
    for k, v in enumerate(variantes):
        r = f"variantes[{k}]"
        if not (isinstance(v, dict) and _texto(v.get("id")) and isinstance(v.get("espacios"), list)
                and isinstance(v.get("relaciones"), list)):
            c.falla(r, "{id, espacios, relaciones, fachadas, implantacion, apilar}", v if not isinstance(v, dict) else v.get("id"))
            continue
        ids = set()
        for j, e in enumerate(v["espacios"]):
            re_ = f"{r}.espacios[{j}]"
            if not (isinstance(e, dict) and _texto(e.get("id")) and _texto(e.get("tipo")) and en(e.get("zona"), ZONAS)
                    and _num(e.get("area_m2")) and e["area_m2"] > 0 and _ent(e.get("planta")) and e["planta"] >= 1
                    and _num(e.get("lado_min_m")) and e["lado_min_m"] > 0 and en(e.get("paso"), PASOS)
                    and (e.get("vertical") is None or _texto(e.get("vertical")))):
                c.falla(re_, "{id, tipo, zona, area_m2 > 0, planta >= 1, lado_min_m > 0, paso, vertical}", e)
                continue
            if e["id"] in ids:
                c.falla(f"{re_}.id", "id único en la variante", e["id"])
            ids.add(e["id"])
        for j, x in enumerate(v["relaciones"]):
            if not (isinstance(x, list) and len(x) == 3 and en(x[0], ids) and en(x[1], ids) and en(x[2], RELACIONES)):
                c.falla(f"{r}.relaciones[{j}]", "[id, id, directa|indirecta|nula|negativa] con ids de la variante", x)
        for j, f in enumerate(v.get("fachadas") or []):
            if not (isinstance(f, list) and len(f) == 2 and en(f[0], ids) and en(f[1], FACHADAS)):
                c.falla(f"{r}.fachadas[{j}]", "[id, via|fondo|lateral]", f)
        for j, f in enumerate(v.get("apilar") or []):
            if not (isinstance(f, dict) and en(f.get("arriba"), ids) and isinstance(f.get("abajo"), list)
                    and all(en(x, ids) for x in f["abajo"])):
                c.falla(f"{r}.apilar[{j}]", "{arriba: id, abajo: [ids]}", f)
        pisos = v.get("pisos")
        if pisos is not None and not (isinstance(pisos, dict) and all(
                isinstance(x, dict) and _num(x.get("construida_m2")) and x["construida_m2"] >= 0 for x in pisos.values())):
            c.falla(f"{r}.pisos", "{piso: {construida_m2: número >= 0, ...}}", pisos)
        if not isinstance(v.get("implantacion") or {}, dict):
            c.falla(f"{r}.implantacion", "un mapa", v.get("implantacion"))
        for j, cm in enumerate(v.get("cambios") or []):
            if isinstance(cm, dict) and "cubre" in cm and not (isinstance(cm["cubre"], list) and all(_texto(t) for t in cm["cubre"])):
                c.falla(f"{r}.cambios[{j}].cubre", "lista de tipos", cm["cubre"])
    return c.fallas


def poligono_rectangulo(pol) -> tuple | None:
    """(x, y, ancho, largo) si `pol` es un rectángulo alineado a los ejes (D-M5-9); si no, None."""
    if not isinstance(pol, list) or len(pol) != 4:
        return None
    xs = sorted({round(p[0], 6) for p in pol})
    ys = sorted({round(p[1], 6) for p in pol})
    if len(xs) != 2 or len(ys) != 2 or {(round(p[0], 6), round(p[1], 6)) for p in pol} != {(x, y) for x in xs for y in ys}:
        return None
    return (xs[0], ys[0], xs[1] - xs[0], ys[1] - ys[0])


def poligonos_por_piso(envolvente: dict, pisos, archivo: str) -> tuple[dict, list[Falla]]:
    """{piso: rect} de `poligonos_por_piso_m` (o `poligono_edificable_m` para todos los pisos)."""
    fallas, salida = [], {}
    ppp = envolvente.get("poligonos_por_piso_m") or {}
    for p in sorted(pisos):
        pol = ppp.get(p, ppp.get(str(p), envolvente.get("poligono_edificable_m")))
        r = poligono_rectangulo(pol)
        if r is None:
            fallas.append(Falla(archivo, f"poligonos_por_piso_m.{p}",
                                "un rectángulo alineado a los ejes (la v1 del módulo 5 no admite otros, D-M5-9)", pol))
        else:
            salida[p] = r
    return salida, fallas


def validar_entradas(datos: dict, archivos: dict, hashes: dict | None = None,
                     aceptar_desactualizado: bool = False) -> tuple[dict, list[str]]:
    """Valida todo y lanza `ErrorValidacion` con todas las fallas. Devuelve (polígonos por piso, advertencias).

    `datos` y `archivos` = {variantes, catalogo, envolvente, distribucion}; `hashes` = {nombre: {archivo,
    sha256_12}} de lo leído ahora (con `programa`, el 03, solo por su hash).
    """
    variantes, catalogo, envolvente = datos["variantes"], datos["catalogo"], datos["envolvente"]
    fallas = validar_variantes(variantes, archivos["variantes"])
    fallas += validar_catalogo(catalogo, archivos["catalogo"])
    fallas += validar_envolvente(envolvente, archivos["envolvente"])
    fallas += validar_distribucion(datos["distribucion"], archivos["distribucion"], catalogo)
    perfil = variantes.get("perfil") if isinstance(variantes, dict) else None
    for nombre in ("catalogo", "distribucion"):
        d = datos[nombre]
        if isinstance(d, dict) and d.get("perfil") != perfil:
            fallas.append(Falla(archivos[nombre], "perfil", f"el mismo perfil que {archivos['variantes']}", d.get("perfil")))
    poligonos = {}
    if not fallas and isinstance(envolvente, dict):
        pisos = {e["planta"] for v in variantes["variantes"] for e in v["espacios"]}
        poligonos, f = poligonos_por_piso(envolvente, pisos, archivos["envolvente"])
        fallas += f
    advertencias: list[str] = []
    if hashes and isinstance(variantes, dict):
        viejas = fallas_de_vigencia(variantes.get("meta"), {k: hashes[k] for k in COMPARTIDAS if k in hashes},
                                    archivos["variantes"])
        if aceptar_desactualizado:
            advertencias += [f"04 desactualizado aceptado: {f}" for f in viejas]
        else:
            fallas += viejas
    if fallas:
        raise ErrorValidacion(fallas)
    return poligonos, advertencias
