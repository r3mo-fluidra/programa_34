"""Bolsillos de circulación como guardado (decisión D1 del usuario, 2026-12-22).

Un bolsillo es un rectángulo de circulación que no es el pasillo ni toca la escalera (su descanso): el hueco de una
fila parcial o del final de una franja. Si es chico (`ANEXO_MIN_M2` a `ANEXO_MAX_M2`), pasa a ser el closet de
guardado del recinto vecino que comparte con él más muro: un `anexo` del recinto (`plantas@2`). Así la circulación
llega solo hasta las puertas y el muro del pasillo queda continuo (apoyo del piso de arriba).

El cambio se queda solo si la planta sigue cumpliendo todas las reglas (`validar`); si no, el bolsillo sigue
siendo circulación. Sin I/O; trabaja sobre la planta en metros y no muta la que recibe.
"""
from __future__ import annotations

from programa_34.m5_distribucion.geometria import EPS, area, muro

ANEXO_MIN_M2 = 0.72     # dos celdas de 0,6 m
ANEXO_MAX_M2 = 6.0      # un walk-in chico; lo más grande sigue siendo circulación
NO_RECIBEN = ("escalera", "garaje")   # la escalera no crece; el garaje no gana muro con la casa


def pasillo(q: dict, ancho_pasillo: float):
    """El pasillo del piso: el rectángulo de circulación más largo de `ancho_pasillo` que sale de la vía (o None)."""
    huella = q["huella_m"]
    xs = [r for r in q["circulacion"]["rects_m"]
          if abs(r[2] - ancho_pasillo) < EPS and abs(r[1] - huella[1]) < EPS and r[3] > r[2]]
    return max(xs, key=lambda r: (r[3], r[0])) if xs else None


def candidatos(q: dict, ancho_pasillo: float, bajo: bool = False) -> list:
    """Rectángulos de circulación de un piso que pueden ser guardado, el más grande primero. En la planta baja
    (`bajo`), lo que toca el fondo de la huella no: puede ser la salida al patio (el 06 abre ahí la puerta)."""
    huella = q["huella_m"]
    fondo = huella[1] + huella[3]
    escaleras = [r["rect_m"] for r in q["recintos"] if r["tipo"] == "escalera"]
    el_pasillo = pasillo(q, ancho_pasillo)
    salida = []
    for c in q["circulacion"]["rects_m"]:
        if c == el_pasillo or any(muro(c, e) > EPS for e in escaleras):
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


def colas(q: dict, ancho_pasillo: float, grilla: float, bajo: bool = False) -> list:
    """[(pasillo, pasillo acortado, cola)]: el tramo final del pasillo como bolsillo, de la cola más larga que cabe en
    `ANEXO_MAX_M2` a la de dos celdas. En la planta baja, si el pasillo llega al fondo de la huella, no (patio)."""
    huella = q["huella_m"]
    salida = []
    for c in [r for r in [pasillo(q, ancho_pasillo)] if r is not None]:
        if bajo and abs(c[1] + c[3] - (huella[1] + huella[3])) < EPS:
            continue
        x, y, w, h = c
        n = min(int(ANEXO_MAX_M2 / (w * grilla) + EPS), int(h / grilla + EPS) - 2)
        for k in range(n, 1, -2):
            t = round(k * grilla, 3)
            salida.append((c, [x, y, w, round(h - t, 3)], [x, round(y + h - t, 3), w, t]))
    return salida


def _con_piso_nuevo(planta: dict, piso) -> tuple[dict, dict]:
    """(copia de la planta, su piso `piso`) donde se pueden cambiar la circulación y los recintos de ese piso sin
    tocar la original (copia superficial: lo demás se comparte)."""
    q = dict(planta["pisos"][piso])
    q["circulacion"] = dict(q["circulacion"])
    q["recintos"] = [dict(r) for r in q["recintos"]]
    return {**planta, "pisos": {**planta["pisos"], piso: q}}, q


def guardar(planta: dict, ancho_pasillo: float, puerta: float, validar, grilla: float | None = None) -> dict:
    """La planta con los bolsillos que se pueden pasar a guardado ya pasados: los que no son el acceso de ningún
    recinto (`puerta` = muro mínimo de una puerta) y dejan la planta válida (`validar(planta)` devuelve True)."""
    actual = planta
    for piso in sorted(planta["pisos"]):
        for c in candidatos(actual["pisos"][piso], ancho_pasillo, piso == min(planta["pisos"])):
            nueva, q = _con_piso_nuevo(actual, piso)
            r = receptor(q, c)
            if r is None:
                continue
            q["circulacion"]["rects_m"] = [x for x in q["circulacion"]["rects_m"] if x != c]
            q["circulacion"]["area_m2"] = round(sum(area(x) for x in q["circulacion"]["rects_m"]), 2)
            r["anexos"] = r.get("anexos", []) + [{"rect_m": list(c), "area_m2": round(area(c), 2), "uso": "guardado"}]
            if validar(nueva):
                actual = nueva
        # la cola del pasillo que ya no lleva a ninguna puerta (decisión M2, como guardado)
        for pasillo, corto, cola in (colas(actual["pisos"][piso], ancho_pasillo, grilla, piso == min(planta["pisos"]))
                                     if grilla else []):
            # a un baño que pierde muro con el pasillo le quedan al menos dos anchos de puerta (si su batiente no
            # cabe, el 06 pone una corrediza, que necesita su bolsillo en el muro)
            if any(muro(r["rect_m"], corto) < muro(r["rect_m"], pasillo) - EPS
                   and muro(r["rect_m"], corto) < 2 * puerta - EPS
                   for r in actual["pisos"][piso]["recintos"] if "bano" in r["tipo"]):
                continue
            nueva, q = _con_piso_nuevo(actual, piso)
            r = receptor(q, cola)
            if r is None:
                continue
            q["circulacion"]["rects_m"] = [corto if x == pasillo else x for x in q["circulacion"]["rects_m"]]
            q["circulacion"]["area_m2"] = round(sum(area(x) for x in q["circulacion"]["rects_m"]), 2)
            r["anexos"] = r.get("anexos", []) + [{"rect_m": cola, "area_m2": round(area(cola), 2), "uso": "guardado"}]
            if validar(nueva):
                actual = nueva
                break
    return actual
