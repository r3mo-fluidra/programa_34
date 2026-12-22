"""Bolsillos de circulación como guardado (decisión D1 del usuario, 2026-12-22).

Un bolsillo es un rectángulo de circulación que no es el pasillo ni toca la escalera (su descanso): el hueco de una
fila parcial o del final de una franja. Si es chico (`ANEXO_MIN_M2` a `ANEXO_MAX_M2`), pasa a ser el closet de
guardado del recinto vecino que comparte con él más muro: un `anexo` del recinto (`plantas@2`). Así la circulación
llega solo hasta las puertas y el muro del pasillo queda continuo (apoyo del piso de arriba).

El cambio se queda solo si la planta sigue cumpliendo todas las reglas (`validar`); si no, el bolsillo sigue
siendo circulación. Sin I/O; trabaja sobre la planta en metros y no muta la que recibe.
"""
from __future__ import annotations

import copy

from programa_34.m5_distribucion.geometria import EPS, area, muro

ANEXO_MIN_M2 = 0.72     # dos celdas de 0,6 m
ANEXO_MAX_M2 = 6.0      # un walk-in chico; lo más grande sigue siendo circulación
NO_RECIBEN = ("escalera", "garaje")   # la escalera no crece; el garaje no gana muro con la casa


def _es_pasillo(r, huella, ancho_pasillo: float) -> bool:
    return abs(r[2] - ancho_pasillo) < EPS and abs(r[1] - huella[1]) < EPS and r[3] > r[2]


def candidatos(q: dict, ancho_pasillo: float, bajo: bool = False) -> list:
    """Rectángulos de circulación de un piso que pueden ser guardado, el más grande primero. En la planta baja
    (`bajo`), lo que toca el fondo de la huella no: puede ser la salida al patio (el 06 abre ahí la puerta)."""
    huella = q["huella_m"]
    fondo = huella[1] + huella[3]
    escaleras = [r["rect_m"] for r in q["recintos"] if r["tipo"] == "escalera"]
    salida = []
    for c in q["circulacion"]["rects_m"]:
        if _es_pasillo(c, huella, ancho_pasillo) or any(muro(c, e) > EPS for e in escaleras):
            continue
        if bajo and abs(c[1] + c[3] - fondo) < EPS:
            continue
        if ANEXO_MIN_M2 - EPS <= area(c) <= ANEXO_MAX_M2 + EPS:
            salida.append(c)
    return sorted(salida, key=lambda c: (-area(c), c))


def receptor(q: dict, c) -> dict | None:
    """El recinto del piso que comparte más muro con `c` (sin escalera ni garaje)."""
    vecinos = [(muro(r["rect_m"], c), r["id"], r) for r in q["recintos"] if r["tipo"] not in NO_RECIBEN]
    vecinos = [v for v in vecinos if v[0] > EPS]
    return max(vecinos, key=lambda v: (v[0], v[1]))[2] if vecinos else None


def deja_sin_puerta(q: dict, c, puerta: float) -> bool:
    """Algún recinto que abre a `c` (comparte >= `puerta`) no comparte ese largo con el resto de la circulación:
    el bolsillo era su acceso (el 06 le abre la puerta por ahí)."""
    resto = [x for x in q["circulacion"]["rects_m"] if x != c]
    for r in q["recintos"]:
        if muro(r["rect_m"], c) >= puerta - EPS and not any(muro(r["rect_m"], x) >= puerta - EPS for x in resto):
            return True
    return False


def guardar(planta: dict, ancho_pasillo: float, puerta: float, validar) -> dict:
    """La planta con los bolsillos que se pueden pasar a guardado ya pasados: los que no son el acceso de ningún
    recinto (`puerta` = muro mínimo de una puerta) y dejan la planta válida (`validar(planta)` devuelve True)."""
    actual = planta
    for piso in sorted(planta["pisos"]):
        for c in candidatos(actual["pisos"][piso], ancho_pasillo, piso == min(planta["pisos"])):
            nueva = copy.deepcopy(actual)
            q = nueva["pisos"][piso]
            r = receptor(q, c)
            if r is None:
                continue
            q["circulacion"]["rects_m"] = [x for x in q["circulacion"]["rects_m"] if x != c]
            q["circulacion"]["area_m2"] = round(sum(area(x) for x in q["circulacion"]["rects_m"]), 2)
            r.setdefault("anexos", []).append({"rect_m": list(c), "area_m2": round(area(c), 2), "uso": "guardado"})
            if validar(nueva):
                actual = nueva
    return actual
