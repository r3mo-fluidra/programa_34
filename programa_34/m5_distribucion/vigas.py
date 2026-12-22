"""Vigas declaradas del piso alto (rediseño R2, aprobado el 2026-12-22): solo medida, sin peso ni regla.

Un muro de carga alto (exterior o del pasillo, ver `metricas_estructura`) que no cae sobre un muro de abajo se agrupa en
tramos rectos: bordes seguidos sobre la misma línea. Cada tramo se clasifica:
- **dintel**: largo <= `dintel_max_m` (2,4 m). Va aparte y cuenta como apoyado: es un vano normal del muro de abajo
  (R1: un vano > 2,4 m cuenta como viga).
- **viga**: largo <= `viga_max_m` (6,6 m, la luz de un garaje), con los dos extremos sobre un muro de abajo (CRC: la
  viga apoya en muro o pilar; el m5 no dibuja pilares). Una por piso, o dos si una de ellas es del garaje (va sobre
  la luz del garaje). Se eligen las que cubren más largo.
- **sin apoyo**: el resto, con su motivo (`largo`, `extremos` o `cupo`).

`apoyo_carga_vigas_pct` es `apoyo_carga_pct` contando como apoyados los dinteles y las vigas elegidas: la medida que
R8 pide >= 90 %.
"""
from __future__ import annotations

from itertools import combinations

_EPS = 1e-9


def _tramos(bordes: list) -> list:
    """Bordes [(i, j, 'v'|'h')] agrupados en tramos rectos: [(borde, linea, desde, hasta)] en celdas."""
    por_linea: dict = {}
    for i, j, b in bordes:
        linea, pos = (i, j) if b == "v" else (j, i)
        por_linea.setdefault((b, linea), []).append(pos)
    tramos = []
    for (b, linea), posiciones in sorted(por_linea.items()):
        posiciones.sort()
        desde = previo = posiciones[0]
        for p in posiciones[1:]:
            if p != previo + 1:
                tramos.append((b, linea, desde, previo + 1))
                desde = p
            previo = p
        tramos.append((b, linea, desde, previo + 1))
    return tramos


def _nodo_apoyado(x: int, y: int, muros: set) -> bool:
    """El nodo (x, y) de la grilla toca un muro del piso de abajo."""
    return bool({(x, y - 1, "v"), (x, y, "v"), (x - 1, y, "h"), (x, y, "h")} & muros)


def _celdas_debajo(b: str, linea: int, pos: int) -> tuple:
    """Las dos celdas a los lados del borde (en el piso de abajo)."""
    return ((linea - 1, pos), (linea, pos)) if b == "v" else ((pos, linea - 1), (pos, linea))


def clasificar(bordes_sin_apoyo: list, muros_abajo: set, duenio_abajo: dict, garajes: set, piso,
               x0: float, y0: float, g: float, viga_max_m: float, dintel_max_m: float) -> dict:
    """Vigas, dinteles y tramos sin apoyo de un piso alto, con el largo (m) que cada grupo cubre."""
    def tramo_m(b, linea, desde, hasta):
        if b == "v":
            x = round(x0 + linea * g, 3)
            return [x, round(y0 + desde * g, 3), x, round(y0 + hasta * g, 3)]
        y = round(y0 + linea * g, 3)
        return [round(x0 + desde * g, 3), y, round(x0 + hasta * g, 3), y]

    dinteles, candidatas, sin_apoyo = [], [], []
    for b, linea, desde, hasta in _tramos(bordes_sin_apoyo):
        largo = (hasta - desde) * g
        fila = {"piso": piso, "largo_m": round(largo, 2), "tramo_m": tramo_m(b, linea, desde, hasta)}
        if largo <= dintel_max_m + _EPS:
            dinteles.append(fila)
            continue
        if largo > viga_max_m + _EPS:
            sin_apoyo.append({**fila, "motivo": "largo"})
            continue
        extremos = [(linea, desde), (linea, hasta)] if b == "v" else [(desde, linea), (hasta, linea)]
        if not all(_nodo_apoyado(x, y, muros_abajo) for x, y in extremos):
            sin_apoyo.append({**fila, "motivo": "extremos"})
            continue
        garaje = any(duenio_abajo.get(c) in garajes for p in range(desde, hasta) for c in _celdas_debajo(b, linea, p))
        candidatas.append({**fila, "garaje": garaje})

    # una viga por piso, o dos si una es del garaje: la elección que cubre más largo (empate: la primera)
    opciones = [()] + [(c,) for c in candidatas]
    opciones += [par for par in combinations(candidatas, 2) if any(c["garaje"] for c in par)]
    elegidas = max(opciones, key=lambda o: sum(c["largo_m"] for c in o))
    ids = {id(c) for c in elegidas}
    sin_apoyo += [{k: v for k, v in c.items() if k != "garaje"} | {"motivo": "cupo"}
                  for c in candidatas if id(c) not in ids]
    return {"vigas": list(elegidas), "dinteles": dinteles, "sin_apoyo": sin_apoyo}
