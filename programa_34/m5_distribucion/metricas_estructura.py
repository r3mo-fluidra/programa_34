"""Medidas estructurales de una planta (crítica estructural de la etapa 3.1), sin peso en el puntaje.

Sobre la grilla: un muro es el borde entre dos celdas de dueños distintos (recinto, circulación, sobrante o afuera),
salvo entre dos recintos unidos sin muro (`abierto`) y entre tramos de circulación.
- `apoyo_muros_altos_pct`: de los muros de los pisos de arriba, cuánto cae sobre un muro del piso de abajo
  (platform framing: un muro de carga o de corte sin muro debajo pide viga de transferencia). Meta >= 90 %.
- `apoyo_carga_pct` (decisión (e) del usuario): de los muros exteriores y de los dos muros del pasillo de cada piso
  alto (los muros de carga del platform framing), cuánto largo cae sobre un muro del piso de abajo. Meta 100.
- `arriostramiento_max_m`: la mayor separación, en x o en y y en cualquier piso, entre líneas de muro (CRC R602.10:
  en SDC D, <= 7,6 m). Una línea es una coordenada con >= 1,2 m de muro lleno; las que distan <= 1,2 m se unen
  (desfase de 4 ft admitido).
- `vigas`, `dinteles`, `carga_sin_apoyo` y `apoyo_carga_vigas_pct` (rediseño R2): los muros de carga altos sin muro
  debajo, por tramos (ver `vigas.py`).
"""
from __future__ import annotations

from programa_34.m5_distribucion.modelos import Contexto
from programa_34.m5_distribucion.vigas import clasificar

LINEA_MIN_M = 1.2
DESFASE_M = 1.2
AFUERA = "_afuera"


def _duenios(q: dict, x0: float, y0: float, g: float) -> dict:
    duenio = {}
    piezas = [(r["id"], r["rect_m"]) for r in q["recintos"]]
    piezas += [(r["id"], a["rect_m"]) for r in q["recintos"] for a in r.get("anexos", [])]
    piezas += [("_circulacion", r) for r in q["circulacion"]["rects_m"]]
    piezas += [("_sobrante", r) for r in q["sobrante"]["rects_m"]]
    for i, r in piezas:
        i0, j0 = round((r[0] - x0) / g), round((r[1] - y0) / g)
        for a in range(i0, i0 + round(r[2] / g)):
            for b in range(j0, j0 + round(r[3] / g)):
                duenio[(a, b)] = i
    return duenio


def _muros(duenio: dict, abiertos: set) -> set:
    """{(i, j, 'v'|'h')}: borde izquierdo (v) o inferior (h) de la celda (i, j) que es muro."""
    muros = set()
    celdas = set(duenio) | {(i + 1, j) for i, j in duenio} | {(i, j + 1) for i, j in duenio}
    for i, j in celdas:
        for vecino, borde in (((i - 1, j), "v"), ((i, j - 1), "h")):
            a, b = duenio.get((i, j), AFUERA), duenio.get(vecino, AFUERA)
            if a == b or (a == b == "_circulacion") or frozenset((a, b)) in abiertos:
                continue
            muros.add((i, j, borde))
    return muros


def _de_carga(q: dict, duenio: dict, muros: set, x0: float, y0: float, g: float, ancho_pasillo_m: float) -> list:
    """Muros de carga de un piso: los exteriores (contra afuera o un vacío) y los dos largos del pasillo (el
    rectángulo de circulación de `ancho_pasillo_m` de ancho, más largo que ancho)."""
    lados = set()
    for r in q["circulacion"]["rects_m"]:
        if abs(r[2] - ancho_pasillo_m) < 1e-6 and r[3] > r[2]:
            i0, j0, n = round((r[0] - x0) / g), round((r[1] - y0) / g), round(r[3] / g)
            lados |= {(i, j, "v") for i in (i0, i0 + round(r[2] / g)) for j in range(j0, j0 + n)}
    salida = []
    for m in sorted(muros):
        i, j, borde = m
        vecino = (i - 1, j) if borde == "v" else (i, j - 1)
        if AFUERA in (duenio.get((i, j), AFUERA), duenio.get(vecino, AFUERA)) or m in lados:
            salida.append(m)
    return salida


def medir(planta: dict, ctx: Contexto, ady: list) -> dict:
    g = ctx.config.grilla_m
    hs = [q["huella_m"] for q in planta["pisos"].values()]
    x0, y0 = min(h[0] for h in hs), min(h[1] for h in hs)
    abiertos = {frozenset((a, b)) for a, b, _, v in ady if v == "abierto"}
    duenios = {p: _duenios(q, x0, y0, g) for p, q in planta["pisos"].items()}
    muros = {p: _muros(duenios[p], abiertos) for p in planta["pisos"]}
    pisos = sorted(muros)
    arriba = [m for p in pisos[1:] for m in [(p, x) for x in muros[p]]]
    apoyados = sum(x in muros[pisos[pisos.index(p) - 1]] for p, x in arriba)
    apoyo = round(100 * apoyados / len(arriba), 1) if arriba else None
    carga = [(p, x) for p in pisos[1:] for x in _de_carga(planta["pisos"][p], duenios[p], muros[p], x0, y0, g,
                                                          ctx.config.ancho_pasillo_m)]
    apoyo_carga = (round(100 * sum(x in muros[pisos[pisos.index(p) - 1]] for p, x in carga) / len(carga), 1)
                   if carga else None)
    garajes = {i for i, e in ctx.espacios.items() if e.tipo == "garaje"}
    vigas, dinteles, sin_apoyo = [], [], []
    for k, p in enumerate(pisos[1:], 1):
        abajo = pisos[k - 1]
        bordes = [x for q, x in carga if q == p and x not in muros[abajo]]
        c = clasificar(bordes, muros[abajo], duenios[abajo], garajes, p, x0, y0, g,
                       ctx.config.viga_max_m, ctx.config.dintel_max_m)
        vigas += c["vigas"]
        dinteles += c["dinteles"]
        sin_apoyo += c["sin_apoyo"]
    total_carga = len(carga) * g
    apoyo_vigas = (round(100 * (1 - sum(t["largo_m"] for t in sin_apoyo) / total_carga), 1)
                   if carga else None)
    separacion = 0.0
    for p in pisos:
        for borde, eje in (("v", 0), ("h", 1)):
            largo: dict = {}
            for m in muros[p]:
                if m[2] == borde:
                    largo[m[eje]] = largo.get(m[eje], 0) + 1
            # la mayor separación entre líneas consecutivas (unir las que distan <= DESFASE_M no la cambia; antes
            # se comparaba cada línea con la anterior y una cadena de líneas cercanas desaparecía entera)
            lineas = sorted(c for c, n in largo.items() if n * g >= LINEA_MIN_M - 1e-9)
            for a, b in zip(lineas, lineas[1:]):
                separacion = max(separacion, (b - a) * g)
    return {"apoyo_muros_altos_pct": apoyo, "apoyo_carga_pct": apoyo_carga,
            "arriostramiento_max_m": round(separacion, 2), "apoyo_carga_vigas_pct": apoyo_vigas,
            "vigas": vigas, "dinteles": dinteles, "carga_sin_apoyo": sin_apoyo}
