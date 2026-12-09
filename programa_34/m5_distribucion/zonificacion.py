"""Zonificación y orden de los recintos de un piso (PDF, paso 2): el grafo guía la subdivisión."""
from __future__ import annotations

import hashlib
import random

from programa_34.m5_distribucion.modelos import ATRAVESABLE, Contexto

SATELITE_M2 = 3.0     # recintos más chicos que esto, sin fachada, van junto a su anfitrión


def semilla(texto: str) -> int:
    return int(hashlib.sha256(texto.encode("utf-8")).hexdigest()[:8], 16)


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
    orden = _detras_del_acceso(_entre_sus_vecinos(orden, ctx, fijos), ctx)
    bloques = [[e] for e in orden if e.id not in anfitrion]
    for e in orden:
        if e.id in anfitrion:
            next(b for b in bloques if b[0] is anfitrion[e.id]).append(e)
    return bloques


def perturbar(orden: list, rng: random.Random) -> list:
    """De 1 a 3 intercambios entre recintos a menos de 4 puestos."""
    orden = list(orden)
    for _ in range(rng.randint(1, 3)):
        if len(orden) > 1:
            k = rng.randrange(len(orden) - 1)
            j = min(len(orden) - 1, k + rng.randint(1, 3))
            orden[k], orden[j] = orden[j], orden[k]
    return orden


def _entre_sus_vecinos(orden: list, ctx: Contexto, fijos: set) -> list:
    """Un recinto con dos vecinos por directa que también se unen a él solo (el baño compartido de dos
    dormitorios) va entre ellos: A, baño, B. Así toca a los dos en la misma franja."""
    orden = list(orden)
    for x in [e for e in orden if e.id not in fijos and e.zona != "circulacion"]:
        vecinos = [o for o in orden if o is not x and ctx.rel(x.id, o.id) == "directa" and o.id not in fijos]
        pares = [(a, b) for a in vecinos for b in vecinos
                 if orden.index(a) < orden.index(b) and ctx.rel(a.id, b.id) is None]
        if not pares:
            continue
        a, b = pares[0]
        orden.remove(x)
        orden.remove(b)
        k = orden.index(a)
        orden[k + 1:k + 1] = [x, b]
    return orden


def _detras_del_acceso(orden: list, ctx: Contexto) -> list:
    """Lo unido por directa a un acceso que el 04 pone en la vía (garaje, entrada) va justo detrás de él:
    garaje -> mudroom, entrada -> sala."""
    orden = list(orden)
    accesos = [e for e in orden if (e.id, "via") in ctx.fachadas]
    fijos = {i for i, _ in ctx.fachadas}
    for g in accesos:
        detras = [e for e in orden if e is not g and e.id not in fijos and ctx.rel(g.id, e.id) == "directa"]
        for e in reversed(detras):
            orden.remove(e)
            orden.insert(orden.index(g) + 1, e)
    return orden
