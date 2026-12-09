"""Generador de plantas (diseño §4): huella, pasillo y franjas, escalera fija, zonificación y subdivisión.

Trabaja en celdas de la grilla (enteros) desde la esquina mínima del polígono del piso más bajo y entrega la
planta en metros. Es determinista: el azar sale de `random.Random(semilla)` con la semilla tomada del id de la
variante (D-M5-11).
"""
from __future__ import annotations

import hashlib
import math
import random
from collections import Counter
from dataclasses import dataclass

from programa_34.m5_distribucion.geometria import empacar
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
HOLGURA_FRANJA = 6    # celdas que una franja puede ir adelante de la otra para recibir un recinto que cabe solo
SATELITE_M2 = 3.0     # recintos más chicos que esto, sin fachada, van junto a su anfitrión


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


def semilla(texto: str) -> int:
    return int(hashlib.sha256(texto.encode("utf-8")).hexdigest()[:8], 16)


def _celdas(m: float, g: float) -> int:
    return math.floor(m / g + _TOL)


def objetivo(e, ctx: Contexto, piso_bajo: bool) -> float:
    """Zonificación (PDF, paso 2): de 0 (vía) a 1 (fondo)."""
    fachada = dict(ctx.fachadas).get(e.id)
    if fachada == "via" or e.tipo in ("entrada", "garaje"):
        return 0.0
    if fachada == "fondo":
        return 1.0
    social = {"fondo": 0.85, "via": 0.15}.get(ctx.implantacion.get("social_hacia"), 0.5)
    if e.zona == "social":
        return social
    if e.zona == "servicio":
        return 0.3 if social >= 0.5 else 0.7
    if e.zona == "privado" and piso_bajo:
        return 0.6 if social >= 0.5 else 0.9
    return 0.5


def orden_inicial(items: list, ctx: Contexto, piso_bajo: bool) -> list:
    """Bloques (anfitrión y sus satélites) en orden de la vía al fondo (el grafo guía la subdivisión).

    1. Por objetivo `t`, suavizado dos veces con el baricentro de los vecinos por `directa` (lo que el 04 une a
       una fachada no se mueve).
    2. Cada satélite (recinto chico que no exige fachada: closet, despensa, cuarto de máquinas) va justo después
       de su recinto anfitrión: el vecino comunicable (vínculo) más grande, primero uno atravesable. Así comparten
       fila y el satélite se alcanza por él.
    """
    t = {e.id: objetivo(e, ctx, piso_bajo) for e in items}
    fijos = {i for i, _ in ctx.fachadas}
    pos = dict(t)
    vecinos = {e.id: [o.id for o in items if o is not e and ctx.rel(e.id, o.id) == "directa"] for e in items}
    for _ in range(2):
        pos = {i: t[i] if (i in fijos or not vecinos[i]) else 0.5 * t[i] + 0.5 * sum(pos[v] for v in vecinos[i]) / len(vecinos[i])
               for i in pos}
    indice = {e.id: k for k, e in enumerate(items)}
    orden = sorted(items, key=lambda e: (pos[e.id], indice[e.id]))
    anfitrion = {}
    satelites = {e.id for e in orden if e.area_m2 < SATELITE_M2 and not ctx.exige_fachada(e)}
    duenos = {e.id: ctx.dueno_suite(e) for e in orden if ctx.dueno_suite(e)}
    satelites |= {i for i, t in duenos.items() if any(t in o.tipos for o in orden)}
    for e in orden:
        if e.id not in satelites:
            continue
        if e.id in duenos:      # la suite va detrás de su dormitorio
            cand = [o for o in orden if duenos[e.id] in o.tipos]
        else:
            # anfitrión: atravesable (se entra al satélite pasando por él) y no el garaje (nunca es de paso)
            cand = [o for o in orden if o.id not in satelites and ctx.vinculo(e, o) is not None
                    and o.paso == ATRAVESABLE and o.tipo != "garaje"]
        if cand:
            anfitrion[e.id] = max(cand, key=lambda o: (o.paso == ATRAVESABLE, o.area_m2, -indice[o.id]))
    bloques = [[e] for e in orden if e.id not in anfitrion]
    for e in orden:
        if e.id in anfitrion:
            next(b for b in bloques if b[0] is anfitrion[e.id]).append(e)
    return bloques


def _perturbar(orden: list, rng: random.Random) -> list:
    """De 1 a 3 intercambios entre recintos a menos de 4 puestos."""
    orden = list(orden)
    for _ in range(rng.randint(1, 3)):
        if len(orden) > 1:
            k = rng.randrange(len(orden) - 1)
            j = min(len(orden) - 1, k + rng.randint(1, 3))
            orden[k], orden[j] = orden[j], orden[k]
    return orden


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
        self.verticales: dict = {}
        for e in ctx.espacios.values():
            if e.vertical:
                self.verticales.setdefault(e.vertical, []).append(e)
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
        k = max(1 - AJUSTE_MAX, k)
        if k < 1:
            for e in self.ctx.espacios.values():
                if e.zona != "circulacion":
                    self.celdas[e.id] *= k

    # --- franja social (crítica de arquitectura, cambio 1) ---
    def _sociales(self) -> list:
        """Recintos sociales del piso más bajo unidos por vínculo `abierto` (el great room), si lo social no va a la
        vía (con `lateral` también se prueba: la franja toca los dos laterales)."""
        if self.ctx.implantacion.get("social_hacia", "fondo") == "via":   # fondo o lateral: al fondo
            return []
        cand = [e for e in self.items[self.ctx.pisos[0]] if e.zona == "social" and e.tipo != "entrada"]
        abiertos = [e for e in cand if any(o is not e and self.ctx.vinculo(e, o) == "abierto" for o in cand)]
        return abiertos if len(abiertos) >= 2 else []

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
        salida = []
        for W in range(self.W, max(self.c + 2 * MIN_FRANJA, self.W - ANCHOS_MENOS) - 1, -2):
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
                            for rec in (RECORTES if self.verticales else (0,)):
                                otra = (ancho - xc) if (esc is None or esc[0] == "izq") else xc
                                if rec == 0 or otra - rec >= MIN_FRANJA:
                                    salida.append(Combo(xc, fs, esc, z, W, rec))
        return salida

    def _escaleras(self, prof) -> list:
        """Posiciones candidatas de la escalera (la del primer vertical): forma × orientación × lado × y."""
        filas = next(iter(self.verticales.values()))
        formas = self.ctx.formas(filas[0]) or [(1.2, 4.8)]
        pisos = [e.planta for e in filas]
        hmin = min(prof[p][0] for p in pisos)
        salida = []
        for a, b in formas:
            for w, h in {(round(a / self.g), round(b / self.g)), (round(b / self.g), round(a / self.g))}:
                if h > hmin:
                    continue
                for y in sorted({y for y in (0, 2, 3, 4, (hmin - h) // 2, hmin - h) if 0 <= y <= hmin - h}):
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
        for k, b in zip(libres, _perturbar([bloques[k] for k in libres], rng)):
            bloques[k] = b
        return {**ordenes, p: bloques}

    def construir(self, combo: Combo, ordenes: dict | None = None,
                  rng: random.Random | None = None) -> tuple[dict | None, bool]:
        """(planta en metros, empaque sin fallas). None si la planta ni siquiera se puede dibujar."""
        ctx, g = self.ctx, self.g
        ordenes = ordenes or self.ordenes(combo)
        pisos, previo, ok = {}, None, True
        for p in ctx.pisos:
            r = self._piso(p, combo, ordenes[p], rng)
            if r is None:
                return None, False
            rects, circ, hf, hs, ok_piso, (x0, x1) = r
            ok = ok and ok_piso
            if hf + hs > self.hpol[p] or (previo is not None and hf + hs > previo):
                return None, False
            previo = hf + hs
            recintos = [{"id": i, "tipo": ctx.espacios[i].tipo, "rect_m": self._m(rects[i]),
                         "area_m2": round(rects[i][2] * rects[i][3] * g * g, 2),
                         "area_objetivo_m2": ctx.espacios[i].area_m2}
                        for i in ctx.espacios if i in rects]
            pisos[p] = {"huella_m": self._m((x0, 0, x1 - x0, hf + hs)), "recintos": recintos,
                        "circulacion": {"id": circulacion_id(p),
                                        "area_m2": round(sum(x[2] * x[3] for x in circ) * g * g, 2),
                                        "rects_m": [self._m(x) for x in circ]}}
        return {"pisos": pisos}, ok

    def _m(self, r) -> list:
        g = self.g
        return [round(self.x0 + r[0] * g, 3), round(self.y0 + r[1] * g, 3), round(r[2] * g, 3), round(r[3] * g, 3)]

    def _piso(self, p, combo: Combo, orden: list, rng):
        ctx = self.ctx
        xc, c, W = combo.xc, self.c, combo.ancho
        bandas = {"izq": (0, xc), "der": (xc + c, W - xc - c)}     # (x, ancho) en celdas
        if combo.recorte and p != ctx.pisos[0] and combo.escalera is not None:   # planta alta más angosta
            otra = "der" if combo.escalera[0] == "izq" else "izq"
            x, w = bandas[otra]
            bandas[otra] = (x + combo.recorte, w - combo.recorte) if otra == "izq" else (x, w - combo.recorte)
        sociales = self.social if (combo.franja_social and p == ctx.pisos[0]) else []
        por_banda = (self._por_zonas(orden, bandas) if combo.por_zonas and p == ctx.pisos[0]
                     else self._repartir(orden, bandas, rng))
        if por_banda is None:
            return None
        filas_esc = [e for v in self.verticales.values() for e in v if e.planta == p]
        if filas_esc and combo.escalera is None:
            return None
        empaques = {lado: self._empacar(lado, bandas, por_banda[lado], filas_esc, combo) for lado in bandas}
        posicion = {e.id: k for k, e in enumerate(x for b in orden for x in b)}
        for _ in range(4):     # equilibrar: pasar uno de los últimos recintos de la franja larga a la corta
            largo, corto = sorted(bandas, key=lambda lado: -empaques[lado][2])
            if not por_banda[largo] or empaques[largo][2] - empaques[corto][2] <= 1:
                break
            mejor = None
            for e in por_banda[largo][-3:]:
                if bandas[corto][1] * self.g < e.lado_min_m - 1e-6:
                    continue
                queda = [x for x in por_banda[largo] if x is not e]
                pasa = sorted(por_banda[corto] + [e], key=lambda x: posicion[x.id])
                nl = self._empacar(largo, bandas, queda, filas_esc, combo)
                nc = self._empacar(corto, bandas, pasa, filas_esc, combo)
                if max(nl[2], nc[2]) < empaques[largo][2] and (mejor is None or max(nl[2], nc[2]) < mejor[0]):
                    mejor = (max(nl[2], nc[2]), queda, pasa, nl, nc)
            if mejor is None:
                break
            _, por_banda[largo], por_banda[corto], empaques[largo], empaques[corto] = mejor
        rects, circ, largos, ok = {}, [], {}, True
        for lado, (r, ci, largo, k) in empaques.items():
            rects.update(r)
            circ += ci
            largos[lado] = largo
            ok = ok and k
        hf = max(largos.values())
        for lado, (bx, bw) in bandas.items():
            if largos[lado] < hf:      # la franja corta se estira hasta hf; lo que no se cierra es circulación
                r, ci, largo, k = self._empacar(lado, bandas, por_banda[lado], filas_esc, combo, hf)
                rects.update(r)
                circ = [c for c in circ if not (bx <= c[0] < bx + bw)] + ci
                ok = ok and k
                if largo < hf:
                    circ.append((bx, largo, bw, hf - largo))
        circ.insert(0, (xc, 0, c, hf))
        hs = 0
        if sociales:
            r = self._franja_social(sociales, hf, W)
            if r is None:
                return None
            sub, circ_social, hs = r
            rects.update(sub)
            circ += circ_social
        x0 = min(x for x, _ in bandas.values())
        x1 = max(x + w for x, w in bandas.values())
        return rects, circ, hf, hs, ok, (x0, x1)

    def _franja_social(self, sociales: list, hf: int, W: int):
        """Lo social en una franja de ancho completo al fondo: el mismo empaque en filas, traspuesto (columnas a
        lo ancho, de toda la profundidad de la franja). Devuelve (rects, circulación, profundidad) o None."""
        social = [e for b in orden_inicial(sociales, self.ctx, True) for e in b]
        total = sum(self.celdas[e.id] for e in social)
        minimo = max(math.ceil(total / W - _TOL), *(math.ceil(e.lado_min_m / self.g - _TOL) for e in social))
        for hs in range(minimo, minimo + 4):
            r, ci, largo, ok = empacar(0, hs, [(e.id, self.celdas[e.id]) for e in social], True, self._necesita,
                                       self._cabe_celdas, self._afinidad, largo_objetivo=W)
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
        return empacar(bx, bw, [(e.id, self.celdas[e.id]) for e in espacios], lado == "der",
                       self._necesita, self._cabe_celdas, self._afinidad, esc, apila=self._apila,
                       largo_objetivo=largo_objetivo, memo=self._memo_filas, minimo_circulacion=self.min_circ)

    def _apila(self, anfitrion: str, i: str) -> bool:
        """`i` puede ir en la pila de satélites de `anfitrion`: chico, sin fachada y comunicable con él."""
        ctx = self.ctx
        a, e = ctx.espacios[anfitrion], ctx.espacios[i]
        return e.area_m2 < SATELITE_M2 and not ctx.exige_fachada(e) and ctx.vinculo(a, e) is not None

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

    def _por_zonas(self, bloques: list, bandas: dict):
        """Planta baja por zonas: el garaje y el servicio en la franja donde el garaje cabe mejor; la entrada y lo
        privado en la otra; lo social (si no tiene franja propia) en la que vaya menos avanzada."""
        def cabe_en(e, lado):
            w = bandas[lado][1]
            return w > 0 and w * self.g >= e.lado_min_m - 1e-6
        garaje = next((b for b in bloques if b[0].tipo == "garaje"), None)
        lados = list(bandas)
        if garaje is not None:
            servicio = max(lados, key=lambda lado: (cabe_en(garaje[0], lado), self._cabe(
                garaje[0].id, bandas[lado][1], self.celdas[garaje[0].id] / max(bandas[lado][1], 1)), -bandas[lado][1]))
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
            cerca_vecina = [lado for lado in vecina if avance[lado] - minimo <= HOLGURA_FRANJA]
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
            planta, _ = self.construir(combo, ordenes, azar)
            if planta is None:
                fallas["reparto"] += 1
                return None
            f = validar_planta(planta, ctx, self.poligonos, self.limites)
            for clave in {k for k, _ in f}:
                fallas[clave] += 1
            duras = sum(k in DURAS for k, _ in f)
            puntaje = 0.0
            if not f:
                validos += 1
                evaluacion, medido, ady = evaluar(planta, ctx, grafo_comunicacion(planta, ctx))
                planta.update({"evaluacion": evaluacion, "adyacencias": ady, "medido": medido})
                puntaje = evaluacion["puntaje"] - medido["circulacion_pct"] / 1000   # desempate: menos circulación
                if mejor is None or puntaje > mejor[0]:
                    mejor = (puntaje, planta)
            # mientras rompe reglas, una huella menor (menos desperdicio) acerca a la envolvente
            huella = sum(q["huella_m"][2] * q["huella_m"][3] for q in planta["pisos"].values()) if f else 0.0
            return (duras, len(f) - duras, round(huella, 2), -puntaje, i), combo, ordenes, planta

        # 1) cada posición de pasillo, franja social y escalera con el orden inicial
        combos = self.combos()
        if len(combos) > n // 2:      # una muestra repartida; el resto del presupuesto es búsqueda local
            combos = rng.sample(combos, n // 2)
        for i, combo in enumerate(combos):
            r = probar(i, combo, self.ordenes(combo), None)
            if r is not None:
                estados.append(r)
        # 2) búsqueda local: se perturba el orden de uno de los mejores estados y se acepta si no empeora
        i = len(estados)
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
        self.planta_cerca = estados[0][3] if estados else None   # solo para diagnóstico
        return Resultado(mejor and mejor[1], n, validos, fallas, cerca)


def distribuir(ctx: Contexto, poligonos: dict, limites: dict | None = None) -> Resultado:
    """La mejor planta válida de la variante (o None) con el conteo de fallas de los intentos."""
    return Generador(ctx, poligonos, limites).buscar()
