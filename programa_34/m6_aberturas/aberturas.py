"""Núcleo del módulo 6: puertas, vanos y ventanas de cada planta del 05 (`aberturas@1`).

Sin I/O y sin reloj. Por planta (spec del workflow, módulo 6; decisión 4 del plan: la posición de las puertas va aquí):
1. muros: los compartidos salen de los rectángulos del 05; un muro es exterior si ningún recinto, circulación o
   sobrante del mismo piso lo toca del otro lado (así cuentan los vacíos de una casa en L); cada muro exterior se
   asocia al lado del lote hacia el que mira (tipo y posición del 01) y a su distancia al lindero;
2. interiores: una abertura por par comunicado en las `adyacencias` del 05 (entre recintos, el vínculo del 05;
   hacia la circulación, la clase del tipo); un satélite (`una_abertura`) abre solo a su anfitrión;
   puertas a >= marco de las esquinas, sin barridos que choquen ni salgan del recinto;
3. exteriores: puerta principal (entrada, a la vía), portón del garaje (a la vía) y puerta al patio;
4. ventanas en muros exteriores: vidrio y parte operable según CRC R325 (antes R303.1), egreso de dormitorios
   (R319, antes R310) y límite de aberturas cerca del lindero (R302.1);
5. lo que no se cumple va a `fallas` de la planta (no detiene la corrida).
"""
from __future__ import annotations

import math

from shapely.geometry import LineString, Polygon

from programa_34.comun import esquemas
from programa_34.comun.errores import ErrorValidacion
from programa_34.comun.meta import construir_meta
from programa_34.comun.envolvente import validar_envolvente
from programa_34.comun.numeros import r1, r2
from programa_34.comun.plantas import pisos, sobrante, validar_plantas
from programa_34.comun.sitio import validar_sitio
from programa_34.m6_aberturas import geometria as g
from programa_34.m6_aberturas.datos import validar_aberturas

EXTERIOR = "exterior"


def _techo(x: float, paso: float = 0.1) -> float:
    return math.ceil(round(x / paso, 6)) * paso


# --- contexto del lote -----------------------------------------------------------------------------------------

class Lote:
    """Lados del lote con su normal exterior, para saber hacia dónde mira un muro y a qué distancia del lindero."""

    def __init__(self, sitio: dict):
        pts = sitio["lote"]["poligono_m"]
        self.poligono = Polygon(pts)
        antihorario = self.poligono.exterior.is_ccw
        self.lados = []
        for x in sitio["lados"]:
            dx, dy = x["a"][0] - x["de"][0], x["a"][1] - x["de"][1]
            n = math.hypot(dx, dy)
            normal = (dy / n, -dx / n) if antihorario else (-dy / n, dx / n)
            self.lados.append((normal, x))

    def fachada(self, letra: str, muro) -> dict:
        nx, ny = g.NORMALES[letra]
        _, lado = max(self.lados, key=lambda t: t[0][0] * nx + t[0][1] * ny)
        a, b = g.puntos(muro, muro[2], muro[3])
        return {"lado": lado["id"], "tipo": lado["tipo"], "posicion": lado["posicion"],
                "lindero_m": self.poligono.exterior.distance(LineString([a, b]))}


# --- una planta ------------------------------------------------------------------------------------------------

class _Planta:
    def __init__(self, planta: dict, cfg: dict, lote: Lote, autos: int):
        self.cfg, self.lote, self.autos = cfg, lote, autos
        self.gen, self.vent, self.esp_def = cfg["general"], cfg["ventanas"], cfg["por_defecto"]
        self.id = planta["id"]
        self.recintos, self.circ, self.piezas = {}, {}, {}
        for piso, q in pisos(planta).items():
            otros = [(q["circulacion"]["id"], t) for t in q["circulacion"]["rects_m"]]
            otros += [(None, t) for t in sobrante(q)]
            self.circ[q["circulacion"]["id"]] = (piso, q["circulacion"]["rects_m"])
            for x in q["recintos"]:
                self.recintos[x["id"]] = {"id": x["id"], "tipo": x["tipo"], "rect": x["rect_m"], "piso": piso,
                                          "area": x["rect_m"][2] * x["rect_m"][3]}
            self.piezas[piso] = [(x["id"], x["rect_m"]) for x in q["recintos"]] + otros
        self.adyacencias = planta["adyacencias"]
        self.aberturas, self.ventanas, self.cumplimiento, self.fallas = [], [], [], []
        self.barridos = {p: [] for p in self.piezas}       # cuadrados de las hojas batientes, por piso
        self.ocupados = {p: [] for p in self.piezas}       # (eje, fijo, desde, hasta) de cada abertura, por piso
        self.conectados = set()

    def esp(self, tipo: str) -> dict:
        return {**self.esp_def, **self.cfg["espacios"].get(tipo, {})}

    def falla(self, regla: str, recinto: str, detalle: str) -> None:
        self.fallas.append({"regla": regla, "recinto": recinto, "detalle": detalle})

    # --- ubicar una abertura sobre un muro ---

    def _libre(self, piso: int, muro, desde: float, hasta: float) -> bool:
        return not any(e == muro[0] and abs(f - muro[1]) < g.EPS and min(h, hasta) - max(d, desde) > g.EPS
                       for e, f, d, h in self.ocupados[piso])

    def _candidatos(self, muro, ancho: float, marco: float):
        ini, fin = muro[2] + marco, muro[3] - marco - ancho
        if fin < ini - g.EPS:
            return []
        vistos, salida, k = set(), [], 0
        while True:
            nuevos = [ini + k * self.gen["paso_m"], fin - k * self.gen["paso_m"]]
            nuevos = [t for t in nuevos if ini - g.EPS <= t <= fin + g.EPS and round(t, 4) not in vistos]
            if not nuevos and ini + k * self.gen["paso_m"] > fin:
                break
            for t in nuevos:
                vistos.add(round(t, 4))
                salida.append(t)
            k += 1
        return salida

    def _ubicar_hoja(self, piso, muro, ancho, operacion, hacia, rect_destino):
        """Posición de una puerta sobre el muro, o (None, motivo)."""
        candidatos = self._candidatos(muro, ancho, self.gen["marco_m"])
        if not candidatos:
            return None, "no_cabe"
        motivo = "barrido"
        for t in candidatos:
            if not self._libre(piso, muro, t, t + ancho):
                motivo = "ocupado"
                continue
            if operacion == "batiente":
                cuadro = g.barrido(muro, t, ancho, hacia)
                if rect_destino is not None and not g.dentro(cuadro, rect_destino):
                    continue
                if any(g.solapan(cuadro, b) for b in self.barridos[piso]):
                    continue
                self.barridos[piso].append(cuadro)
            return t, None
        return None, motivo

    def _registrar(self, piso, muro, desde, ancho, clase, entre, abre_hacia, operacion) -> None:
        self.ocupados[piso].append((muro[0], muro[1], desde, desde + ancho))
        de, a = g.puntos(muro, desde, desde + ancho)
        self.aberturas.append({"id": f"A{len(self.aberturas) + 1}", "piso": piso, "clase": clase,
                               "entre": list(entre), "ancho_m": r2(ancho), "de_m": [r2(v) for v in de],
                               "a_m": [r2(v) for v in a], "abre_hacia": abre_hacia, "operacion": operacion})
        self.conectados.update(x for x in entre if x in self.recintos)

    # --- interiores ---

    def _muros_par(self, a: str, b: str) -> list:
        """[(letra desde a, muro)] compartidos entre el recinto `a` y el recinto o circulación `b`."""
        ra = self.recintos[a]
        rects_b = self.circ[b][1] if b in self.circ else [self.recintos[b]["rect"]]
        muros = [m for rb in rects_b for m in g.compartido(ra["rect"], rb)]
        for lado_de, rec in ((a, ra), (b, self.recintos.get(b))):
            if rec is None or not self.esp(rec["tipo"]).get("solo_lado_corto"):
                continue
            w, h = rec["rect"][2], rec["rect"][3]
            cortos = {"S", "N"} if w <= h else {"E", "O"}
            muros = [(l, m) for l, m in muros if (l if lado_de == a else g.OPUESTA[l]) in cortos]
        return sorted(muros, key=lambda lm: -g.largo(lm[1]))

    def interiores(self) -> None:
        pares = {}
        for a, b, _, vinculo in self.adyacencias:
            if a in self.circ:
                a, b = b, a
            if a not in self.recintos or (b not in self.recintos and b not in self.circ):
                continue
            clave = tuple(sorted((a, b))) if b in self.recintos else (a, b)
            if pares.get(clave) is None:
                pares[clave] = vinculo
        # un satélite (`una_abertura`) abre por un solo lado: primero a su anfitrión (el garaje al final), y si no
        # cabe, a la circulación; los demás recintos abren por todos sus pares comunicados
        opciones = {}
        for (a, b), v in pares.items():
            if v is None:
                continue
            for x, y in ((a, b), (b, a)) if b in self.recintos else ((a, b),):
                clase = v if y in self.recintos else self.esp(self.recintos[x]["tipo"])["hacia_circulacion"]
                hacia_garaje = y in self.recintos and self.recintos[y]["tipo"] == "garaje"
                opciones.setdefault(x, []).append((y in self.circ, hacia_garaje, (a, b), clase))
        abiertos, descartados = set(), set()
        for rid in self.recintos:
            if not self.esp(self.recintos[rid]["tipo"])["una_abertura"] or rid not in opciones:
                continue
            ultima = None
            for _, _, par, clase in sorted(opciones[rid], key=lambda o: (o[0], o[1])):
                if par in abiertos:          # otro satélite ya lo abrió
                    ultima = None
                    break
                if par in descartados:
                    continue
                ultima = self._interior(*par, clase)
                if ultima is None:
                    abiertos.add(par)
                    break
            if ultima is not None:
                self.falla(*ultima)
            descartados.update(par for _, _, par, _ in opciones[rid] if par not in abiertos)
        hechos = abiertos | descartados
        orden = sorted((k for k, v in pares.items() if v is not None and k not in hechos),
                       key=lambda k: k[1] in self.circ)
        for a, b in orden:
            clase = self.esp(self.recintos[a]["tipo"])["hacia_circulacion"] if b in self.circ else pares[(a, b)]
            error = self._interior(a, b, clase)
            if error is not None:
                self.falla(*error)

    def _interior(self, a: str, b: str, clase: str):
        """Ubica la abertura entre `a` y `b`; None si se pudo, o (regla, recinto, detalle) si no."""
        ra = self.recintos[a]
        piso = ra["piso"]
        muros = self._muros_par(a, b)
        if not muros:
            return ("sin_muro", a, f"no hay muro compartido utilizable con {b}")
        if clase == "abierto":
            letra, muro = muros[0]
            self._registrar(piso, muro, muro[2], g.largo(muro), "abierto", (a, b), None, None)
            return None
        if clase == "vano":
            for letra, muro in muros:
                ancho = min(self.cfg["puertas"]["vano_ancho_max_m"], g.largo(muro) - 2 * self.gen["marco_m"])
                desde = (muro[2] + muro[3] - ancho) / 2
                if ancho < 0.6:
                    ancho, desde = g.largo(muro), muro[2]
                if self._libre(piso, muro, desde, desde + ancho):
                    self._registrar(piso, muro, desde, ancho, "vano", (a, b), None, None)
                    return None
            return ("puerta_no_cabe", a, f"vano hacia {b}: muros ocupados")
        # puerta: abre hacia el recinto (desde la circulación) o hacia el menor de los dos (sin contar el garaje)
        rb = self.recintos.get(b)
        garaje = "garaje" in (ra["tipo"], rb["tipo"] if rb else None)
        if rb is None:
            destino = a
        else:
            candidatos = [x for x in (ra, rb) if x["tipo"] != "garaje"] or [ra, rb]
            destino = min(candidatos, key=lambda x: (x["area"], x["id"]))["id"]
        if garaje:
            clase, ancho, operacion = "cortafuego", self.cfg["puertas"]["cortafuego"]["ancho_m"], \
                self.cfg["puertas"]["cortafuego"]["operacion"]
        else:
            e = self.esp(self.recintos[destino]["tipo"])
            ancho, operacion = e["puerta_m"], e["operacion"]
        # si la hoja batiente no cabe sin chocar, una corrediza (de bolsillo) en el mismo muro; nunca la cortafuego
        operaciones = [operacion] + (["corrediza"] if operacion == "batiente" and not garaje else [])
        motivo = None
        for op in operaciones:
            for letra, muro in muros:
                hacia = g.OPUESTA[letra] if destino == a else letra
                t, motivo = self._ubicar_hoja(piso, muro, ancho, op, hacia, self.recintos[destino]["rect"])
                if t is not None:
                    self._registrar(piso, muro, t, ancho, clase, (a, b), destino if op == "batiente" else None, op)
                    return None
        regla = "puerta_no_cabe" if motivo == "no_cabe" else "barrido"
        return (regla, a, f"puerta de {r2(ancho)} m hacia {b}: "
                          + ("el muro compartido es más corto que la hoja y los marcos" if motivo == "no_cabe"
                             else "todas las posiciones chocan con otra hoja o salen del recinto"))

    # --- exteriores ---

    def muros_exteriores(self, rid: str) -> list:
        """[(letra, muro, fachada)] exteriores del recinto, más largos primero."""
        r = self.recintos[rid]
        salida = []
        for letra, lado in g.lados(r["rect"]).items():
            tramos = [(m[2], m[3]) for pid, rect in self.piezas[r["piso"]] if pid != rid
                      for l, m in g.compartido(r["rect"], rect) if l == letra]
            for muro in g.restar(lado, tramos):
                salida.append((letra, muro, self.lote.fachada(letra, muro)))
        return sorted(salida, key=lambda t: -g.largo(t[1]))

    def _puerta_exterior(self, rid, muros, ancho, operacion, clase) -> bool:
        r = self.recintos[rid]
        for letra, muro, fach in muros:
            if fach["lindero_m"] < self.gen["separacion_lindero"]["sin_aberturas_m"]:
                continue
            if operacion == "batiente":
                t, _ = self._ubicar_hoja(r["piso"], muro, ancho, operacion, g.OPUESTA[letra], r["rect"])
            else:
                c = self._candidatos(muro, ancho, self.gen["marco_m"])
                t = next((x for x in c if self._libre(r["piso"], muro, x, x + ancho)), None)
            if t is not None:
                self._registrar(r["piso"], muro, t, ancho, clase, (rid, EXTERIOR),
                                rid if operacion == "batiente" else None, operacion)
                return True
        return False

    def exteriores(self) -> list:
        avisos = []
        p = self.cfg["puertas"]
        entradas = [x for x in self.recintos.values() if x["tipo"] == "entrada"]
        if not entradas:
            self.falla("sin_puerta_principal", "-", "la planta no tiene recinto entrada")
        for x in entradas:
            muros = [m for m in self.muros_exteriores(x["id"]) if m[2]["tipo"] == "via"]
            muros.sort(key=lambda m: m[2]["posicion"] != "frente")
            if not self._puerta_exterior(x["id"], muros, p["principal"]["ancho_m"], p["principal"]["operacion"],
                                         "principal"):
                self.falla("sin_puerta_principal", x["id"], "ningún muro a la vía admite la puerta principal")
        for x in (x for x in self.recintos.values() if x["tipo"] == "garaje"):
            ancho = self.autos * p["porton_por_auto_m"]
            muros = [m for m in self.muros_exteriores(x["id"]) if m[2]["tipo"] == "via"]
            if not self._puerta_exterior(x["id"], muros, ancho, "seccional", "porton"):
                self.falla("porton_no_cabe", x["id"], f"ningún muro a la vía admite un portón de {r2(ancho)} m "
                                                      f"({self.autos} autos)")
        for tipo in self.cfg["puerta_patio"]:
            hecho = False
            for x in (x for x in self.recintos.values() if x["tipo"] == tipo and x["piso"] == 1):
                muros = [m for m in self.muros_exteriores(x["id"])
                         if m[2]["posicion"] == "fondo" or m[2]["tipo"] == "patio"]
                if self._puerta_exterior(x["id"], muros, p["exterior"]["ancho_m"], p["exterior"]["operacion"],
                                         "exterior"):
                    hecho = True
                    break
            if hecho:
                break
        else:
            avisos.append(f"{self.id}: sin puerta al patio (ningún recinto de puerta_patio tiene muro al fondo)")
        return avisos

    # --- ventanas ---

    def ventanas_recinto(self, rid: str) -> None:
        r = self.recintos[rid]
        e = self.esp(r["tipo"])
        if e["luz"] == "ninguna" and not e.get("egreso"):
            return
        v, sl = self.vent, self.gen["separacion_lindero"]
        area = r["area"]
        frac = v["fraccion_operable"][e["ventana"]]
        req_luz = self.gen["luz_pct"] / 100 * area if e["luz"] == "requerida" else 0.0
        req_vent = self.gen["ventilacion_pct"] / 100 * area if e["luz"] == "requerida" else 0.0
        falta = max(req_luz, req_vent / frac)
        tramos = []
        for letra, muro, fach in self.muros_exteriores(rid):
            if fach["lindero_m"] < sl["sin_aberturas_m"] - g.EPS:
                continue
            tope = math.inf
            if fach["lindero_m"] < sl["limitado_m"] - g.EPS:
                tope = sl["limitado_pct"] / 100 * g.largo(muro) * self.gen["altura_muro_m"] / v["alto_m"]
            usados = [(d - v["marco_m"], h + v["marco_m"]) for eje, f, d, h in self.ocupados[r["piso"]]
                      if eje == muro[0] and abs(f - muro[1]) < g.EPS]
            for sub in g.restar(muro, usados):
                cap = min(v["ancho_max_m"], g.largo(sub) - 2 * v["marco_m"], tope)
                if cap >= v["ancho_min_m"] - g.EPS:
                    tramos.append((cap, sub, fach, tope))
        tramos.sort(key=lambda t: -t[0])
        con_fachada = bool(tramos)
        egreso_min = self._ancho_egreso(e, r["piso"]) if e.get("egreso") else 0.0
        hechas = []
        while tramos:
            cap, sub, fach, tope = tramos.pop(0)
            if e["luz"] == "opcional" and hechas:
                break
            if e["luz"] == "requerida" and falta <= g.EPS and (not e.get("egreso") or hechas):
                break
            ancho = max(v["ancho_min_m"], _techo(falta / v["alto_m"]) if falta > 0 else 0.0)
            if not hechas and e.get("egreso"):
                ancho = max(ancho, egreso_min)
            if ancho <= cap:
                desde = (sub[2] + sub[3] - ancho) / 2          # una sola ventana basta: centrada
            else:
                ancho = cap                                    # falta más: al comienzo del muro y el resto, a la cola
                desde = sub[2] + v["marco_m"]
                resto = (sub[0], sub[1], desde + ancho, sub[3])
                tope -= ancho
                cap_resto = min(v["ancho_max_m"], g.largo(resto) - 2 * v["marco_m"], tope)
                if cap_resto >= v["ancho_min_m"] - g.EPS:
                    tramos.append((cap_resto, resto, fach, tope))
            de, a = g.puntos(sub, desde, desde + ancho)
            self.ocupados[r["piso"]].append((sub[0], sub[1], desde, desde + ancho))
            egreso = bool(e.get("egreso")) and ancho >= egreso_min - g.EPS and v["antepecho_m"] <= \
                v["egreso"]["antepecho_max_m"]
            fila = {"id": None, "piso": r["piso"], "recinto": rid, "fachada": fach["tipo"], "posicion": fach["posicion"],
                    "de_m": [r2(x) for x in de], "a_m": [r2(x) for x in a], "ancho_m": r2(ancho),
                    "alto_m": v["alto_m"], "antepecho_m": v["antepecho_m"], "operacion": e["ventana"],
                    "egreso": egreso}
            hechas.append(fila)
            falta -= ancho * v["alto_m"]
        for fila in hechas:
            fila["id"] = f"V{len(self.ventanas) + 1}"
            self.ventanas.append(fila)
        vidrio = sum(f["ancho_m"] * f["alto_m"] for f in hechas)
        if e["luz"] == "requerida" and not con_fachada:
            self.falla("sin_fachada", rid, "habitable sin muro exterior que admita ventanas")
        elif e["luz"] == "requerida" and vidrio < req_luz - 0.005:
            self.falla("luz_insuficiente", rid, f"vidrio {r2(vidrio)} m² < {r2(req_luz)} m² (R325, antes R303.1)")
        cumple_egreso = any(f["egreso"] for f in hechas) if e.get("egreso") else None
        if cumple_egreso is False:
            self.falla("egreso", rid, "sin ventana de escape (R319, antes R310)" if not hechas
                       else "ninguna ventana cumple el área o el ancho libres de escape (R319, antes R310)")
        if e["luz"] == "requerida" or e.get("egreso"):
            self.cumplimiento.append({
                "recinto": rid, "piso": r["piso"], "area_m2": r1(area), "luz_req_m2": r2(req_luz),
                "luz_m2": r2(vidrio), "vent_req_m2": r2(req_vent), "vent_m2": r2(vidrio * frac),
                "egreso": cumple_egreso,
                "ok": not any(f["recinto"] == rid and f["regla"] in ("sin_fachada", "luz_insuficiente", "egreso")
                              for f in self.fallas)})

    def _ancho_egreso(self, e: dict, piso: int) -> float:
        v = self.vent
        eg, (fa, fh) = v["egreso"], v["neto"][e["ventana"]]
        area_min = eg["area_neta_min_suelo_m2"] if piso == 1 else eg["area_neta_min_m2"]
        if v["alto_m"] * fh < eg["alto_neto_min_m"]:
            return math.inf
        return _techo(max(eg["ancho_neto_min_m"] / fa, area_min / (v["alto_m"] * fh * fa)))

    def resolver(self) -> tuple[dict, list]:
        self.interiores()
        avisos = self.exteriores()
        for rid in self.recintos:
            self.ventanas_recinto(rid)
        for rid in self.recintos:
            if rid not in self.conectados:
                self.falla("sin_acceso", rid, "ninguna puerta, vano o abertura lo comunica")
        return {"id": self.id, "aberturas": self.aberturas, "ventanas": self.ventanas,
                "cumplimiento": self.cumplimiento, "fallas": self.fallas}, avisos


# --- todo el 05 ------------------------------------------------------------------------------------------------

def ubicar_aberturas(plantas: dict, sitio: dict, envolvente: dict, cfg: dict, generado: str, entradas: dict,
                     archivos: dict) -> dict:
    """El contenido de 06_aberturas.yaml. Lanza ErrorValidacion con todas las fallas de las entradas.

    `archivos` = {plantas, envolvente, sitio, aberturas} -> ruta. La vigencia (05 ← 02 ← 01) la revisa el caso de uso.
    """
    fallas = validar_plantas(plantas, archivos["plantas"]) + validar_sitio(sitio, archivos["sitio"])
    fallas += validar_envolvente(envolvente, archivos["envolvente"])
    perfil = plantas.get("perfil") if isinstance(plantas, dict) else None
    fallas += validar_aberturas(cfg, archivos["aberturas"], perfil)
    if fallas:
        raise ErrorValidacion(fallas)
    lote = Lote(sitio)
    autos = max(1, int((envolvente.get("exigencias") or {}).get("parqueaderos_min", 1) or 1))
    filas, avisos = [], []
    conocidos = set(cfg["espacios"])
    desconocidos = sorted({x["tipo"] for p in plantas["plantas"] for q in p["pisos"].values()
                           for x in q["recintos"] if x["tipo"] not in conocidos})
    avisos += [f"tipo {t} sin fila en aberturas.yaml: usa por_defecto" for t in desconocidos]
    for p in plantas["plantas"]:
        fila, a = _Planta(p, cfg, lote, autos).resolver()
        filas.append(fila)
        avisos += a
    por_regla = {}
    for f in (f for p in filas for f in p["fallas"]):
        por_regla[f["regla"]] = por_regla.get(f["regla"], 0) + 1
    return {
        "meta": construir_meta(esquemas.ABERTURAS, 6, generado, entradas),
        "perfil": perfil,
        "resumen": {"plantas": len(filas), "sin_fallas": sum(1 for p in filas if not p["fallas"]),
                    "aberturas": sum(len(p["aberturas"]) for p in filas),
                    "ventanas": sum(len(p["ventanas"]) for p in filas),
                    "fallas_por_regla": dict(sorted(por_regla.items()))},
        "advertencias": avisos,
        "plantas": filas,
    }
