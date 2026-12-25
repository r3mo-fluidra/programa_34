"""Closets de los dormitorios (usuario, 2026-12-25): se dibujan como las barras del vestier (franja de 0,60).

- El nicho de blancos tomado del dormitorio se sustituye por un closet: vuelve al dormitorio y su closet lo cubre.
- Si la punta del pasillo es del dormitorio (anexo de ≥ 1,2 m de fondo), el closet va al fondo de ese anexo, a lo largo.
- Si no (el dormitorio junto a la escalera), el closet va contra el muro de la puerta, por dentro, en nicho: todo el
  muro desde la punta lejos de la puerta hasta 0,20 m antes de ella (el interruptor), con el muro del nicho dibujado.
- El dormitorio principal con vestier no lleva closet propio.
"""
from __future__ import annotations

FONDO = 0.6
LARGO_MIN = 1.2
LARGO_MAX = 2.4
MARCO = 0.10
ANTES_PUERTA = 0.20   # usuario (2026-12-25): muro libre entre el closet y la puerta, para el interruptor
DORMS = ("dorm", "dorm_huespedes")


def _r(v: float) -> float:
    return round(v + 1e-9, 3)


def _toca(a, b) -> bool:
    """Comparten un tramo de lado."""
    if abs(a[2] - b[0]) < 1e-3 or abs(b[2] - a[0]) < 1e-3:
        return min(a[3], b[3]) - max(a[1], b[1]) > 1e-3
    if abs(a[3] - b[1]) < 1e-3 or abs(b[3] - a[1]) < 1e-3:
        return min(a[2], b[2]) - max(a[0], b[0]) > 1e-3
    return False


def closets_dormitorios(esq, ctx, piso: int = 2) -> list | None:
    z = esq.zonas.get((piso, "privado"))
    if z is None:
        return None
    tipo = lambda i: ctx.espacios[i].tipo if i in ctx.espacios else None  # noqa: E731
    dorms = sorted({rc["id"] for rc in z.recintos if tipo(rc["id"]) in DORMS})
    if not dorms:
        return None
    # blancos → closet del dormitorio del que salió el nicho
    for rc in [rc for rc in z.recintos if tipo(rc["id"]) == "closet_blancos"]:
        duenio = next((d for d in dorms for o in z.recintos if o["id"] == d and _toca(o["rect_m"], rc["rect_m"])
                       and abs(o["rect_m"][0] - rc["rect_m"][0]) < 1e-3 and abs(o["rect_m"][2] - rc["rect_m"][2]) < 1e-3),
                      None)
        if duenio is None:
            continue
        z.recintos.remove(rc)
        z.recintos.insert(0, {"id": duenio, "rect_m": list(rc["rect_m"]), "anexo": True})
        z.puertas = [p for p in z.puertas if rc["id"] not in p["entre"]]
        z.medido["blancos_a_closet"] = duenio
    guardado = list(z.medido.get("guardado") or [])
    hechos = []
    for d in dorms:
        partes = [tuple(rc["rect_m"]) for rc in z.recintos if rc["id"] == d]
        principal = next(tuple(rc["rect_m"]) for rc in z.recintos if rc["id"] == d and not rc.get("anexo"))
        anexos = [tuple(rc["rect_m"]) for rc in z.recintos if rc["id"] == d and rc.get("anexo")]
        puerta = next((p for p in z.puertas if d in p["entre"] and "pasillo" in p["entre"]), None)
        if puerta is None:
            continue
        (px0, py0), (px1, py1) = puerta["tramo"]
        hor = abs(py0 - py1) < 1e-3
        # 1. la punta del pasillo del dormitorio: closet al fondo del anexo, a lo largo
        punta = next((a for a in anexos if hor and abs(a[1] - py0) < 1e-3 and a[3] - a[1] >= 2 * FONDO - 1e-3), None)
        if punta is not None:
            rc = (punta[0], _r(punta[3] - FONDO), punta[2], punta[3])
            guardado.append({"tipo": "barra", "rect_m": rc, "de": d})
            hechos.append(d)
            continue
        if not hor:
            continue
        # 2. contra el muro de la puerta, por dentro, desde la punta lejos de la puerta
        y_m = py0
        adentro = -1 if principal[3] <= y_m + 1e-3 else 1      # el dormitorio está debajo (y menor) o encima
        en_muro = [p for p in partes if abs((p[3] if adentro < 0 else p[1]) - y_m) < 1e-3]
        if not en_muro:
            continue
        x_a, x_b = min(p[0] for p in en_muro), max(p[2] for p in en_muro)
        izq = (px0 + px1) / 2 - x_a > x_b - (px0 + px1) / 2   # la punta lejana es la izquierda
        # usuario (2026-12-25): todo el muro menos 0,20 antes de la puerta (el interruptor), en nicho
        if izq:
            ini, fin = x_a, min(px0, px1) - ANTES_PUERTA
        else:
            ini, fin = max(px0, px1) + ANTES_PUERTA, x_b
        if fin - ini < LARGO_MIN - 1e-3:
            continue
        y0, y1 = (y_m - FONDO, y_m) if adentro < 0 else (y_m, y_m + FONDO)
        x_muro = fin if izq else ini   # el muro del nicho, del lado de la puerta (0,20 de muro para el interruptor)
        guardado.append({"tipo": "barra", "rect_m": (_r(ini), _r(y0), _r(fin), _r(y1)), "de": d, "nicho": True,
                         "muro_nicho_m": [[_r(x_muro), _r(y0)], [_r(x_muro), _r(y1)]]})
        hechos.append(d)
    z.medido["guardado"] = guardado
    z.medido["closets_dormitorios"] = hechos
    return hechos
