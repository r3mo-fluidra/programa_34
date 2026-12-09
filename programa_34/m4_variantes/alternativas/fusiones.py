"""Fusiones (D1, D2, D3, D5, D15): contraen espacios contiguos del mismo piso en uno solo."""
from __future__ import annotations

import math
from dataclasses import replace

from programa_34.comun.numeros import r1
from programa_34.m4_variantes.alternativas.estado import Aplicada, Descarte, Estado, mover_util
from programa_34.m4_variantes.modelos import Espacio, Fusion, texto_planta

# Precedencia cuando las partes de una fusión tienen relaciones distintas con un mismo vecino (D3, D15).
# negativa («no contiguo») es una restricción y gana sobre indirecta («cercano», una preferencia): un medio baño
# que no abre a la cocina tampoco abre al great room que la contiene; la afinidad mide lo que se pierde.
# directa + negativa es un conflicto (la fusión se descarta).
_GANA = ("directa", "negativa", "indirecta")
_EN_CONFLICTO = {"directa", "negativa"}


def _contiguas(partes: list, relaciones: tuple) -> bool:
    """Las partes forman un subgrafo conexo por relaciones `directa` (D3: solo se fusiona lo contiguo)."""
    ids = {p.id for p in partes}
    vecinos = {i: set() for i in ids}
    for a, b, rel in relaciones:
        if rel == "directa" and a in ids and b in ids:
            vecinos[a].add(b)
            vecinos[b].add(a)
    vistos, pila = set(), [partes[0].id]
    while pila:
        x = pila.pop()
        if x not in vistos:
            vistos.add(x)
            pila += vecinos[x] - vistos
    return vistos == ids


def aplicar_fusion(estado: Estado, fusion: Fusion, descuento_pct: float = 0.0,
                   proporcion_max: float | None = None) -> Aplicada | Descarte | None:
    """Contrae los espacios de `fusion.tipos` en uno solo (D1, D2, D3).

    Área = suma de las partes menos `descuento_pct`. Lado mínimo = el de la fusión o, si el área es grande,
    `sqrt(área / proporcion_max)`: un recinto de 60 m² no puede ser un pasillo de 3,4 m.
    """
    grupos = [estado.unidades(t) for t in fusion.tipos]
    if any(not g for g in grupos):
        return None
    varios = [(t, len(g)) for t, g in zip(fusion.tipos, grupos) if len(g) > 1]
    if varios:
        detalle = ", ".join(f"{t} tiene {n}" for t, n in varios)
        return Descarte(f"cada tipo debe tener exactamente una unidad ({detalle})")
    partes = [g[0] for g in grupos]
    if len({p.computa_util for p in partes}) > 1:
        detalle = ", ".join(f"{p.id} {'útil' if p.computa_util else 'no útil'}" for p in partes)
        return Descarte(f"mezcla espacios útiles y no útiles ({detalle})")
    if len({p.planta for p in partes}) > 1:
        detalle = ", ".join(f"{p.id} en {texto_planta(p.planta)}" for p in partes)
        return Descarte(f"espacios en pisos distintos ({detalle})")
    if not _contiguas(partes, estado.relaciones):
        return Descarte("partes no contiguas (no están unidas por relaciones directa)")
    ids_partes = {p.id for p in partes}
    nuevo_id = f"{fusion.en}_1"
    if any(e.id == nuevo_id for e in estado.espacios if e.id not in ids_partes):
        return Descarte(f"ya existe un espacio {nuevo_id}")

    relaciones = _relaciones_fusion(estado.relaciones, ids_partes, nuevo_id)
    if isinstance(relaciones, Descarte):
        return relaciones

    area = r1(sum(p.area_m2 for p in partes) * (1 - descuento_pct / 100))
    lado = fusion.lado_min_m
    if proporcion_max:
        lado = max(lado, r1(math.sqrt(area / proporcion_max)))
    cubre = tuple(dict.fromkeys(t for p in partes for t in p.tipos_cubiertos))   # unión, en el orden de las partes
    nuevo = Espacio(id=nuevo_id, tipo=fusion.en, zona=fusion.zona, area_m2=area, planta=partes[0].planta,
                    lado_min_m=lado, paso=fusion.paso, computa_util=partes[0].computa_util,
                    cubre=cubre)
    espacios = []
    for e in estado.espacios:
        if e.id == partes[0].id:
            espacios.append(nuevo)
        elif e.id not in ids_partes:
            espacios.append(e)
    por_piso, total = mover_util(estado, partes, [nuevo])
    nuevo_estado = replace(estado, espacios=tuple(espacios), relaciones=relaciones,
                           util_por_piso=por_piso, util_m2=total)
    cambio = {"alternativa": fusion.id, "fusionar": [p.id for p in partes], "en": nuevo_id, "area_m2": area,
              "planta": nuevo.planta, "cubre": list(cubre)}
    return Aplicada(nuevo_estado, cambio)


def _relaciones_fusion(relaciones: tuple, ids_partes: set, nuevo_id: str) -> tuple | Descarte:
    """Las internas desaparecen; las externas pasan al espacio fusionado (D3: una por vecino)."""
    externas: dict[str, set] = {}          # vecino -> relaciones con las partes (orden de aparición)
    quedan = []
    for a, b, rel in relaciones:
        dentro_a, dentro_b = a in ids_partes, b in ids_partes
        if dentro_a and dentro_b:
            continue
        if not (dentro_a or dentro_b):
            quedan.append((a, b, rel))
            continue
        externas.setdefault(b if dentro_a else a, set()).add(rel)
    nuevas = []
    for vecino, rels in externas.items():
        if _EN_CONFLICTO <= rels:
            return Descarte(f"relaciones en conflicto con {vecino}: directa y negativa")
        nuevas.append((nuevo_id, vecino, next(r for r in _GANA if r in rels)))
    return tuple(quedan + nuevas)
