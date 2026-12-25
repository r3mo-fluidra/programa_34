"""Bloque de cada espacio y área objetivo de cada bloque (regla 1 de Z1, circulación por partes D1).

Área del bloque = programa de esa zona y ese piso × (1 + holgura) + pasillo estimado. El pasillo solo existe en el
bloque privado (largo estimado = lado largo del bloque − `pasillo_descuento_m`, por `pasillo_ancho_m`); la escalera y
sus descansos van en su bloque (la forma de `formas_escalera`), el vestíbulo en el bloque entrada (su programa) y lo
social y el servicio se recorren por dentro (great room, mudroom).
"""
from __future__ import annotations

from dataclasses import dataclass

from programa_34.m5_distribucion.modelos import Contexto
from programa_34.m5_distribucion.esquema.modelos import ConfigEsquema


@dataclass
class Demanda:
    nombre: str
    piso: int
    espacios: list
    programa_m2: float
    lado_min_m: float                # el mayor lado_min del 04 entre sus espacios (S3)

    def objetivo(self, ce: ConfigEsquema, pasillo_m2: float = 0.0) -> float:
        if self.nombre in ("garaje", "escalera"):
            return self.programa_m2
        h = ce.holgura_privado_pct if self.nombre == "privado" else ce.holgura_pct   # Z3: holgura de acomodo
        return self.programa_m2 * (1 + h / 100) + pasillo_m2


def bloque_de(ctx: Contexto, ce: ConfigEsquema, e) -> str:
    """S2: el mapa `bloque_de` manda sobre la zona; `flex_piso_1` en el piso 1; arriba, `zona_a_bloque_piso_alto`."""
    for t in (e.tipo,) + tuple(e.tipos):
        if t in ce.bloque_de:
            return ce.bloque_de[t]
    if e.planta == 1 and any(t in ce.flex_piso_1 for t in (e.tipo,) + tuple(e.tipos)):
        return "flex"
    if e.planta > 1 and e.zona in ce.zona_a_bloque_piso_alto:
        return ce.zona_a_bloque_piso_alto[e.zona]
    return ce.zona_a_bloque[e.zona]


def demandas(ctx: Contexto, ce: ConfigEsquema) -> dict:
    """{(piso, bloque): Demanda} en el orden del 04. La escalera pide el área de su forma (la U de 2,4 × 3,6)."""
    salida: dict = {}
    for e in ctx.espacios.values():
        nombre = bloque_de(ctx, ce, e)
        d = salida.setdefault((e.planta, nombre), Demanda(nombre, e.planta, [], 0.0, 0.0))
        d.espacios.append(e.id)
        area = e.area_m2
        if nombre == "privado" and e.tipo in ce.recinto_min:   # opción (a): el privado con los mínimos de sus recintos
            c, l_ = ce.recinto_min[e.tipo]
            area = max(area, c * l_)
        if nombre == "escalera" and e.tipo in (ce.bajo_escalera.get("tipos") or ()):
            area = 0.0   # etapa 1 (usuario, 2026-12-23, noche): el medio baño va bajo la U, no suma área
        elif ce.sin_mudroom and e.tipo == "mudroom":
            area = 0.0   # M6 (usuario, 2026-12-24): sin mudroom, sus lockers van en el vestíbulo
        elif nombre == "garaje" and e.tipo in (ce.en_garaje.get("tipos") or ()):
            area = 0.0   # M5 (usuario, 2026-12-24): el cuarto de máquinas va en un rincón del garaje
        elif nombre == "escalera":
            formas = ctx.formas(e)
            area = max(area, formas[0][0] * formas[0][1]) if formas else area
        d.programa_m2 += area
        d.lado_min_m = max(d.lado_min_m, e.lado_min_m)
    return salida


def forma_escalera(ctx: Contexto) -> tuple | None:
    """(lado corto, lado largo) en metros de la escalera, o None si la casa es de un piso."""
    for e in ctx.espacios.values():
        if e.vertical and ctx.formas(e):
            return ctx.formas(e)[0]
    return None


def pasillo_m2(ce: ConfigEsquema, nombre: str, ancho: float, fondo: float) -> float:
    """Pasillo estimado de un bloque ya dimensionado (solo el privado)."""
    if nombre != "privado":
        return 0.0
    return max(0.0, max(ancho, fondo) - ce.pasillo_descuento_m) * ce.pasillo_ancho_m
