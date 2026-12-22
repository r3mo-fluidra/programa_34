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
from programa_34.m6_aberturas import recorridos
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
            # los anexos (guardado del 05, plantas@2) son parte de su recinto: su muro con él no es exterior
            anexos = [(x["id"], a["rect_m"]) for x in q["recintos"] for a in x.get("anexos", [])]
            self.piezas[piso] = [(x["id"], x["rect_m"]) for x in q["recintos"]] + anexos + otros
        self.adyacencias = planta["adyacencias"]
        self.aberturas, self.ventanas, self.cumplimiento, self.fallas = [], [], [], []
        self.barridos = {p: [] for p in self.piezas}       # cuadrados de las hojas batientes, por piso
        self.ocupados = {p: [] for p in self.piezas}       # (eje, fijo, desde, hasta) de cada abertura, por piso
        self.exteriores_por_piso = {p: [] for p in self.piezas}   # (eje, fijo, desde, hasta, alto) de puertas y ventanas
        self.avisos = []
        self.vidrio_puertas = {}      # recinto -> ancho × alto de sus puertas exteriores vidriadas
        self.candidatos = self._candidatos_accesibles()   # R328.1.3: {grupo: [recintos del nivel de entrada]}
        self.objetivo = {c[0] for c in self.candidatos.values() if c}

    def _candidatos_accesibles(self) -> dict:
        """CRC R328.1.3: un dormitorio y un baño del nivel de entrada (o del piso más bajo que tenga uno) con puerta
        de paso libre >= `paso_libre_min_m`. Por grupo, los candidatos en orden; el primero es el objetivo."""
        pa = self.cfg.get("puerta_accesible")
        if not pa:
            return {}
        salida = {}
        for grupo in ("dormitorios", "banos"):
            ids = [r for r in self.recintos.values() if r["tipo"] in pa[grupo]]
            if ids:
                piso = min(r["piso"] for r in ids)
                salida[grupo] = [r["id"] for r in sorted(ids, key=lambda r: (pa[grupo].index(r["tipo"]), r["id"]))
                                 if r["piso"] == piso]
        return salida

    def _accesible(self, rid: str) -> bool:
        """Todas las puertas y vanos de `rid` (salvo a sus satélites) dejan el paso libre de R328.1.3."""
        minimo = self.cfg["puerta_accesible"]["paso_libre_min_m"]
        pasos = [a for a in self.aberturas if rid in a["entre"] and a["clase"] in ("puerta", "vano")
                 and not any(x in self.recintos and x != rid and self.esp(self.recintos[x]["tipo"])["una_abertura"]
                             for x in a["entre"])]
        return bool(pasos) and all(a["paso_libre_m"] >= minimo - 0.005 for a in pasos)

    def _verificar_accesible(self) -> None:
        for grupo, ids in self.candidatos.items():
            if ids and not any(self._accesible(r) for r in ids):
                self.falla("accesibilidad_puerta", ids[0], f"ningún recinto de {grupo} del nivel de entrada tiene "
                           f"puerta de {self.cfg['puerta_accesible']['paso_libre_min_m']} m libres (CRC R328.1.3)")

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

    def _ubicar_hoja(self, piso, muro, ancho, operacion, hacia, rect_destino, bolsillo=False, marco=None):
        """Posición de una puerta sobre el muro, o (None, motivo).

        Batiente: muro libre de `manija_m` al menos de un lado (el de la manija) y barrido sin choques dentro del
        recinto al que abre. Corrediza de bolsillo: muro libre de ancho + `bolsillo_m` a un costado, que se reserva.
        """
        candidatos = self._candidatos(muro, ancho, self.gen["marco_m"] if marco is None else marco)
        if not candidatos:
            return None, "no_cabe"
        motivo = "barrido"
        for t in candidatos:
            if not self._libre(piso, muro, t, t + ancho):
                motivo = "ocupado"
                continue
            if operacion == "batiente":
                if max(t - muro[2], muro[3] - t - ancho) < self.gen["manija_m"] - g.EPS:
                    motivo = "no_cabe"
                    continue
                cuadro = g.barrido(muro, t, ancho, hacia)
                if rect_destino is not None and not g.dentro(cuadro, rect_destino):
                    continue
                if any(g.solapan(cuadro, b) for b in self.barridos[piso]):
                    continue
                self.barridos[piso].append(cuadro)
            elif bolsillo:
                b = ancho + self.gen["bolsillo_m"]
                cavidad = next(((d, h) for d, h in ((t - b, t), (t + ancho, t + ancho + b))
                                if d >= muro[2] - g.EPS and h <= muro[3] + g.EPS and self._libre(piso, muro, d, h)),
                               None)
                if cavidad is None:
                    motivo = "bolsillo"
                    continue
                self.ocupados[piso].append((muro[0], muro[1], *cavidad))
            return t, None
        return None, motivo

    def _registrar(self, piso, muro, desde, ancho, clase, entre, abre_hacia, operacion, montaje=None) -> None:
        """Agrega la abertura. `bisagra` (batientes): el extremo (de o a) con menos muro libre, contra el que se
        apoya la hoja; la manija queda del otro lado. `montaje` (corredizas): bolsillo, dos_hojas o panel_fijo.
        `paso_libre_m`: la hoja menos `puertas.descuento_paso_libre_m` de su operación (vanos y portones: el ancho);
        las de bolsillo publican `cavidad_m` y la cortafuego sus `herrajes` (R302.5.1)."""
        self.ocupados[piso].append((muro[0], muro[1], desde, desde + ancho))
        de, a = g.puntos(muro, desde, desde + ancho)
        bisagra = None
        if operacion == "batiente":
            bisagra = "de" if desde - muro[2] <= muro[3] - desde - ancho + g.EPS else "a"
        descuento = (self.cfg["puertas"].get("descuento_paso_libre_m") or {}).get(operacion, 0.0)
        fila = {"id": f"A{len(self.aberturas) + 1}", "piso": piso, "clase": clase, "entre": list(entre),
                "ancho_m": r2(ancho), "paso_libre_m": r2(ancho - descuento), "de_m": [r2(v) for v in de],
                "a_m": [r2(v) for v in a], "abre_hacia": abre_hacia, "operacion": operacion, "bisagra": bisagra,
                "montaje": montaje}
        if montaje == "bolsillo":
            fila["cavidad_m"] = r2(ancho + self.gen["bolsillo_m"])     # muro hueco a un costado: sin instalaciones
        if clase == "cortafuego":
            cf = self.cfg["puertas"]["cortafuego"]
            fila["herrajes"] = {k: cf.get(k) for k in ("autocierre", "autotrabado", "hoja")}   # R302.5.1
        self.aberturas.append(fila)
        if EXTERIOR in entre:
            alto = self.cfg["puertas"]["porton_alto_m"] if clase == "porton" else self.gen["altura_puerta_m"]
            self.exteriores_por_piso[piso].append((muro[0], muro[1], desde, desde + ancho, alto))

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
        # el garaje nunca abre a un dormitorio (R302.5.1): ese vínculo del 05 no se abre
        for (a, b), v in pares.items():
            if v is None or b not in self.recintos:
                continue
            tipos = (self.recintos[a]["tipo"], self.recintos[b]["tipo"])
            if "garaje" in tipos and any(self.esp(t).get("egreso") for t in tipos):
                pares[(a, b)] = None
                self.avisos.append(f"{self.id}: {a}–{b} sin abertura (el garaje no abre a un dormitorio, R302.5.1)")
        # un satélite (`una_abertura`) abre por un solo lado: primero a sus `anfitriones` (si los tiene) o a
        # cualquier recinto vinculado (el garaje al final), y si no cabe, a la circulación; los demás recintos abren
        # por todos sus pares comunicados
        opciones = {}
        for (a, b), v in pares.items():
            if v is None:
                continue
            for x, y in ((a, b), (b, a)) if b in self.recintos else ((a, b),):
                clase = v if y in self.recintos else self.esp(self.recintos[x]["tipo"])["hacia_circulacion"]
                opciones.setdefault(x, []).append((self._orden_satelite(x, y), (a, b), clase))
        abiertos, descartados = set(), set()
        for rid in self.recintos:
            if not self.esp(self.recintos[rid]["tipo"])["una_abertura"] or rid not in opciones:
                continue
            ultima = None
            for _, par, clase in sorted(opciones[rid], key=lambda o: o[0]):     # estable: orden del 05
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
            descartados.update(par for _, par, _ in opciones[rid] if par not in abiertos)
        hechos = abiertos | descartados
        orden = sorted((k for k, v in pares.items() if v is not None and k not in hechos),
                       key=lambda k: k[1] in self.circ)
        for a, b in orden:
            clase = self.esp(self.recintos[a]["tipo"])["hacia_circulacion"] if b in self.circ else pares[(a, b)]
            error = self._interior(a, b, clase)
            if error is not None:
                self.falla(*error)

    def _orden_satelite(self, x: str, y: str) -> tuple:
        """Clave de orden de la abertura de un satélite `x` hacia `y`: anfitriones, otros recintos, garaje,
        circulación; con `anfitriones`, la circulación va antes que los recintos que no están en la lista."""
        anfitriones = self.esp(self.recintos[x]["tipo"]).get("anfitriones")
        tipo = self.recintos[y]["tipo"] if y in self.recintos else None
        if anfitriones is not None:
            if tipo in anfitriones:
                return (0, anfitriones.index(tipo))
            return (1 if tipo is None else 2, 0)
        return (2 if tipo is None else 1 if tipo == "garaje" else 0, 0)

    def _ancho_puerta(self, e: dict, muro) -> float:
        """Ancho de la hoja: el de la fila del tipo, o (closets y despensas) un % del frente hasta un tope; si así
        queda más angosta que una corrediza de dos hojas, todo el frente libre (va plegable)."""
        if "puerta_frente_pct" not in e:
            return e["puerta_m"]
        libre = g.largo(muro) - 2 * self.gen["marco_m"]
        ancho = min(e["puerta_max_m"], max(e["puerta_m"], e["puerta_frente_pct"] / 100 * g.largo(muro)), libre)
        if ancho < self.cfg["puertas"]["dos_hojas_min_m"] - g.EPS:
            ancho = min(e["puerta_max_m"], libre)
        return r2(ancho)

    def _interior(self, a: str, b: str, clase: str):
        """Ubica la abertura entre `a` y `b`; None si se pudo, o (regla, recinto, detalle) si no. Si uno de los dos es
        el objetivo de R328.1.3 (y el otro no es su satélite), prueba primero la hoja accesible; si no cabe, pasa el
        objetivo al siguiente candidato de su grupo y abre con la hoja normal."""
        obj = next((x for x in (a, b) if x in self.objetivo), None)
        otro = b if obj == a else a
        if obj and clase == "puerta" and not (otro in self.recintos
                                              and self.esp(self.recintos[otro]["tipo"])["una_abertura"]):
            if self._abrir(a, b, clase, self.cfg["puerta_accesible"]["hoja_m"]) is None:
                return None
            self.objetivo.discard(obj)
            for ids in self.candidatos.values():
                if obj in ids and ids.index(obj) + 1 < len(ids):
                    self.objetivo.add(ids[ids.index(obj) + 1])
        return self._abrir(a, b, clase)

    def _abrir(self, a: str, b: str, clase: str, hoja_min: float = 0.0):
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
        if garaje and rb is None:
            return self._cortafuego_a_circulacion(a, b)
        if rb is None:
            destino = a
        else:
            candidatos = [x for x in (ra, rb) if x["tipo"] != "garaje"] or [ra, rb]
            destino = min(candidatos, key=lambda x: (x["area"], x["id"]))["id"]
        e = self.esp(self.recintos[destino]["tipo"])
        if garaje:
            clase, operacion = "cortafuego", self.cfg["puertas"]["cortafuego"]["operacion"]
            e = {"puerta_m": self.cfg["puertas"]["cortafuego"]["ancho_m"]}
        else:
            operacion = e["operacion"]
            if rb is not None and "puerta_frente_pct" not in e:
                # entre dos recintos manda la puerta más ancha de los dos (baño–vestier: la del baño)
                otro = self.esp((rb if destino == a else ra)["tipo"])
                if "puerta_frente_pct" not in otro:
                    e = {**e, "puerta_m": max(e["puerta_m"], otro["puerta_m"])}
        # si la hoja batiente no cabe sin chocar, una corrediza de bolsillo en el mismo muro; nunca la cortafuego.
        # La corrediza de un closet ancho (puerta_frente_pct) es de dos hojas que se cruzan: sin bolsillo
        operaciones = [operacion] + (["corrediza"] if operacion == "batiente" and not garaje else [])
        if hoja_min and "puerta_frente_pct" not in e:
            e = {**e, "puerta_m": max(e["puerta_m"], hoja_min)}
        motivo, ancho = None, e["puerta_m"]
        for op in operaciones:
            for letra, muro in muros:
                ancho = self._ancho_puerta(e, muro)
                hacia = g.OPUESTA[letra] if destino == a else letra
                t, motivo = self._ubicar_hoja(piso, muro, ancho, op, hacia, self.recintos[destino]["rect"],
                                              bolsillo=op == "corrediza" and "puerta_frente_pct" not in e)
                if t is not None:
                    montaje = None if op != "corrediza" else "dos_hojas" if "puerta_frente_pct" in e else "bolsillo"
                    if montaje == "dos_hojas" and ancho < self.cfg["puertas"]["dos_hojas_min_m"] - g.EPS:
                        montaje = "plegable"
                    self._registrar(piso, muro, t, ancho, clase, (a, b), destino if op == "batiente" else None, op,
                                    montaje)
                    return None
        regla = "barrido" if motivo == "barrido" else "puerta_no_cabe"
        return (regla, a, f"puerta de {r2(ancho)} m hacia {b}: " + {
            "no_cabe": "el muro compartido es más corto que la hoja, los marcos y la manija",
            "bolsillo": "no queda muro libre para el bolsillo de la corrediza",
            "ocupado": "el muro compartido ya está ocupado por otras aberturas",
        }.get(motivo, "todas las posiciones chocan con otra hoja o salen del recinto"))

    def _cortafuego_a_circulacion(self, garaje: str, cid: str):
        """La cortafuego entre el garaje y la circulación abre hacia la casa (cierra sola contra el marco y no pega
        contra el auto); si su barrido no cabe en la circulación, hacia el garaje, con aviso."""
        ra = self.recintos[garaje]
        piso = ra["piso"]
        cf = self.cfg["puertas"]["cortafuego"]
        ancho, op = cf["ancho_m"], cf["operacion"]
        tramos = [(letra, muro, rect) for rect in self.circ[cid][1] for letra, muro in g.compartido(ra["rect"], rect)]
        tramos.sort(key=lambda t: -g.largo(t[1]))
        for letra, muro, rect in tramos:
            t, _ = self._ubicar_hoja(piso, muro, ancho, op, letra, rect)
            if t is not None:
                self._registrar(piso, muro, t, ancho, "cortafuego", (garaje, cid), cid, op)
                return None
        for letra, muro, _ in tramos:
            t, motivo = self._ubicar_hoja(piso, muro, ancho, op, g.OPUESTA[letra], ra["rect"])
            if t is not None:
                self._registrar(piso, muro, t, ancho, "cortafuego", (garaje, cid), garaje, op)
                self.avisos.append(f"{self.id}: la cortafuego {garaje}–{cid} abre hacia el garaje (su barrido no "
                                   "cabe en la circulación)")
                return None
        if not tramos:
            return ("sin_muro", garaje, f"no hay muro compartido utilizable con {cid}")
        return ("puerta_no_cabe", garaje, f"cortafuego de {r2(ancho)} m hacia {cid}: muros ocupados o cortos")

    # --- exteriores ---

    def muros_exteriores(self, rid: str) -> list:
        """[(letra, muro, fachada)] exteriores del recinto, más largos primero."""
        return self._muros_exteriores_rect(self.recintos[rid]["piso"], self.recintos[rid]["rect"])

    def _muros_exteriores_rect(self, piso: int, rect_m) -> list:
        """[(letra, muro, fachada)] del rectángulo que no tocan otra pieza del piso, más largos primero."""
        salida = []
        for letra, lado in g.lados(rect_m).items():
            tramos = [(m[2], m[3]) for _, rect in self.piezas[piso] if rect != rect_m
                      for l, m in g.compartido(rect_m, rect) if l == letra]
            for muro in g.restar(lado, tramos):
                salida.append((letra, muro, self.lote.fachada(letra, muro)))
        return sorted(salida, key=lambda t: -g.largo(t[1]))

    def _puerta_exterior(self, rid, muros, ancho, operacion, clase, centrar=False, vidriada=False, rect=None) -> bool:
        """Puerta exterior desde el recinto `rid` (o desde el rectángulo `rect` de la circulación `rid`)."""
        piso = self.recintos[rid]["piso"] if rid in self.recintos else self.circ[rid][0]
        rect = rect or self.recintos[rid]["rect"]
        r = {"piso": piso, "rect": rect}
        for letra, muro, fach in muros:
            if fach["lindero_m"] < self.gen["separacion_lindero"]["sin_aberturas_m"]:
                continue
            marco = self.gen["marco_exterior_m"]
            if operacion == "batiente":
                t, _ = self._ubicar_hoja(r["piso"], muro, ancho, operacion, g.OPUESTA[letra], r["rect"], marco=marco)
            else:
                c = self._candidatos(muro, ancho, marco)
                if centrar and c:                              # el centro exacto primero; si no, el más cercano
                    medio = (muro[2] + muro[3]) / 2
                    c = [medio - ancho / 2] + sorted(c, key=lambda x: (round(abs(x + ancho / 2 - medio), 6), x))
                t = next((x for x in c if self._libre(r["piso"], muro, x, x + ancho)), None)
            if t is not None:
                self._registrar(r["piso"], muro, t, ancho, clase, (rid, EXTERIOR),
                                rid if operacion == "batiente" else None, operacion,
                                "panel_fijo" if operacion == "corrediza" else None)
                if vidriada:
                    self.vidrio_puertas[rid] = self.vidrio_puertas.get(rid, 0.0) + ancho * self.gen["altura_puerta_m"]
                return True
        return False

    def exteriores(self) -> None:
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
            if not self._puerta_exterior(x["id"], muros, ancho, "seccional", "porton", centrar=True):
                self.falla("porton_no_cabe", x["id"], f"ningún muro a la vía admite un portón de {r2(ancho)} m "
                                                      f"({self.autos} autos)")
        if not (self._patio(self.cfg["puerta_patio"], p["patio"])
                or self._patio(self.cfg["puerta_patio_servicio"], p["exterior"])
                or self._patio_desde_circulacion(p["exterior"])):
            self.avisos.append(f"{self.id}: sin puerta al patio (ni los recintos de puerta_patio y "
                               "puerta_patio_servicio ni la circulación del piso 1 tienen muro libre al fondo)")

    def _patio_desde_circulacion(self, puerta: dict) -> bool:
        """Último recurso: la puerta de servicio al patio desde la circulación del piso 1."""
        for cid, (piso, rects) in self.circ.items():
            if piso != 1:
                continue
            for rect in rects:
                muros = [m for m in self._muros_exteriores_rect(piso, rect)
                         if m[2]["posicion"] == "fondo" or m[2]["tipo"] == "patio"]
                if self._puerta_exterior(cid, muros, puerta["ancho_m"], puerta["operacion"], "exterior", rect=rect):
                    return True
        return False

    def _patio(self, tipos: list, puerta: dict) -> bool:
        """Puerta al patio en el primer recinto del piso 1 de `tipos` (en ese orden) con muro al fondo o a un patio."""
        for tipo in tipos:
            for x in (x for x in self.recintos.values() if x["tipo"] == tipo and x["piso"] == 1):
                muros = [m for m in self.muros_exteriores(x["id"])
                         if m[2]["posicion"] == "fondo" or m[2]["tipo"] == "patio"]
                if self._puerta_exterior(x["id"], muros, puerta["ancho_m"], puerta["operacion"], "exterior",
                                         vidriada=puerta.get("vidriada", False)):
                    return True
        return False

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
        vf = v["vidrio_fraccion"]
        puerta = self.vidrio_puertas.get(rid, 0.0)          # una corrediza de vidrio al patio da luz y ventilación
        frac_puerta = v["fraccion_operable"]["corrediza"]
        falta = max(req_luz - puerta * vf, (req_vent - puerta * vf * frac_puerta) / frac) / vf   # ancho × alto de
        # ventana que falta (el vidrio es vf de eso)
        tramos, topes = [], {}
        for letra, muro, fach in self.muros_exteriores(rid):
            if fach["lindero_m"] < sl["sin_aberturas_m"] - g.EPS:
                continue
            topes[muro] = self._tope_lindero(r["piso"], muro, fach)
            usados = [(d - v["marco_m"], h + v["marco_m"]) for eje, f, d, h in self.ocupados[r["piso"]]
                      if eje == muro[0] and abs(f - muro[1]) < g.EPS]
            for sub in g.restar(muro, usados):
                cap = min(v["ancho_max_m"], g.largo(sub) - 2 * v["marco_m"], topes[muro])
                if cap >= v["ancho_min_m"] - g.EPS:
                    tramos.append((cap, sub, fach, muro))
        tramos.sort(key=lambda t: -t[0])
        con_fachada = bool(tramos) or puerta > 0
        egreso_min = self._ancho_egreso(e, r["piso"]) if e.get("egreso") else 0.0
        hechas = []
        while tramos:
            cap, sub, fach, muro = tramos.pop(0)
            cap = min(cap, topes[muro])                        # otra ventana del mismo muro ya gastó parte del tope
            if cap < v["ancho_min_m"] - g.EPS:
                continue
            if e["luz"] == "opcional" and hechas:
                break
            if e["luz"] == "requerida" and falta <= g.EPS and (not e.get("egreso") or hechas):
                break
            ancho = max(v["ancho_min_m"], _techo(falta / v["alto_m"]) if falta > 0 else 0.0)
            if not hechas and e.get("egreso"):
                ancho = max(ancho, egreso_min)
                n = self._hojas(e["ventana"], ancho)
                if ancho / n < egreso_min - g.EPS:          # repartida en hojas, cada una debe servir de escape
                    ancho = _techo(n * egreso_min)
            if ancho <= cap:
                desde = (sub[2] + sub[3] - ancho) / 2          # una sola ventana basta: centrada
            else:
                ancho = cap                                    # falta más: al comienzo del muro y el resto, a la cola
                desde = sub[2] + v["marco_m"]
                resto = (sub[0], sub[1], desde + ancho, sub[3])
                cap_resto = min(v["ancho_max_m"], g.largo(resto) - 2 * v["marco_m"], topes[muro] - ancho)
                if cap_resto >= v["ancho_min_m"] - g.EPS:
                    tramos.append((cap_resto, resto, fach, muro))
            topes[muro] -= ancho
            de, a = g.puntos(sub, desde, desde + ancho)
            self.ocupados[r["piso"]].append((sub[0], sub[1], desde, desde + ancho))
            self.exteriores_por_piso[r["piso"]].append((sub[0], sub[1], desde, desde + ancho, v["alto_m"]))
            egreso = bool(e.get("egreso")) and ancho / self._hojas(e["ventana"], ancho) >= egreso_min - g.EPS \
                and v["antepecho_m"] <= v["egreso"]["antepecho_max_m"]
            fila = {"id": None, "piso": r["piso"], "recinto": rid, "fachada": fach["tipo"], "posicion": fach["posicion"],
                    "de_m": [r2(x) for x in de], "a_m": [r2(x) for x in a], "ancho_m": r2(ancho),
                    "alto_m": v["alto_m"], "antepecho_m": v["antepecho_m"], "operacion": e["ventana"],
                    "egreso": egreso}
            hechas.append(fila)
            falta -= ancho * v["alto_m"]
        for fila in hechas:
            fila["id"] = f"V{len(self.ventanas) + 1}"
            self.ventanas.append(fila)
        vidrio = (sum(f["ancho_m"] * f["alto_m"] for f in hechas) + puerta) * vf
        ventilacion = (sum(f["ancho_m"] * f["alto_m"] for f in hechas) * frac + puerta * frac_puerta) * vf
        if e["luz"] == "requerida" and not con_fachada:
            self.falla("sin_fachada", rid, "habitable sin muro exterior que admita ventanas")
        elif e["luz"] == "requerida" and vidrio < req_luz - 0.005:
            self.falla("luz_insuficiente", rid, f"vidrio {r2(vidrio)} m² < {r2(req_luz)} m² (R325.1.1, antes R303.1)")
        cumple_egreso = any(f["egreso"] for f in hechas) if e.get("egreso") else None
        if cumple_egreso is False:
            self.falla("egreso", rid, "sin ventana de escape (R319.1, antes R310)" if not hechas
                       else "ninguna ventana cumple el área o el ancho libres de escape (R319.2, antes R310)")
        if e["luz"] == "requerida" or e.get("egreso"):
            self.cumplimiento.append({
                "recinto": rid, "piso": r["piso"], "area_m2": r1(area), "luz_req_m2": r2(req_luz),
                "luz_m2": r2(vidrio), "vent_req_m2": r2(req_vent), "vent_m2": r2(ventilacion),
                "egreso": cumple_egreso,
                "ok": not any(f["recinto"] == rid and f["regla"] in ("sin_fachada", "luz_insuficiente", "egreso")
                              for f in self.fallas)})

    def _tope_lindero(self, piso: int, muro, fach: dict) -> float:
        """Ancho de ventana que admite el muro por CRC R302.1: sin tope lejos del lindero; cerca, el 25 % del área
        del muro menos las puertas y ventanas que ya tiene."""
        sl, v = self.gen["separacion_lindero"], self.vent
        if fach["lindero_m"] >= sl["limitado_m"] - g.EPS:
            return math.inf
        hechas = sum((min(h, muro[3]) - max(d, muro[2])) * alto
                     for eje, f, d, h, alto in self.exteriores_por_piso[piso]
                     if eje == muro[0] and abs(f - muro[1]) < g.EPS and min(h, muro[3]) > max(d, muro[2]))
        return max(0.0, sl["limitado_pct"] / 100 * g.largo(muro) * self.gen["altura_muro_m"] - hechas) / v["alto_m"]

    def _hojas(self, operacion: str, ancho: float) -> int:
        """Número de hojas iguales de una ventana (`ventanas.hoja_max_m` por operación; sin dato, una)."""
        tope = self.vent.get("hoja_max_m", {}).get(operacion)
        return max(1, math.ceil(ancho / tope - 1e-9)) if tope else 1

    def _ancho_egreso(self, e: dict, piso: int) -> float:
        v = self.vent
        eg, (fa, fh) = v["egreso"], v["neto"][e["ventana"]]
        area_min = eg["area_neta_min_suelo_m2"] if piso == 1 else eg["area_neta_min_m2"]
        if v["alto_m"] * fh < eg["alto_neto_min_m"]:
            return math.inf
        return _techo(max(eg["ancho_neto_min_m"] / fa, area_min / (v["alto_m"] * fh * fa),
                          v.get("hoja_egreso_min_m", 0.0)))

    def resolver(self) -> tuple[dict, list]:
        self.interiores()
        self._verificar_accesible()
        self.exteriores()
        for rid in self.recintos:
            self.ventanas_recinto(rid)
        tipos = {rid: r["tipo"] for rid, r in self.recintos.items()}
        piso_de = {**{rid: r["piso"] for rid, r in self.recintos.items()}, **{c: p for c, (p, _) in self.circ.items()}}
        llega = recorridos.alcanzables(self.aberturas, tipos, piso_de)
        conectados = {x for a in self.aberturas for x in a["entre"]}
        for rid in self.recintos:
            if rid not in conectados:
                self.falla("sin_acceso", rid, "ninguna puerta, vano o abertura lo comunica")
            elif rid not in llega:
                self.falla("sin_acceso", rid, "no se llega desde la entrada: sus aberturas solo dan a recintos aislados")
        self._avisos_garaje()
        for rid in recorridos.dormitorios_sin_bano(self.aberturas, tipos, piso_de, self.cfg["bano_de_dormitorio"]):
            self.falla("sin_bano", rid, "no llega a un baño completo sin pasar por otro dormitorio o la suite")
        if "bano_de_habitable" in self.cfg:
            for rid in recorridos.dormitorios_sin_bano(self.aberturas, tipos, piso_de, self.cfg["bano_de_habitable"]):
                self.falla("habitable_sin_bano", rid, "no llega a un baño completo sin cruzar un dormitorio (baño "
                                                      "compartido entre dormitorios)")
        rects_de = {c: rects for c, (_, rects) in self.circ.items()}
        for c, (piso, rects) in sorted(self.circ.items()):
            n = recorridos.piezas(rects, self.gen["paso_min_m"])
            if n > 1:
                self.avisos.append(f"{self.id}: {c} queda en {n} partes que no se comunican (se tocan por una "
                                   f"esquina o por menos de {self.gen['paso_min_m']} m): revisar el módulo 5")
        filas = recorridos.medir(self.aberturas, tipos, piso_de, self.cfg, rects_de)
        aislados = {}
        for f in filas:
            if f["largo_m"] is None and f["hacia"] in self.recintos and not any(
                    x["recinto"] == f["hacia"] and x["regla"] == "sin_acceso" for x in self.fallas):
                aislados.setdefault(f["hacia"], []).append(f["recorrido"])
        for rid, nombres in aislados.items():
            self.falla("sin_recorrido", rid, "no se llega caminando por dentro desde la puerta de salida del "
                                             f"recorrido ({', '.join(nombres)})")
        return {"id": self.id, "aberturas": self.aberturas, "ventanas": self.ventanas,
                "cumplimiento": self.cumplimiento, "ventilacion_mecanica": self.ventilacion_mecanica(),
                "recorridos": filas, "cruces": sum(len(f["cruza"]) for f in filas),
                "fallas": self.fallas}, self.avisos

    def _avisos_garaje(self) -> None:
        """CRC R302.6: cielo de yeso de 5/8 in tipo X bajo habitables sobre el garaje, y 1/2 in del lado del garaje en
        todo muro común con la casa; aparte, R302.5.1: ninguna abertura del garaje a un dormitorio."""
        for gid, gr in ((k, r) for k, r in self.recintos.items() if r["tipo"] == "garaje"):
            x, y, w, h = gr["rect"]
            encima = [k for k, r in self.recintos.items() if r["piso"] == gr["piso"] + 1
                      and min(x + w, r["rect"][0] + r["rect"][2]) - max(x, r["rect"][0]) > g.EPS
                      and min(y + h, r["rect"][1] + r["rect"][3]) - max(y, r["rect"][1]) > g.EPS]
            if encima:
                self.avisos.append(f"{self.id}: {', '.join(sorted(encima))} sobre {gid}: cielo del garaje de yeso "
                                   "5/8 in tipo X (CRC R302.6)")
            junto = sorted(k for k, r in self.recintos.items() if r["piso"] == gr["piso"] and k != gid
                           and g.compartido(r["rect"], gr["rect"]))
            if junto:
                self.avisos.append(f"{self.id}: {', '.join(junto)} comparte muro con {gid}: yeso de 1/2 in del lado "
                                   "del garaje en el muro común (CRC R302.6)")
            dorms = [k for k in junto if self.esp(self.recintos[k]["tipo"]).get("egreso")]
            if dorms:
                self.avisos.append(f"{self.id}: {', '.join(dorms)} junto a {gid}: ninguna abertura entre el garaje y "
                                   "un dormitorio (CRC R302.5.1)")

    def ventilacion_mecanica(self) -> list:
        """Cocinas (campana) y baños (extractor): la extracción local se pide con o sin ventana."""
        con_ventana = {v["recinto"] for v in self.ventanas}
        salida = []
        for rid, r in self.recintos.items():
            uso = self.esp(r["tipo"]).get("ventilacion_mecanica")
            if uso:
                normas = self.gen.get("ventilacion_mecanica_norma_tipo") or {}
                salida.append({"recinto": rid, "equipo": "campana" if uso == "cocina" else "extractor",
                               "con_ventana": rid in con_ventana,
                               "norma": normas.get(r["tipo"], self.gen["ventilacion_mecanica_norma"])})
        return salida


# --- todo el 05 ------------------------------------------------------------------------------------------------

def _avisos_retiro(sitio: dict, envolvente: dict, cfg: dict) -> list:
    """Un lindero lateral más cerca del polígono edificable que `limitado_m`: sus muros tendrán ventanas limitadas
    o prohibidas (CRC R302.1); lo dice antes de ver las plantas."""
    pe = envolvente.get("poligono_edificable_m")
    if not pe:
        return []
    limite, pol = cfg["general"]["separacion_lindero"]["limitado_m"], Polygon(pe)
    salida = []
    for lado in sitio["lados"]:
        d = LineString([lado["de"], lado["a"]]).distance(pol)
        if lado["posicion"] == "lateral" and lado["tipo"] != "via" and d < limite - g.EPS:
            salida.append(f"lado {lado['id']}: el retiro lateral deja {r2(d)} m al lindero (< {limite} m): "
                          "ventanas limitadas o prohibidas en los muros de ese lado (R302.1)")
    return salida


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
    avisos = _avisos_retiro(sitio, envolvente, cfg)
    autos = max(1, int((envolvente.get("exigencias") or {}).get("parqueaderos_min", 1) or 1))
    filas = []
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
                    "plantas_con_cruces": sum(1 for p in filas if p["cruces"]),
                    "fallas_por_regla": dict(sorted(por_regla.items()))},
        "advertencias": avisos,
        "ventilacion_mecanica_norma": cfg["general"]["ventilacion_mecanica_norma"],
        "plantas": filas,
    }
