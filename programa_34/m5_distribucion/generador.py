"""Generador de plantas (diseño §4): huella, pasillo y franjas, escalera fija, zonificación y subdivisión.

Trabaja en celdas de la grilla (enteros) desde la esquina mínima del polígono del piso más bajo y entrega la
planta en metros. Es determinista: el azar sale de `random.Random(semilla)` con la semilla tomada del id de la
variante (D-M5-11).
"""
from __future__ import annotations

import math
import random
from collections import Counter
from dataclasses import dataclass

from programa_34.m5_distribucion.empaque import absorber, empacar
from programa_34.m5_distribucion.geometria import area_neta, solape
from programa_34.m5_distribucion.zonificacion import orden_inicial, perturbar, semilla
from programa_34.m5_distribucion.metricas import evaluar
from programa_34.m5_distribucion.modelos import ATRAVESABLE, Contexto
from programa_34.m5_distribucion.reglas import DURAS, circulacion_id, grafo_comunicacion, validar_planta

_TOL = 1e-9
AJUSTE_MAX = 0.07      # cuánto más chicos (fracción) se dibujan los recintos si la huella aprieta
HOLGURA_HUELLA = 1     # filas de celdas que se reservan para el redondeo al ajustar a la huella
TOP_ESTADOS = 8       # estados de los que parte la búsqueda local
MIN_FRANJA = 6        # celdas mínimas de una franja (3,6 m: un dormitorio de lado 3,4)
RECORTES = (0, 2, 4)  # celdas que puede perder arriba la franja sin escalera
ANCHOS_MENOS = 8      # la huella prueba anchos de hasta 8 celdas (4,8 m) menos que el polígono, de 2 en 2
VACIO_LADO_MIN = 3     # celdas (1,8 m): lado mínimo de un vacío de la casa en L
VACIO_AREA_MIN_M2 = 4.0
HOLGURA_FRANJA = 6    # celdas que una franja puede ir adelante de la otra para recibir un recinto que cabe solo
COMBOS_FASE1 = 150    # combinaciones de la fase 1 de la búsqueda (con 300 intentos, la mitad, como antes)


@dataclass(frozen=True)
class Combo:
    xc: int                 # columna donde empieza el pasillo
    franja_social: bool     # lo social en una franja de ancho completo al fondo del piso más bajo
    escalera: tuple | None  # (lado izq|der, ancho, largo, y) en celdas
    por_zonas: bool = False # reparto por zonas (servicio con el garaje; entrada y privado en la otra franja)
    ancho: int = 0          # ancho de la huella en celdas (desde el borde izquierdo del polígono)
    recorte: int = 0        # celdas que pierde arriba la franja sin escalera por su lado exterior (planta alta menor)


@dataclass
class Resultado:
    planta: dict | None
    intentos: int
    validos: int
    fallas: Counter
    mas_cerca: tuple = ()    # (reglas duras, reglas de forma) que rompe el mejor intento, para el diagnóstico


def _celdas(m: float, g: float) -> int:
    return math.floor(m / g + _TOL)


class Generador:
    def __init__(self, ctx: Contexto, poligonos: dict, limites: dict | None = None):
        self.ctx, self.poligonos, self.limites = ctx, poligonos, limites
        cfg = ctx.config
        self.g = cfg.grilla_m
        bajo = ctx.pisos[0]
        pol = poligonos[bajo]
        self.x0, self.y0 = pol[0], pol[1]
        self.W = _celdas(pol[2], self.g)
        self.c = round(cfg.ancho_pasillo_m / self.g)
        self.hpol = {p: _celdas(poligonos[p][1] + poligonos[p][3] - self.y0, self.g) for p in ctx.pisos}
        self.celdas = {i: ctx.area_referencia(e) / self.g ** 2 for i, e in ctx.espacios.items()}
        self.verticales = ctx.verticales()
        self.items = {p: [e for e in ctx.espacios.values() if e.planta == p and not e.vertical] for p in ctx.pisos}
        self.social = self._sociales()
        self._memo: dict = {}
        self._memo_filas: dict = {}
        self.min_circ = math.ceil(cfg.ancho_circulacion_m / self.g - 1e-9)   # celdas: la circulación más angosta no comunica
        self._ajustar_a_la_huella()

    def _ajustar_a_la_huella(self) -> None:
        """Si lo que hay que dibujar más el pasillo no cabe en `huella_max_m2` (planta baja) o en la construida del
        04 más su tolerancia (todos los pisos), apunta a recintos más chicos: hasta `AJUSTE_MAX`, dentro de la
        tolerancia de área (el 04 ya llenó la envolvente con el útil)."""
        g2 = self.g ** 2
        franjas = self.W - self.c
        bajo = self.ctx.pisos[0]

        def necesario(espacios):
            total = sum(self.celdas[e.id] for e in espacios)
            return total, total + self.c * total / franjas + HOLGURA_HUELLA * self.W

        k = 1.0
        tope = (self.limites or {}).get("huella_max_m2")
        if tope:
            total, con_pasillo = necesario([e for e in self.ctx.espacios.values() if e.planta == bajo])
            if con_pasillo > tope / g2:
                k = min(k, (tope / g2 - (con_pasillo - total)) / total)
        if self.ctx.construida_m2:
            tope = self.ctx.construida_m2 * (1 + self.ctx.config.tolerancia_construida_pct / 100) / g2
            total, con_pasillo = necesario(list(self.ctx.espacios.values()))
            extra = (con_pasillo - total) * (len(self.ctx.pisos) - 1)   # un pasillo por piso
            if con_pasillo + extra > tope:
                k = min(k, (tope - (con_pasillo - total) - extra) / total)
        k = max(1 - min(AJUSTE_MAX, self.ctx.config.tolerancia_area_pct / 100), k)   # dentro de la tolerancia
        if k < 1:
            for e in self.ctx.espacios.values():
                if not e.vertical:
                    self.celdas[e.id] *= k

    # --- franja social (crítica de arquitectura, cambio 1) ---
    def _sociales(self) -> list:
        """Recintos sociales del piso más bajo unidos por vínculo `abierto` (el great room), si lo social no va a la
        vía (con `lateral` también se prueba: la franja toca los dos laterales)."""
        if self.ctx.implantacion.get("social_hacia", "fondo") == "via":   # fondo o lateral: al fondo
            return []
        cand = [e for e in self.items[self.ctx.pisos[0]] if e.zona == "social" and e.tipo != "entrada"]
        abiertos = [e for e in cand if any(o is not e and self.ctx.vinculo(e, o) == "abierto" for o in cand)]
        if len(abiertos) < 2:
            return []
        # sus satélites (la despensa de la cocina) van con ellos
        satelites = [e for e in self.items[self.ctx.pisos[0]] if e not in abiertos and self.ctx.es_satelite(e)
                     and any(self.ctx.vinculo(e, o) is not None and o.paso == ATRAVESABLE for o in abiertos)]
        return abiertos + satelites

    def _profundidades(self, franja_social: bool, W: int):
        """(largo del frente con pasillo, largo de la franja social) por piso, en celdas."""
        ancho_franjas = W - self.c
        prof = {}
        for p in self.ctx.pisos:
            esc = sum(self.celdas[e.id] for v in self.verticales.values() for e in v if e.planta == p)
            sociales = self.social if (franja_social and p == self.ctx.pisos[0]) else []
            resto = sum(self.celdas[e.id] for e in self.items[p] if e not in sociales) + esc
            hs = math.ceil(sum(self.celdas[e.id] for e in sociales) / W - _TOL) if sociales else 0
            prof[p] = (max(1, math.ceil(resto / ancho_franjas - _TOL)), hs)
        return prof

    def combos(self) -> list:
        """Ancho de huella × posición del pasillo × franja social × escalera × reparto (crítica de arquitectura:
        la huella no tiene que ocupar todo el ancho del polígono)."""
        sociales = [False, True] if self.social else [False]
        minimo_w = max(self.c + 2 * MIN_FRANJA, self.W - ANCHOS_MENOS)
        recortes = RECORTES if self.verticales else (0,)
        salida = []
        for W in range(self.W, minimo_w - 1, -2):
            ancho = W - self.c
            minimo = max(MIN_FRANJA, ancho // 3)
            for fs in sociales:
                prof = self._profundidades(fs, W)
                escaleras = self._escaleras(prof) if self.verticales else [None]
                for xc in range(minimo, ancho - minimo + 1):
                    for esc in escaleras:
                        if esc is not None:
                            lado, w, h, _ = esc
                            if w > (xc if lado == "izq" else ancho - xc):
                                continue
                        for z in (True, False):
                            for rec in recortes:
                                otra = (ancho - xc) if (esc is None or esc[0] == "izq") else xc
                                if rec == 0 or otra - rec >= MIN_FRANJA:
                                    salida.append(Combo(xc, fs, esc, z, W, rec))
        return salida

    def _escaleras(self, prof) -> list:
        """Posiciones candidatas de la escalera (la del primer vertical): forma × orientación × lado × y."""
        filas = next(iter(self.verticales.values()))
        formas = self.ctx.formas(filas[0]) or list(self.ctx.config.formas_escalera.values())
        pisos = [e.planta for e in filas]
        hmin = min(prof[p][0] for p in pisos)
        salida = []
        for a, b in formas:
            for w, h in {(round(a / self.g), round(b / self.g)), (round(b / self.g), round(a / self.g))}:
                if h > hmin:
                    continue
                # nunca en y = 0: la fila de la vía es para la entrada y el garaje (fachada_04)
                for y in sorted({y for y in (2, 3, 4, (hmin - h) // 2, hmin - h) if 2 <= y <= hmin - h}):
                    for lado in ("izq", "der"):
                        salida.append((lado, w, h, y))
        return sorted(salida)

    # --- un intento ---
    def ordenes(self, combo: Combo) -> dict:
        """{piso: bloques} en el orden inicial (sin los recintos de la franja social)."""
        salida = {}
        for p in self.ctx.pisos:
            sociales = self.social if (combo.franja_social and p == self.ctx.pisos[0]) else []
            salida[p] = orden_inicial([e for e in self.items[p] if e not in sociales], self.ctx, p == self.ctx.pisos[0])
        return salida

    def perturbar(self, ordenes: dict, rng: random.Random) -> dict:
        """Mueve bloques de un piso (los que dan a una fachada no se mueven)."""
        p = rng.choice(self.ctx.pisos)
        fijos = {i for i, _ in self.ctx.fachadas}
        bloques = list(ordenes[p])
        libres = [k for k, b in enumerate(bloques) if b[0].id not in fijos]
        for k, b in zip(libres, perturbar([bloques[k] for k in libres], rng)):
            bloques[k] = b
        return {**ordenes, p: bloques}

    def construir(self, combo: Combo, ordenes: dict | None = None,
                  rng: random.Random | None = None) -> dict | None:
        """La planta en metros, o None si ni siquiera se puede dibujar."""
        ctx, g = self.ctx, self.g
        ordenes = ordenes or self.ordenes(combo)
        pisos, previo, celdas = {}, None, {}
        for p in ctx.pisos:
            r = self._piso(p, combo, ordenes[p], rng)
            if r is None:
                return None
            rects, circ, sobrante, hf, hs, (x0, x1) = r
            if hf + hs > self.hpol[p] or (previo is not None and hf + hs > previo):
                return None
            previo = hf + hs
            vacios = self._vacios(circ, rects, (x0, x1), hf + hs, combo.xc)
            recintos = [{"id": i, "tipo": ctx.espacios[i].tipo, "rect_m": self._m(rects[i]),
                         "area_m2": round(rects[i][2] * rects[i][3] * g * g, 2),
                         "area_objetivo_m2": ctx.espacios[i].area_m2}
                        for i in ctx.espacios if i in rects]
            pisos[p] = {"huella_m": self._m((x0, 0, x1 - x0, hf + hs)), "recintos": recintos,
                        "circulacion": {"id": circulacion_id(p),
                                        "area_m2": round(sum(x[2] * x[3] for x in circ) * g * g, 2),
                                        "rects_m": [self._m(x) for x in circ]},
                        "sobrante": {"area_m2": round(sum(x[2] * x[3] for x in sobrante) * g * g, 2),
                                     "rects_m": [self._m(x) for x in sobrante]}}
            if vacios:
                pisos[p]["vacios_m"] = [self._m(v) for v in vacios]
                pisos[p]["circulacion"]["rects_m"] = [self._m(x) for x in circ]
                pisos[p]["circulacion"]["area_m2"] = round(sum(x[2] * x[3] for x in circ) * g * g, 2)
            celdas[p] = [rects[i] for i in rects] + circ + sobrante
        # casa en L: un vacío de abajo no puede quedar bajo el piso de arriba (sin voladizos); si queda, vuelve a ser
        # circulación, como antes
        for k, p in enumerate(ctx.pisos[:-1]):
            arriba = ctx.pisos[k + 1]
            q = pisos[p]
            vacios = q.get("vacios_m", [])
            if any(solape(self._m(c), v) for v in vacios for c in celdas[arriba]):
                q["circulacion"]["rects_m"] += vacios       # todos: el vacío y el tramo de pasillo recortado
                q["circulacion"]["area_m2"] = round(q["circulacion"]["area_m2"] + sum(v[2] * v[3] for v in vacios), 2)
                del q["vacios_m"]
        return {"pisos": pisos}

    def _vacios(self, circ: list, rects: dict, xs: tuple, fondo: int, xc: int) -> list:
        """Casa en L (etapa 3, aprobada por el usuario): el final de franja vacío que llega a una esquina del fondo
        de la huella (toca el borde lateral y el del fondo) deja de ser huella. Lado >= 1,8 m y área >= 4 m²; a lo
        más uno por piso. Si el vacío da al pasillo, el pasillo se recorta (etapa 3.2, B1): su tramo final junto al
        vacío también es vacío, desde donde ya no le sirve a nadie de la otra franja. Saca los rectángulos de `circ`
        y los devuelve."""
        g = self.g
        for c in sorted(circ, key=lambda c: -c[2] * c[3]):
            x, y, w, h = c
            esquina = (x == xs[0] or x + w == xs[1]) and y + h == fondo and y > 0
            if esquina and min(w, h) >= VACIO_LADO_MIN and w * h * g * g >= VACIO_AREA_MIN_M2 - _TOL:
                circ.remove(c)
                return [c] + self._recorte_pasillo(c, circ, rects, fondo, xc)
        return []

    def _recorte_pasillo(self, vacio, circ: list, rects: dict, fondo: int, xc: int) -> list:
        """El tramo del pasillo junto al vacío, desde la altura `yt` hasta el fondo, si nadie de la otra franja lo
        necesita: todo lo que toca el pasillo conserva al menos `puerta` celdas de contacto debajo de `yt` (la
        escalera, todo su lado). Modifica `circ`; devuelve [tramo] o []."""
        x, y, w, _ = vacio
        c = self.c
        if x + w != xc and x != xc + c:
            return []
        pasillo = next((r for r in circ if r[0] == xc and r[1] == 0 and r[2] == c and r[3] == fondo), None)
        if pasillo is None:
            return []
        puerta = math.ceil(self.ctx.config.puerta_min_m / self.g - _TOL)
        a_la_derecha = x + w == xc                          # el vacío a la izquierda: la otra franja, a la derecha
        verticales = {e.id for e in self.ctx.espacios.values() if e.vertical}
        yt = y
        piezas = [(i, r) for i, r in rects.items()] + [(None, r) for r in circ if r is not pasillo]
        for i, (rx, ry, rw, rh) in piezas:
            if not (rx == xc + c if a_la_derecha else rx + rw == xc):
                continue
            if ry + rh <= y:
                continue                                    # toca el pasillo solo debajo del vacío
            yt = max(yt, ry + rh if i in verticales else min(ry + rh, ry + puerta))
        if yt >= fondo or fondo - yt < VACIO_LADO_MIN:
            return []
        circ.remove(pasillo)
        circ.insert(0, (xc, 0, c, yt))
        return [(xc, yt, c, fondo - yt)]

    def _m(self, r) -> list:
        g = self.g
        return [round(self.x0 + r[0] * g, 3), round(self.y0 + r[1] * g, 3), round(r[2] * g, 3), round(r[3] * g, 3)]

    def _piso(self, p, combo: Combo, orden: list, rng):
        """Un piso: franjas, reparto, empaque, equilibrio, franjas estiradas, pasillo y franja social."""
        ctx = self.ctx
        bandas = self._bandas(p, combo)
        por_banda = (self._por_zonas(orden, bandas, combo.escalera and combo.escalera[0])
                     if combo.por_zonas and p == ctx.pisos[0]
                     else self._repartir(orden, bandas, rng))
        if por_banda is None:
            return None
        filas_esc = [e for v in self.verticales.values() for e in v if e.planta == p]
        if filas_esc and combo.escalera is None:
            return None
        empaques = {lado: self._empacar(lado, bandas, por_banda[lado], filas_esc, combo) for lado in bandas}
        self._equilibrar(orden, bandas, por_banda, empaques, filas_esc, combo)
        rects, circ, hf = self._estirar_franjas(bandas, por_banda, empaques, filas_esc, combo)
        circ.insert(0, self._pasillo(combo, hf))
        hs = 0
        if combo.franja_social and p == ctx.pisos[0] and self.social:
            r = self._franja_social(self.social, hf, combo.ancho)
            if r is None:
                return None
            sub, circ_social, hs = r
            rects.update(sub)
            circ += circ_social
        x0 = min(x for x, _ in bandas.values())
        x1 = max(x + w for x, w in bandas.values())
        circ, sobrante = self._absorber(rects, circ)
        return rects, circ, sobrante, hf, hs, (x0, x1)

    def _bandas(self, p, combo: Combo) -> dict:
        """{lado: (x, ancho)} en celdas de las dos franjas a los lados del pasillo; en planta alta, la franja sin
        escalera puede perder `combo.recorte` celdas por su lado exterior."""
        xc, c, W = combo.xc, self.c, combo.ancho
        bandas = {"izq": (0, xc), "der": (xc + c, W - xc - c)}
        if combo.recorte and p != self.ctx.pisos[0] and combo.escalera is not None:
            otra = "der" if combo.escalera[0] == "izq" else "izq"
            x, w = bandas[otra]
            bandas[otra] = (x + combo.recorte, w - combo.recorte) if otra == "izq" else (x, w - combo.recorte)
        return bandas

    def _equilibrar(self, orden: list, bandas: dict, por_banda: dict, empaques: dict, filas_esc: list,
                    combo: Combo) -> None:
        """Pasa uno de los últimos bloques de la franja larga a la corta (hasta 4 veces) si acorta el piso.
        Modifica `por_banda` y `empaques`. Cada relación directa que el movimiento corta cuesta 2 celdas."""
        ctx = self.ctx
        posicion = {e.id: k for k, e in enumerate(x for b in orden for x in b)}
        bloque = {b[0].id: b for b in orden}     # el anfitrión se mueve con sus satélites (y la suite)
        for _ in range(4):
            largo, corto = sorted(bandas, key=lambda lado: -empaques[lado][2])
            if not por_banda[largo] or empaques[largo][2] - empaques[corto][2] <= 1:
                break
            mejor = None
            for b in [bloque[e.id] for e in por_banda[largo] if e.id in bloque][-3:]:
                if any(bandas[corto][1] * self.g < x.lado_min_m - 1e-6 for x in b):
                    continue
                queda = [x for x in por_banda[largo] if x not in b]
                pasa = sorted(por_banda[corto] + b, key=lambda x: posicion[x.id])
                nl = self._empacar(largo, bandas, queda, filas_esc, combo)
                nc = self._empacar(corto, bandas, pasa, filas_esc, combo)
                # cada relación directa que el movimiento corta (mudroom lejos del garaje) cuesta 2 celdas de largo
                cortes = sum(ctx.rel(x.id, y.id) == "directa" for x in b for y in queda)
                costo = max(nl[2], nc[2]) + 2 * cortes
                if max(nl[2], nc[2]) < empaques[largo][2] and costo < empaques[largo][2] and (
                        mejor is None or costo < mejor[0]):
                    mejor = (costo, queda, pasa, nl, nc)
            if mejor is None:
                break
            _, por_banda[largo], por_banda[corto], empaques[largo], empaques[corto] = mejor

    def _estirar_franjas(self, bandas: dict, por_banda: dict, empaques: dict, filas_esc: list,
                         combo: Combo) -> tuple[dict, list, int]:
        """(rects, circulación, hf): la franja corta se vuelve a empacar estirada hasta el largo `hf` de la larga;
        lo que no se cierra al fondo queda como circulación."""
        rects, circ, largos = {}, [], {}
        for lado, (r, ci, largo, _) in empaques.items():
            rects.update(r)
            circ += ci
            largos[lado] = largo
        hf = max(largos.values())
        for lado, (bx, bw) in bandas.items():
            if largos[lado] < hf:
                r, ci, largo, _ = self._empacar(lado, bandas, por_banda[lado], filas_esc, combo, hf)
                rects.update(r)
                circ = [c for c in circ if not (bx <= c[0] < bx + bw)] + ci
                if largo < hf:
                    circ.append((bx, largo, bw, hf - largo))
        return rects, circ, hf

    def _pasillo(self, combo: Combo, hf: int) -> tuple:
        """El pasillo longitudinal: de la vía al fondo de las franjas (D-M5-14: recortarlo es la etapa 3.2)."""
        return (combo.xc, 0, self.c, hf)

    def _absorber(self, rects: dict, circ: list):
        """Lo más angosto que `ancho_circulacion_m` no es circulación: ver `empaque.absorber`. La escalera y los
        húmedos de `apilar` no crecen (no se desalinean entre pisos)."""
        fijos = {e.id for e in self.ctx.espacios.values() if e.vertical}
        fijos |= {i for a, ab in self.ctx.apilar for i in [a, *ab]}
        return absorber(rects, circ, self.min_circ, self._cabe_celdas, fijos)

    def _franja_social(self, sociales: list, hf: int, W: int):
        """Lo social en una franja de ancho completo al fondo: el mismo empaque en filas, traspuesto (columnas a
        lo ancho, de toda la profundidad de la franja). Devuelve (rects, circulación, profundidad) o None."""
        social = [e for b in orden_inicial(sociales, self.ctx, True) for e in b]
        total = sum(self.celdas[e.id] for e in social)
        minimo = max(math.ceil(total / W - _TOL), *(math.ceil(e.lado_min_m / self.g - _TOL) for e in social))
        for hs in range(minimo, minimo + 4):
            r, ci, largo, ok = empacar(0, hs, [(e.id, self.celdas[e.id]) for e in social], True, self._necesita,
                                       self._cabe_celdas, self._afinidad, largo_objetivo=W, apila=self._apila,
                                       minimo_circulacion=self.min_circ)
            if ok and largo <= W:
                rects = {i: (ty, hf + tx, th, tw) for i, (tx, ty, tw, th) in r.items()}
                circ = [(ty, hf + tx, th, tw) for tx, ty, tw, th in ci]
                if largo < W:
                    circ.append((largo, hf, W - largo, hs))
                return rects, circ, hs
        return None

    def _empacar(self, lado, bandas, espacios, filas_esc, combo, largo_objetivo=None):
        bx, bw = bandas[lado]
        esc = None
        if filas_esc and combo.escalera[0] == lado:
            _, we, he, ye = combo.escalera
            esc = (filas_esc[0].id, ye, we, he)
        clave = ("franja", bx, bw, tuple(e.id for e in espacios), lado, esc, largo_objetivo)
        if clave not in self._memo_filas:      # la búsqueda vuelve a empacar las mismas franjas muchas veces
            self._memo_filas[clave] = self._empacar_sin_memo(bx, bw, espacios, lado, esc, largo_objetivo)
        return self._memo_filas[clave]

    def _empacar_sin_memo(self, bx, bw, espacios, lado, esc, largo_objetivo):
        return empacar(bx, bw, [(e.id, self.celdas[e.id]) for e in espacios], lado == "der",
                       self._necesita, self._cabe_celdas, self._afinidad, esc, apila=self._apila,
                       largo_objetivo=largo_objetivo, memo=self._memo_filas, minimo_circulacion=self.min_circ)

    def _apila(self, anfitrion: str, i: str) -> bool:
        """`i` puede ir en la pila de satélites de `anfitrion`: chico, sin fachada y comunicable con él."""
        ctx = self.ctx
        a, e = ctx.espacios[anfitrion], ctx.espacios[i]
        return ctx.es_satelite(e) and ctx.vinculo(a, e) is not None

    def _necesita(self, i: str) -> int:
        """Prioridad por el borde del pasillo dentro de una fila: la entrada; luego lo que no exige fachada y se
        puede atravesar (da paso al recinto de afuera); lo que exige fachada va hacia el muro exterior."""
        e = self.ctx.espacios[i]
        if e.tipo == "entrada":
            return 3
        if self.ctx.exige_fachada(e):
            return 0
        return 2 if e.paso == ATRAVESABLE else 1

    def _afinidad(self, fila: list, i: str) -> int:
        clave = (tuple(j for j, _ in fila), i)
        if clave not in self._memo:
            self._memo[clave] = self._afinidad_sin_memo(fila, i)
        return self._memo[clave]

    def _afinidad_sin_memo(self, fila: list, i: str) -> int:
        """Qué tan buen compañero de fila es `i`: comunicable con alguno (vínculo) y no dos que exigen fachada."""
        ctx = self.ctx
        e = ctx.espacios[i]
        vinculo = any(ctx.vinculo(ctx.espacios[j], e) is not None for j, _ in fila)
        fachadas = ctx.exige_fachada(e) and any(ctx.exige_fachada(ctx.espacios[j]) for j, _ in fila)
        # dos propios sin vínculo en una fila: el de afuera queda sin paso
        encerrado = not vinculo and e.paso != ATRAVESABLE and any(ctx.espacios[j].paso != ATRAVESABLE for j, _ in fila)
        # sin vínculo con nadie de la fila, el de afuera queda sin paso: no es compañero (va mejor una fila parcial)
        return (4 if vinculo else -10) - 3 * fachadas - 5 * encerrado

    def _cabe(self, i: str, ancho: float, largo: float) -> bool:
        """Lado mínimo y proporción del recinto `i` con medidas en celdas (sin redondear)."""
        e = self.ctx.espacios[i]
        corto, lar = min(ancho, largo) * self.g, max(ancho, largo) * self.g
        return corto >= e.lado_min_m - 1e-6 and lar <= corto * self.ctx.proporcion_max(e) + 1e-6

    def _cabe_celdas(self, i: str, ancho: int, largo: int) -> bool:
        """Las reglas `area`, `lado_min` y `proporcion` con medidas enteras en celdas (con memoria)."""
        clave = (i, ancho, largo)
        if clave not in self._memo:
            self._memo[clave] = self._cabe_celdas_sin_memo(i, ancho, largo)
        return self._memo[clave]

    def _cabe_celdas_sin_memo(self, i: str, ancho: int, largo: int) -> bool:
        e = self.ctx.espacios[i]
        ref = self.ctx.area_referencia(e)
        return (abs(ancho * largo * self.g ** 2 - ref) <= self.ctx.tolerancia(ref) + 1e-6
                and self._cabe(i, ancho, largo))

    def _por_zonas(self, bloques: list, bandas: dict, lado_escalera=None):
        """Planta baja por zonas: el garaje y el servicio en la franja donde el garaje cabe mejor (y, si se puede,
        sin la escalera: que no corte garaje -> mudroom); la entrada y lo privado en la otra; lo social (si no tiene
        franja propia) en la que vaya menos avanzada."""
        def cabe_en(e, lado):
            w = bandas[lado][1]
            return w > 0 and w * self.g >= e.lado_min_m - 1e-6
        garaje = next((b for b in bloques if b[0].tipo == "garaje"), None)
        lados = list(bandas)
        if garaje is not None:
            servicio = max(lados, key=lambda lado: (cabe_en(garaje[0], lado), self._cabe(
                garaje[0].id, bandas[lado][1], self.celdas[garaje[0].id] / max(bandas[lado][1], 1)),
                lado != lado_escalera, -bandas[lado][1]))
        else:
            servicio = max(lados, key=lambda lado: bandas[lado][1])
        otra = next(lado for lado in lados if lado != servicio)
        salida = {lado: [] for lado in bandas}
        avance = {lado: 0.0 for lado in bandas}
        lado_social = None
        for b in bloques:
            zona = b[0].zona
            if zona == "servicio":
                lado = servicio
            elif zona in ("privado", "circulacion") or b[0].tipo == "entrada":
                lado = otra
            else:              # lo social junto, en la franja que iba menos avanzada al llegar el primero
                lado_social = lado_social or min(lados, key=lambda x: avance[x])
                lado = lado_social
            if not all(cabe_en(e, lado) for e in b):
                lado = servicio if lado == otra else otra
                if not all(cabe_en(e, lado) for e in b):
                    return None
            salida[lado] += b
            avance[lado] += sum(self.celdas[e.id] for e in b) / bandas[lado][1]
        return salida

    def _repartir(self, bloques: list, bandas: dict, rng):
        """Cada bloque (anfitrión y satélites) a la franja menos avanzada (área / ancho), prefiriendo una donde el
        anfitrión quepa solo a lo ancho."""
        avance = {lado: 0.0 for lado in bandas}
        salida = {lado: [] for lado in bandas}
        garaje_en = None
        lateral = self.ctx.implantacion.get("social_hacia") == "lateral"
        for bloque in bloques:
            e = bloque[0]
            area = sum(self.celdas[x.id] for x in bloque)
            posibles = [lado for lado, (_, w) in bandas.items()
                        if w > 0 and all(w * self.g >= x.lado_min_m - 1e-6 for x in bloque)]
            if not posibles:
                return None
            if lateral and e.zona == "social" and garaje_en in posibles and len(posibles) > 1:
                posibles.remove(garaje_en)
            # la franja de un vecino por directa ya ubicado (suite, baño compartido), si no va muy adelante
            vecina = [lado for lado in posibles if any(self.ctx.rel(e.id, x.id) == "directa" for x in salida[lado])]
            minimo = min(avance[lado] for lado in posibles)
            # el servicio sigue siempre a su vecino directo (mudroom detrás del garaje, aunque el garaje sea largo)
            acceso = [lado for lado in posibles if any(self.ctx.rel(e.id, x.id) == "directa"
                                                       and (x.id, "via") in self.ctx.fachadas for x in salida[lado])]
            cerca_vecina = acceso or [lado for lado in vecina
                                      if avance[lado] - minimo <= HOLGURA_FRANJA or e.zona == "servicio"]
            if len(cerca_vecina) == 1:
                posibles = cerca_vecina
            solos = [lado for lado in posibles
                     if self._cabe(e.id, bandas[lado][1], self.celdas[e.id] / bandas[lado][1])]
            minimo = min(avance[lado] for lado in posibles)
            # la que cabe solo, salvo que vaya demasiado adelante de la menos avanzada
            cerca = [lado for lado in solos if avance[lado] - minimo <= HOLGURA_FRANJA]
            candidatos = cerca or [lado for lado in posibles if avance[lado] - minimo < 1e-9]
            lado = rng.choice(candidatos) if (rng is not None and len(candidatos) > 1) else candidatos[0]
            if e.tipo == "garaje":
                garaje_en = lado
            avance[lado] += area / bandas[lado][1]
            salida[lado] += bloque
        return salida

    # --- búsqueda ---
    def buscar(self) -> Resultado:
        ctx = self.ctx
        fallas: Counter = Counter()
        if len(self.verticales) > 1:
            fallas["escalera"] += 1      # v1: un solo vertical
            return Resultado(None, 0, 0, fallas)
        combos = self.combos()
        if not combos:
            fallas["dentro"] += 1
            return Resultado(None, 0, 0, fallas)
        rng = random.Random(semilla(ctx.id))
        mejor, validos, n = None, 0, ctx.config.intentos
        estados = []          # (clave, combo, ordenes, planta): clave = (duras, forma, huella, -puntaje, i), menor es mejor

        def probar(i, combo, ordenes, azar):
            nonlocal mejor, validos
            planta = self.construir(combo, ordenes, azar)
            if planta is None:
                fallas["reparto"] += 1
                return None
            g = grafo_comunicacion(planta, ctx)
            f = validar_planta(planta, ctx, self.poligonos, self.limites, g)
            for clave in {k for k, _ in f}:
                fallas[clave] += 1
            duras = sum(k in DURAS for k, _ in f)
            puntaje, servicio = 0.0, 0
            if not f:
                validos += 1
                evaluacion, medido, ady = evaluar(planta, ctx, g)
                planta.update({"evaluacion": evaluacion, "adyacencias": ady, "medido": medido})
                puntaje = evaluacion["puntaje"] - medido["circulacion_pct"] / 1000   # desempate: menos circulación
                # servicio como regla (etapa 3): garaje -> cocina sin cruzar gana siempre; si ninguna planta lo
                # logra, se entrega la mejor con aviso (motor)
                servicio = int(any(d.startswith("servicio") for d in medido["cruces_detalle"]))
                if mejor is None or (-servicio, puntaje) > mejor[0]:
                    mejor = ((-servicio, puntaje), planta)
            # mientras rompe reglas, una huella menor (menos desperdicio) acerca a la envolvente
            huella = sum(area_neta(q) for q in planta["pisos"].values()) if f else 0.0
            return (duras, len(f) - duras + servicio, round(huella, 2), -puntaje, i), combo, ordenes, planta

        # Búsqueda monótona (etapa 3.7). 1) Combinaciones con el orden inicial: las primeras `COMBOS_FASE1` de las
        # barajadas una vez (un número fijo, no una fracción de `intentos`). 2) El resto es búsqueda local. Cada
        # intento depende solo de los anteriores, así que la secuencia con `n` intentos es el comienzo de la de
        # `n + k`: más intentos nunca dan una planta peor (prueba en test_m5_aplicacion).
        rng.shuffle(combos)
        combos = combos[:min(n, COMBOS_FASE1)]
        for i, combo in enumerate(combos):
            r = probar(i, combo, self.ordenes(combo), None)
            if r is not None:
                estados.append(r)
        # 2) búsqueda local: se perturba el orden de uno de los mejores estados y se acepta si no empeora
        i = len(combos)
        estados.sort(key=lambda e: e[0])
        estados = estados[:TOP_ESTADOS]
        while i < n and estados:
            k = rng.randrange(len(estados))
            clave, combo, ordenes, _ = estados[k]
            r = probar(i, combo, self.perturbar(ordenes, rng), rng)
            i += 1
            if r is not None and r[0][:4] <= clave[:4]:
                estados[k] = r
        estados.sort(key=lambda e: e[0])
        cerca = estados[0][0][:2] if estados else ()
        return Resultado(mejor and mejor[1], i, validos, fallas, cerca)


def distribuir(ctx: Contexto, poligonos: dict, limites: dict | None = None) -> Resultado:
    """La mejor planta válida de la variante (o None) con el conteo de fallas de los intentos."""
    return Generador(ctx, poligonos, limites).buscar()
