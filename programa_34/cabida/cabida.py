"""Núcleo de la cabida (E2, usuario 2026-12-25): qué casas caben en el lote, sin dibujar plantas. Sin I/O.

Entre el m4 y el m5. Lee el 01, el 02, el 03, el 04 y los datos del perfil; escribe `cabida.yaml`. No cambia ningún
archivo de la cadena. Una casa **cabe** si cumple las áreas del programa, los lados mínimos y se estima que el m5
puede encontrar una solución; si nada cabe, `sin_solucion` dice qué falta.

1. Huella de partida (E1, `m2_envolvente.huella`): frente edificable F y fondo P en el marco del frente.
2. Por programa (03): viable, pisos ≤ pisos_max, área del piso 1 ≤ huella máxima y ≤ F × P, frente del garaje ≤ F.
3. Por variante (04) y tipología (árboles de `tipologias.py`, sin espejo: no cambia si cabe): algún ancho entre el
   mínimo del árbol y F en el que el primer reparto del piso 1 (`piso_1`, el mismo del m5) no lanza `NoCabe`, deja
   lo social y el privado con al menos `AREA_MIN_FRAC` de su objetivo, el fondo cabe en P, el patio mide al menos su
   lado mínimo y, en 2 pisos, el piso alto entra sobre el piso 1 (garaje incluido) con el faltante admitido.
4. E3, ancho justo: el mayor ancho que cabe en el que el piso 1 no pasa su objetivo en más de `exceso_max_pct`
   (datos del perfil, cabida.yaml); la tipología **ocupa el frente** si su ancho justo es F.
5. E3, orden de las que caben en cada variante: la familia que pide la implantación del 04 (`social_hacia`), la
   adecuada a la clase del lote (proporción), menor área de más en F y el orden del catálogo.
6. E3, óptimo (usuario): la casa mayor (área construida del 03) que ocupa el frente; si ninguna lo ocupa (lote muy
   grande), la mayor que cabe, con su ancho justo. Dentro del programa, la variante de mejor puntaje del 04 cuya
   tipología cabe también en el min y el opt de su cadena (vN), que el m5 recorre (a'). En una cuña, cada opción de
   la huella; empate: la menos retrasada. En esquina, el garaje del lado interior.
Generar solo el óptimo es de la E4.
"""
from __future__ import annotations

from programa_34.comun import esquemas
from programa_34.comun.acceso import reglas_acceso
from programa_34.comun.errores import Colector, ErrorValidacion
from programa_34.comun.meta import construir_meta, fallas_de_vigencia
from programa_34.comun.normativa import validar_normativa
from programa_34.comun.numeros import r2
from programa_34.comun.sitio import validar_sitio
from programa_34.comun.validacion import validar_esquema
from programa_34.m2_envolvente.huella import huella_partida
from programa_34.m5_distribucion.esquema import bloques_piso_1, config_esquema, reparto_inicial
from programa_34.m5_distribucion.esquema.tipologias import NoCabe, _minimo, hojas, piso_1
from programa_34.m5_distribucion.modelos import con_acceso, con_catalogo, config_desde_dict, contexto_desde_variante
from programa_34.m5_distribucion.validacion import validar_entradas

MODULO = "cabida"       # entre el 4 y el 5: no lleva número
AREA_MIN_FRAC = 0.97    # lo social y el privado del piso 1 con al menos esto de su objetivo (el criterio de piso_1)
VACIOS_ARBOL = ("entrante",)   # hojas vacías del árbol (antejardín): no son huella ni objetivo


def _num(v) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".").replace(".", ",")


NIVELES = ("min", "opt", "max")


def validar_datos_cabida(d, archivo: str) -> list:
    c = Colector(archivo)
    if not isinstance(d, dict):
        c.falla("(raíz)", "un mapa YAML")
        return c.fallas
    validar_esquema(c, d, esquemas.DATOS_CABIDA)
    if not (isinstance(d.get("exceso_max_pct"), (int, float)) and 0 <= d["exceso_max_pct"] <= 100):
        c.falla("exceso_max_pct", "número entre 0 y 100", d.get("exceso_max_pct"))
    cl = d.get("clases_lote")
    if not (isinstance(cl, dict) and all(isinstance(cl.get(k), (int, float)) for k in ("ancho_max", "regular_max"))
            and 0 < cl["ancho_max"] <= cl["regular_max"]):
        c.falla("clases_lote", "{ancho_max, regular_max} números con 0 < ancho_max <= regular_max", cl)
    fam = d.get("familias")
    if not (isinstance(fam, dict) and fam and all(isinstance(v, list) for v in fam.values())):
        c.falla("familias", "mapa {familia: [tipologías]}", fam)
        fam = {}
    ad = d.get("adecuadas")
    if not (isinstance(ad, dict) and set(ad) == {"ancho", "regular", "estrecho"} and all(v in fam for v in ad.values())):
        c.falla("adecuadas", "{ancho, regular, estrecho}: una familia de `familias` cada una", ad)
    return c.fallas


def _validar(datos: dict, archivos: dict, entradas: dict) -> list[str]:
    fallas = validar_sitio(datos["sitio"], archivos["sitio"]) + validar_normativa(datos["normativa"],
                                                                                 archivos["normativa"])
    fallas += validar_datos_cabida(datos["datos_cabida"], archivos["datos_cabida"])
    c = Colector(archivos["programa"])
    validar_esquema(c, datos["programa"], esquemas.PROGRAMA, 3)
    fallas += c.fallas
    _, fallas_acceso = reglas_acceso(datos["aberturas"], archivos["aberturas"])
    fallas += fallas_acceso
    avisos = []
    try:
        validar_entradas(datos, archivos, entradas)
    except ErrorValidacion as e:
        # el m5 v1 solo dibuja polígonos rectangulares (D-M5-9); la cabida mide cualquiera con su huella de partida
        forma = [f for f in e.fallas if f.campo.startswith("poligonos_por_piso_m")]
        fallas += [f for f in e.fallas if f not in forma]
        if forma:
            avisos.append("el polígono edificable no es un rectángulo: la cabida usa los rectángulos de la huella de "
                          "partida, pero el m5 (v1, D-M5-9) todavía no dibuja este lote")
    if not fallas:   # el 02 tiene que ser el de este 01
        fallas += fallas_de_vigencia(datos["envolvente"]["meta"], {"sitio": entradas["sitio"]}, archivos["envolvente"])
    if fallas:
        raise ErrorValidacion(fallas)
    return avisos


def _programa(p: dict, env: dict, F: float, P: float, garaje_frente_m: float) -> list[str]:
    """Motivos por los que el programa `p` del 03 no cabe (vacío si cabe)."""
    if not p.get("viable"):
        return [f"el 03 lo marca no viable: {p.get('motivo')}"]
    motivos = []
    if p["pisos"] > env["pisos_max"]:
        motivos.append(f"{p['pisos']} pisos > {env['pisos_max']} permitidos")
    planta1 = p["plantas"].get(1) or p["plantas"].get("1") or {}
    a1 = planta1.get("util_m2", 0) + planta1.get("no_util_m2", 0)
    if a1 > env["huella_max_m2"] + 1e-6:
        motivos.append(f"piso 1 de {_num(a1)} m² > huella máxima {_num(env['huella_max_m2'])} m²")
    if a1 > F * P + 1e-6:
        motivos.append(f"piso 1 de {_num(a1)} m² > frente × fondo edificables ({_num(F * P)} m²)")
    if any(e["tipo"] == "garaje" for e in p.get("espacios", [])) and garaje_frente_m > F + 1e-6:
        motivos.append(f"el garaje pide {_num(garaje_frente_m)} m de frente > {_num(F)} m")
    return motivos


def _tipologia(ctx, pu, ce, nombre: str, arbol, Fc: int, Pc: int, patio_atras_m: float, exceso_max: float) -> dict:
    """Una tipología en la variante `ctx`: si cabe, entre qué anchos, su ancho justo y su área de más en F."""
    g = ce.grilla_m
    c2 = g * g
    mins, obj = reparto_inicial(ctx, pu, ce, arbol)
    minx = _minimo(arbol, "x", mins)
    salida = {"nombre": nombre, "cabe": False, "ancho_min_m": None, "ancho_max_m": None, "fondo_en_min_m": None,
              "ancho_justo_m": None, "exceso_en_frente_pct": None, "ocupa_frente": False, "adecuada": None,
              "orden": None, "motivo": None}
    if minx > Fc:
        salida["motivo"] = f"ancho mínimo {_num(minx * g)} m > frente {_num(Fc * g)} m"
        return salida
    area2 = sum(d.objetivo(ce) for (p, _), d in pu.dem.items() if p == 2)
    objetivo1 = sum(o for k, o in obj.items() if k not in VACIOS_ARBOL and k in hojas(arbol))
    principales = [h for h in hojas(arbol) if h.rstrip("^!") in ("social", "privado") and not h.endswith("*")]
    caben, motivo_ancho = [], None   # caben: [(ancho, fondo, exceso %)]; motivo_ancho: el del ancho F
    for w in range(Fc, minx - 1, -1):
        try:
            hs, fondo = piso_1(arbol, w, Pc, mins, obj)
        except NoCabe:
            m = f"fondo mínimo {_num(_minimo(arbol, 'y', mins) * g)} m > fondo {_num(Pc * g)} m" \
                if _minimo(arbol, "y", mins) > Pc else "el área no entra en el fondo edificable"
        else:
            cortos = [h for h in principales if hs[h][2] * hs[h][3] < AREA_MIN_FRAC * obj[h]]
            patio = (Pc - fondo) * g + patio_atras_m
            celdas1 = sum(r[2] * r[3] for k, r in hs.items() if k not in VACIOS_ARBOL)
            if cortos:
                m = "queda corto: " + ", ".join(h.rstrip("^!") for h in cortos)
            elif patio < ce.patio_lado_min_m - 1e-6:
                m = f"patio de {_num(patio)} m < {_num(ce.patio_lado_min_m)} m"
            elif area2 and area2 * (1 - ce.faltante_alto_max_pct / 100) > celdas1 * c2 + 1e-6:
                m = f"el piso alto ({_num(area2)} m²) no entra sobre el piso 1 ({_num(celdas1 * c2)} m²)"
            else:
                caben.append((w, fondo, 100 * (celdas1 / objetivo1 - 1) if objetivo1 else 0.0))
                continue
        if motivo_ancho is None:
            motivo_ancho = m
    if not caben:
        salida["motivo"] = f"{motivo_ancho} (con {_num(Fc * g)} m de ancho; tampoco en anchos menores)"
        return salida
    wmin, fmin, _ = min(caben)
    justos = [c for c in caben if c[2] <= exceso_max + 1e-9]
    justo = max(justos) if justos else min(caben, key=lambda c: (c[2], -c[0]))
    en_f = next((c for c in caben if c[0] == Fc), None)
    salida.update(cabe=True, ancho_min_m=r2(wmin * g), ancho_max_m=r2(max(caben)[0] * g),
                  fondo_en_min_m=r2(fmin * g), ancho_justo_m=r2(justo[0] * g),
                  exceso_en_frente_pct=round(en_f[2], 1) if en_f else None,
                  ocupa_frente=bool(justos) and justo[0] == Fc)
    return salida


def _evaluar(contextos: dict, ce, Fc: int, Pc: int, patio_atras: float, exceso_max: float) -> dict:
    """{variante: [tipologías]} para un frente y un fondo (en celdas)."""
    return {vid: [_tipologia(ctx, pu, ce, n, a, Fc, Pc, patio_atras, exceso_max) for n, a in pu.arboles]
            for vid, (ctx, pu) in contextos.items()}


def _clase(proporcion: float, cl: dict) -> str:
    if proporcion < cl["ancho_max"]:
        return "ancho"
    return "regular" if proporcion <= cl["regular_max"] else "estrecho"


def _ordenar(tipos: list, implantacion: dict, clase: str, dc: dict) -> None:
    """Marca `adecuada` y `orden` (1 = la primera) en las tipologías que caben de una variante."""
    familia = {n: f for f, ns in dc["familias"].items() for n in ns}
    pedida = {"fondo": "fondo", "lateral": "lateral"}.get((implantacion or {}).get("social_hacia"))
    adecuada = dc["adecuadas"][clase]
    caben = [t for t in tipos if t["cabe"]]
    for t in caben:
        t["adecuada"] = familia.get(t["nombre"]) == adecuada
    catalogo = {t["nombre"]: i for i, t in enumerate(tipos)}
    caben.sort(key=lambda t: (pedida is not None and familia.get(t["nombre"]) != pedida, not t["adecuada"],
                              t["exceso_en_frente_pct"] if t["exceso_en_frente_pct"] is not None else 1e9,
                              catalogo[t["nombre"]]))
    for i, t in enumerate(caben, 1):
        t["orden"] = i


def _optimo(evaluaciones: list, programas: dict, variantes: dict, lado_via) -> dict | None:
    """El óptimo (ver el docstring del módulo). `evaluaciones` = [(opción de la huella, {variante: [tipologías]})]."""
    candidatos = []
    for k, (op, ev) in enumerate(evaluaciones):
        for vid, tipos in ev.items():
            v = variantes[vid]
            p = programas[v["programa"]]
            vn = vid[len(v["programa"]) + 1:]
            cadena = [f"{q['id']}-{vn}" for q in programas.values()
                      if q.get("brief") == p.get("brief") and q["pisos"] == p["pisos"]
                      and NIVELES.index(q["nivel"]) <= NIVELES.index(p["nivel"])]
            cadena.sort(key=lambda c: NIVELES.index(programas[variantes[c]["programa"]]["nivel"])
                        if c in variantes else 9)
            for t in tipos:
                if not t["cabe"]:
                    continue
                if not all(c in ev and any(u["nombre"] == t["nombre"] and u["cabe"] for u in ev[c]) for c in cadena):
                    continue   # el m5 recorre la cadena min → opt → max con la misma tipología
                candidatos.append({"ocupa": t["ocupa_frente"], "construida": p.get("construida_m2", 0.0),
                                   "puntaje": (v.get("evaluacion") or {}).get("puntaje", 0.0), "orden": t["orden"],
                                   "k": k, "op": op, "vid": vid, "t": t, "cadena": cadena, "p": p})
    if not candidatos:
        return None
    ocupan = [c for c in candidatos if c["ocupa"]]
    grupo = ocupan or candidatos
    c = min(grupo, key=lambda c: (-c["construida"], -c["puntaje"], c["orden"], c["op"]["retraso_m"], c["vid"]))
    t = c["t"]
    if ocupan:
        e = t["exceso_en_frente_pct"]
        mas = f"{_num(e)} % de área de más" if e > 0 else "sin área de más"
        razon = f"ocupa el frente ({_num(t['ancho_justo_m'])} m, {mas}) y es la casa mayor que lo hace"
    else:
        razon = (f"ninguna casa ocupa el frente ({_num(c['op']['ancho_m'])} m): la mayor que cabe, con "
                 f"{_num(t['ancho_justo_m'])} m de ancho")
    return {"programa": c["p"]["id"], "variante": c["vid"], "tipologia": t["nombre"], "ancho_m": t["ancho_justo_m"],
            "retraso_m": c["op"]["retraso_m"], "garaje": {"izq": "der", "der": "izq"}.get(lado_via),
            "cadena": c["cadena"], "razon": razon}


def calcular_cabida(datos: dict, archivos: dict, generado: str, entradas: dict) -> dict:
    """El contenido de cabida.yaml. `datos` = {sitio, normativa, envolvente, programa, variantes, catalogo,
    distribucion, aberturas, datos_cabida} ya cargados; `archivos`, sus rutas; `entradas`, {nombre: {archivo,
    sha256_12}}."""
    avisos = _validar(datos, archivos, entradas)
    sitio, env, dc = datos["sitio"], datos["envolvente"], datos["datos_cabida"]
    huella = huella_partida(sitio, env, datos["normativa"]["ancho_min_habitable_m"])
    salida = {"meta": construir_meta(esquemas.CABIDA, MODULO, generado, entradas), "perfil": datos["variantes"]["perfil"],
              "huella_partida": huella, "clase_lote": None, "programas": [], "variantes": [], "optimo": None,
              "sin_solucion": None, "advertencias": avisos}
    if not env["edificable"] or huella["frente_edificable_m"] is None:
        salida["sin_solucion"] = f"lote no edificable: {env.get('motivo')}"
        return salida

    acceso, _ = reglas_acceso(datos["aberturas"], archivos["aberturas"])
    config = con_acceso(con_catalogo(config_desde_dict(datos["distribucion"]), datos["catalogo"]), acceso)
    ce = config_esquema(datos["distribucion"])
    g = ce.grilla_m
    F, P = huella["frente_edificable_m"], huella["fondo_edificable_m"]
    clase = _clase(huella["proporcion"], dc["clases_lote"])
    salida["clase_lote"] = clase
    exceso = float(dc["exceso_max_pct"])

    motivos_prog, programas = {}, {}
    for p in datos["programa"]["programas"]:
        programas[p["id"]] = p
        motivos = _programa(p, env, F, P, ce.garaje_frente_min_m)
        motivos_prog[p["id"]] = motivos
        salida["programas"].append({"id": p["id"], "pisos": p["pisos"], "nivel": p["nivel"], "cabe": not motivos,
                                    "motivo": "; ".join(motivos) or None})
    variantes = {v["id"]: v for v in datos["variantes"]["variantes"]}
    contextos = {}
    for v in variantes.values():
        if not motivos_prog.get(v["programa"]):
            ctx = contexto_desde_variante(v, config)
            contextos[v["id"]] = (ctx, bloques_piso_1(ctx, ce))

    evaluaciones = []   # una por opción de la huella (en un rectángulo, una sola)
    for op in huella["opciones"]:
        Fc, Pc = int(op["ancho_m"] / g + 1e-9), int(op["fondo_m"] / g + 1e-9)
        ev = _evaluar(contextos, ce, Fc, Pc, _patio_atras(sitio, huella, op), exceso)
        for vid, tipos in ev.items():
            _ordenar(tipos, variantes[vid].get("implantacion"), clase, dc)
        evaluaciones.append((op, ev))
    principal = evaluaciones[0][1] if evaluaciones else {}

    for vid, v in variantes.items():
        fila = {"id": vid, "programa": v["programa"], "tipologias": principal.get(vid, [])}
        if motivos_prog.get(v["programa"]):
            fila["motivo"] = "el programa no cabe"
        salida["variantes"].append(fila)

    salida["optimo"] = _optimo(evaluaciones, programas, variantes, huella["lado_via"])
    if not any(t["cabe"] for f in salida["variantes"] for t in f["tipologias"]):
        salida["sin_solucion"] = _sin_solucion(salida, F, g)
    return salida


def _patio_atras(sitio: dict, huella: dict, op: dict) -> float:
    """Metros del lote detrás de la opción `op` de la huella (en el marco del frente)."""
    ey = huella["marco"]["eje_y"]
    ys = [p[0] * ey[0] + p[1] * ey[1] for p in sitio["lote"]["poligono_m"]]
    y_linea = huella["linea_frente_m"][0][0] * ey[0] + huella["linea_frente_m"][0][1] * ey[1]
    return max(ys) - y_linea - op["retraso_m"] - op["fondo_m"]


def _sin_solucion(salida: dict, F: float, g: float) -> str:
    """Qué falta cuando nada cabe: el programa, o el frente que pide la tipología más angosta."""
    if not any(p["cabe"] for p in salida["programas"]):
        return "ningún programa cabe: " + " | ".join(f"{p['id']}: {p['motivo']}" for p in salida["programas"])
    anchos = []
    for f in salida["variantes"]:
        for t in f["tipologias"]:
            if t["motivo"] and t["motivo"].startswith("ancho mínimo "):
                anchos.append((float(t["motivo"].split()[2].replace(",", ".")), t["nombre"]))
    if anchos and len(anchos) == sum(len(f["tipologias"]) for f in salida["variantes"]):
        a, n = min(anchos)
        return (f"ninguna tipología cabe: falta {_num(a - F)} m de frente (la más angosta, {n}, pide "
                f"{_num(a)} m; el frente edificable es {_num(F)} m)")
    motivos = sorted({t["motivo"] for f in salida["variantes"] for t in f["tipologias"] if t["motivo"]})
    return "ninguna tipología cabe: " + " | ".join(motivos[:5])
