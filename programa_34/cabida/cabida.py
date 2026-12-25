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
El óptimo y el orden son de la E3; generar solo el óptimo, de la E4.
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
from programa_34.m5_distribucion.esquema.tipologias import NoCabe, _minimo, celdas, hojas, piso_1
from programa_34.m5_distribucion.modelos import con_acceso, con_catalogo, config_desde_dict, contexto_desde_variante
from programa_34.m5_distribucion.validacion import validar_entradas

MODULO = "cabida"       # entre el 4 y el 5: no lleva número
AREA_MIN_FRAC = 0.97    # lo social y el privado del piso 1 con al menos esto de su objetivo (el criterio de piso_1)


def _num(v) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".").replace(".", ",")


def _validar(datos: dict, archivos: dict, entradas: dict) -> None:
    fallas = validar_sitio(datos["sitio"], archivos["sitio"]) + validar_normativa(datos["normativa"],
                                                                                 archivos["normativa"])
    c = Colector(archivos["programa"])
    validar_esquema(c, datos["programa"], esquemas.PROGRAMA, 3)
    fallas += c.fallas
    _, fallas_acceso = reglas_acceso(datos["aberturas"], archivos["aberturas"])
    fallas += fallas_acceso
    try:
        validar_entradas(datos, archivos, entradas)
    except ErrorValidacion as e:
        fallas += e.fallas
    if not fallas:   # el 02 tiene que ser el de este 01
        fallas += fallas_de_vigencia(datos["envolvente"]["meta"], {"sitio": entradas["sitio"]}, archivos["envolvente"])
    if fallas:
        raise ErrorValidacion(fallas)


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


def _tipologia(ctx, pu, ce, nombre: str, arbol, Fc: int, Pc: int, patio_atras_m: float) -> dict:
    """{nombre, cabe, ancho_min_m, ancho_max_m, fondo_en_min_m, motivo} de una tipología en la variante `ctx`."""
    g = ce.grilla_m
    c2 = g * g
    mins, obj = reparto_inicial(ctx, pu, ce, arbol)
    minx = _minimo(arbol, "x", mins)
    salida = {"nombre": nombre, "cabe": False, "ancho_min_m": None, "ancho_max_m": None, "fondo_en_min_m": None,
              "motivo": None}
    if minx > Fc:
        salida["motivo"] = f"ancho mínimo {_num(minx * g)} m > frente {_num(Fc * g)} m"
        return salida
    area2 = sum(d.objetivo(ce) for (p, _), d in pu.dem.items() if p == 2)
    principales = [h for h in hojas(arbol) if h.rstrip("^!") in ("social", "privado") and not h.endswith("*")]
    caben, motivo_ancho = [], None   # motivo_ancho: el del ancho F (el más holgado)
    for w in range(Fc, minx - 1, -1):
        try:
            hs, fondo = piso_1(arbol, w, Pc, mins, obj)
        except NoCabe:
            m = f"fondo mínimo {_num(_minimo(arbol, 'y', mins) * g)} m > fondo {_num(Pc * g)} m" \
                if _minimo(arbol, "y", mins) > Pc else "el área no entra en el fondo edificable"
        else:
            cortos = [h for h in principales if hs[h][2] * hs[h][3] < AREA_MIN_FRAC * obj[h]]
            patio = (Pc - fondo) * g + patio_atras_m
            huella = sum(r[2] * r[3] for k, r in hs.items() if k not in ("entrante",)) * c2
            if cortos:
                m = "queda corto: " + ", ".join(h.rstrip("^!") for h in cortos)
            elif patio < ce.patio_lado_min_m - 1e-6:
                m = f"patio de {_num(patio)} m < {_num(ce.patio_lado_min_m)} m"
            elif area2 and area2 * (1 - ce.faltante_alto_max_pct / 100) > huella + 1e-6:
                m = f"el piso alto ({_num(area2)} m²) no entra sobre el piso 1 ({_num(huella)} m²)"
            else:
                caben.append((w, fondo))
                continue
        if motivo_ancho is None:
            motivo_ancho = m
    if not caben:
        salida["motivo"] = f"{motivo_ancho} (con {_num(Fc * g)} m de ancho; tampoco en anchos menores)"
        return salida
    wmin, fmin = min(caben)
    salida.update(cabe=True, ancho_min_m=r2(wmin * g), ancho_max_m=r2(max(caben)[0] * g), fondo_en_min_m=r2(fmin * g))
    return salida


def calcular_cabida(datos: dict, archivos: dict, generado: str, entradas: dict) -> dict:
    """El contenido de cabida.yaml. `datos` = {sitio, normativa, envolvente, programa, variantes, catalogo,
    distribucion, aberturas} ya cargados; `archivos`, sus rutas; `entradas`, {nombre: {archivo, sha256_12}}."""
    _validar(datos, archivos, entradas)
    sitio, env = datos["sitio"], datos["envolvente"]
    huella = huella_partida(sitio, env, datos["normativa"]["ancho_min_habitable_m"])
    salida = {"meta": construir_meta(esquemas.CABIDA, MODULO, generado, entradas), "perfil": datos["variantes"]["perfil"],
              "huella_partida": huella, "programas": [], "variantes": [], "sin_solucion": None}
    if not env["edificable"] or huella["frente_edificable_m"] is None:
        salida["sin_solucion"] = f"lote no edificable: {env.get('motivo')}"
        return salida

    acceso, _ = reglas_acceso(datos["aberturas"], archivos["aberturas"])
    config = con_acceso(con_catalogo(config_desde_dict(datos["distribucion"]), datos["catalogo"]), acceso)
    ce = config_esquema(datos["distribucion"])
    g = ce.grilla_m
    F, P = huella["frente_edificable_m"], huella["fondo_edificable_m"]
    Fc, Pc = int(F / g + 1e-9), int(P / g + 1e-9)
    patio_atras = _patio_atras(sitio, huella)

    motivos_prog = {}
    for p in datos["programa"]["programas"]:
        motivos = _programa(p, env, F, P, ce.garaje_frente_min_m)
        motivos_prog[p["id"]] = motivos
        salida["programas"].append({"id": p["id"], "pisos": p["pisos"], "nivel": p["nivel"], "cabe": not motivos,
                                    "motivo": "; ".join(motivos) or None})

    for v in datos["variantes"]["variantes"]:
        fila = {"id": v["id"], "programa": v["programa"], "tipologias": []}
        if motivos_prog.get(v["programa"]):
            fila["motivo"] = "el programa no cabe"
            salida["variantes"].append(fila)
            continue
        ctx = contexto_desde_variante(v, config)
        pu = bloques_piso_1(ctx, ce)
        fila["tipologias"] = [_tipologia(ctx, pu, ce, n, a, Fc, Pc, patio_atras) for n, a in pu.arboles]
        salida["variantes"].append(fila)

    if not any(t["cabe"] for f in salida["variantes"] for t in f["tipologias"]):
        salida["sin_solucion"] = _sin_solucion(salida, F, g)
    return salida


def _patio_atras(sitio: dict, huella: dict) -> float:
    """Metros del lote detrás del fondo edificable (el retiro de fondo, en el marco del frente)."""
    ey = huella["marco"]["eje_y"]
    ys = [p[0] * ey[0] + p[1] * ey[1] for p in sitio["lote"]["poligono_m"]]
    y_linea = huella["linea_frente_m"][0][0] * ey[0] + huella["linea_frente_m"][0][1] * ey[1]
    return max(ys) - y_linea - huella["fondo_edificable_m"]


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
