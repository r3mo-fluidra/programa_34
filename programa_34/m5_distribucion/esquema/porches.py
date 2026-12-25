"""Porches (usuario, 2026-12-25, desde sus referencias; etapa 3 del handoff de referencias).

- Delantero (exterior, hacia la vía): la entrada cubierta en el escalón junto al garaje (46×52 «front porch»,
  Scottsdale y Bristol «covered entry»). Ocupa el entrante delante de la puerta principal, con su fondo (1,8–2,4 m)
  y al menos 3,5 m²; techo propio sobre el muro del garaje y postes en la esquina exterior (a ≤ 3,6 m).
- Trasero (interior, hacia el patio): delante de la sala, con la puerta al patio, alineado con su muro lateral y de
  su ancho (el borde cae en un eje de la casa), fondo por nivel (2,4 / 3,0 / 3,0) y área ≥ mínimo y ≤ tope
  (46×52 «rear porch» 4,9 × 3,0; Scottsdale «covered deck» 4,6 × 3,0). Techo propio con postes en las esquinas.
- Los dos dentro del polígono edificable (retiros del 02, RS-1-7); si no cabe, aviso.
"""
from __future__ import annotations

import math


def _r(v: float) -> float:
    return round(v + 1e-9, 2)


def _postes(x0: float, x1: float, y: float, sep: float, desde_muro: str | None) -> list:
    """Postes a lo largo del borde libre del porche (y), a ≤ sep; sin poste en el extremo que apoya en un muro."""
    n = max(1, math.ceil((x1 - x0) / sep - 1e-9))
    xs = [x0 + k * (x1 - x0) / n for k in range(n + 1)]
    if desde_muro == "x0":
        xs = xs[1:]
    elif desde_muro == "x1":
        xs = xs[:-1]
    return [(_r(x), _r(y)) for x in xs]


def porches(esq, ctx, cfg: dict, nivel: str | None, edificable: tuple | None = None) -> list:
    cfg = cfg or {}
    salida, avisos = [], []
    sep = float(cfg.get("poste_sep_max_m", 3.6))
    hx0, hy0, hx1, hy1 = esq.envolvente["huellas_m"][1]
    # delantero: el entrante (antejardín de la entrada)
    d = cfg.get("delantero") or {}
    ent = esq.exteriores.get("antejardin_entrada")
    gar = esq.bloque(1, "garaje")
    if d and ent is not None and gar is not None:
        x0, y0, x1, y1 = ent
        fondo = min(y1 - y0, float(d.get("fondo_max_m", 2.4)))
        r = (_r(x0), _r(y1 - fondo), _r(x1), _r(y1))
        area = (r[2] - r[0]) * (r[3] - r[1])
        gx0, _, gx1, _ = gar.rects[0]
        muro = "x1" if abs(x1 - gx0) < 1e-6 else "x0" if abs(x0 - gx1) < 1e-6 else None
        p = {"tipo": "delantero", "rect_m": r, "area_m2": _r(area), "fondo_m": _r(fondo), "techo": "propio",
             "postes_m": _postes(r[0], r[2], r[1], sep, muro)}
        if fondo < float(d.get("fondo_min_m", 1.8)) - 1e-6 or area < float(d.get("area_min_m2", 3.5)) - 1e-6:
            avisos.append(f"porche delantero {fondo:.1f} m de fondo y {area:.1f} m² (pide ≥ "
                          f"{d.get('fondo_min_m', 1.8)} m y ≥ {d.get('area_min_m2', 3.5)} m²)")
        salida.append(p)
    # trasero: delante de la sala, con la puerta al patio
    t = cfg.get("trasero") or {}
    soc = esq.zonas.get((1, "social"))
    patio = next((a for a in esq.accesos if a.id == "patio"), None)
    if t and soc is not None and patio is not None and patio.tramo is not None:
        (ax0, ay), (ax1, _) = patio.tramo
        sala = next((tuple(rc["rect_m"]) for rc in soc.recintos if not rc.get("anexo")
                     and rc["rect_m"][0] - 1e-6 <= (ax0 + ax1) / 2 <= rc["rect_m"][2] + 1e-6
                     and abs(rc["rect_m"][3] - ay) < 1e-6), None)
        if sala is not None:
            fondo = float((t.get("fondo_m") or {}).get(nivel or "opt", 3.0))
            amin = float((t.get("area_min_m2") or {}).get(nivel or "opt", 7.0))
            amax = float(t.get("area_max_m2", 31.0))
            ancho = sala[2] - sala[0]
            if ancho * fondo > amax:   # tope: se acorta el ancho, desde el muro lateral de la sala
                ancho = math.floor(amax / fondo / 0.6) * 0.6
            fondo = max(fondo, math.ceil(amin / ancho / 0.6 - 1e-9) * 0.6) if ancho else fondo
            pega_izq = abs(sala[0] - hx0) < 1e-6 or abs(sala[2] - hx1) > 1e-6
            x0, x1 = (sala[0], sala[0] + ancho) if pega_izq else (sala[2] - ancho, sala[2])
            r = (_r(x0), _r(ay), _r(x1), _r(ay + fondo))
            area = (r[2] - r[0]) * (r[3] - r[1])
            salida.append({"tipo": "trasero", "rect_m": r, "area_m2": _r(area), "fondo_m": _r(fondo),
                           "techo": "propio", "postes_m": _postes(r[0], r[2], r[3], sep, None)})
    if edificable is not None:
        ex0, ey0, ex1, ey1 = edificable
        for p in salida:
            x0, y0, x1, y1 = p["rect_m"]
            if x0 < ex0 - 1e-6 or y0 < ey0 - 1e-6 or x1 > ex1 + 1e-6 or y1 > ey1 + 1e-6:
                avisos.append(f"porche {p['tipo']} fuera del polígono edificable (retiros del 02)")
    esq.medido["porches"] = salida
    if avisos:
        esq.medido["porches_avisos"] = avisos
    return salida
