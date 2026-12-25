"""Ejes comunes entre recintos (usuario, 2026-12-25): dos líneas de muro paralelas a ≤ `tol` (0,30 m), de pisos
distintos o del mismo piso, se vuelven un solo eje.

- Las líneas de bloque (grilla) y de la envolvente no se mueven; tampoco los recintos del piso 1 (cargan).
- Se mueven los muros de los recintos del piso 2 (zona privada): hacia una línea fija del piso 1 o del piso 2 si la hay;
  si no, entre dos muros del piso 2, el más corto va hacia el más largo.
- Los closets (blancos, abrigos), los equipos y los límites de planta abierta no cuentan como ejes.
- Tras mover se revisa que ningún recinto quede bajo su mínimo (o peor que antes, si ya lo estaba) y que cada puerta
  siga sobre un muro; si no, el movimiento se deshace y queda como aviso.
"""
from __future__ import annotations

import copy

TOL = 0.30
EPS = 1e-6
NO_EJE = ("closet", "cuarto_maquinas", "despensa")


def _r(v: float) -> float:
    return round(v + 1e-9, 3)


def _lineas(rects: list) -> dict:
    """{(dir, pos): largo total} de los lados de los rects (x0, y0, x1, y1)."""
    salida: dict = {}
    for x0, y0, x1, y1 in rects:
        for k, l in ((("x", _r(x0)), y1 - y0), (("x", _r(x1)), y1 - y0), (("y", _r(y0)), x1 - x0),
                     (("y", _r(y1)), x1 - x0)):
            salida[k] = salida.get(k, 0.0) + l
    return salida


def _es_eje(rid: str) -> bool:
    return not any(t in rid for t in NO_EJE)


def _rects_zona(z, con_anexos: bool = False) -> list:
    return [tuple(rc["rect_m"]) for rc in z.recintos
            if (con_anexos or not rc.get("anexo")) and _es_eje(rc["id"])
            and not (z.medido.get("abierta") and not rc.get("cerrado"))]


def _fijas(esq) -> dict:
    """Líneas que no se mueven: bordes de bloque de los dos pisos, envolventes y recintos del piso 1."""
    rects = [r for bs in esq.bloques.values() for b in bs for r in b.rects]
    rects += [h for h in esq.envolvente.get("huellas_m", {}).values()]
    for (p, _), z in esq.zonas.items():
        if p == 1:
            rects += _rects_zona(z)
    return _lineas(rects)


def _mover(z, d: str, p: float, q: float):
    """Copia de la zona con la línea `d = p` corrida a `q` en recintos, circulación, sobrante, puertas y guardado."""
    z2 = copy.deepcopy(z)
    i0, i1 = (0, 2) if d == "x" else (1, 3)

    def rect(r):
        r = list(r)
        for i in (i0, i1):
            if abs(r[i] - p) < 1e-3:
                r[i] = q
        return r

    for rc in z2.recintos:
        rc["rect_m"] = type(rc["rect_m"])(rect(rc["rect_m"]))
    z2.circulacion = [rect(r) for r in z2.circulacion]
    z2.sobrante = [rect(r) for r in z2.sobrante]
    for g in z2.medido.get("guardado") or ():
        g["rect_m"] = type(g["rect_m"])(rect(g["rect_m"]))
    k = 0 if d == "x" else 1
    for pu in z2.puertas:
        tr = [list(t) for t in pu["tramo"]]
        if abs(tr[0][k] - p) < 1e-3 and abs(tr[1][k] - p) < 1e-3:
            tr[0][k] = tr[1][k] = q
            if pu.get("bisagra"):
                pu["bisagra"] = list(pu["bisagra"])
                pu["bisagra"][k] = q
        pu["tramo"] = tr
    return z2


def _lados(r) -> tuple:
    a, b = abs(r[2] - r[0]), abs(r[3] - r[1])
    return min(a, b), max(a, b)


def _bajo_minimo(z, ctx, minimos: dict) -> dict:
    """{id: cuánto le falta (m)} a cada recinto principal respecto de su mínimo [corto, largo]."""
    salida = {}
    for rc in z.recintos:
        if rc.get("anexo") or rc["id"] not in ctx.espacios:
            continue
        m = minimos.get(ctx.espacios[rc["id"]].tipo)
        c, l = _lados(rc["rect_m"])
        if c <= EPS:
            salida[rc["id"]] = 99.0
            continue
        if m:
            salida[rc["id"]] = max(0.0, m[0] - c) + max(0.0, m[1] - l)
    return salida


def _puertas_en_muro(z) -> bool:
    """Cada puerta queda sobre un lado de algún recinto o tramo de circulación que la cubre entera."""
    rects = [tuple(rc["rect_m"]) for rc in z.recintos] + [tuple(r) for r in z.circulacion]
    for pu in z.puertas:
        (x0, y0), (x1, y1) = pu["tramo"]
        ok = False
        for r in rects:
            if abs(x0 - x1) < 1e-3:   # puerta en un muro vertical
                if any(abs(x0 - r[i]) < 1e-3 for i in (0, 2)) and r[1] - 1e-3 <= min(y0, y1) and max(y0, y1) <= r[3] + 1e-3:
                    ok = True
            elif any(abs(y0 - r[i]) < 1e-3 for i in (1, 3)) and r[0] - 1e-3 <= min(x0, x1) and max(x0, x1) <= r[2] + 1e-3:
                ok = True
            if ok:
                break
        if not ok:
            return False
    return True


def unir_ejes(esq, ctx, minimos: dict, tol: float = TOL) -> dict | None:
    """Une los ejes casi alineados moviendo muros de la zona privada del piso 2. Deja el resultado en
    `esq.medido["ejes_unidos"]` y `["ejes_sin_unir"]`; devuelve ese resumen o None si no hay zona alta."""
    clave = (2, "privado")
    z = esq.zonas.get(clave)
    if z is None:
        return None
    unidos, sin_unir = [], []
    for _ in range(20):   # cada vuelta une un par; se repite hasta que no quede ninguno
        fijas = _fijas(esq)
        movibles = {k: v for k, v in _lineas(_rects_zona(z)).items() if k not in fijas}
        pares = []
        for (d, p), largo in movibles.items():
            for (d2, q), largo2 in list(fijas.items()) + list(movibles.items()):
                dist = abs(p - q)
                if d2 != d or not (1e-3 < dist <= tol + EPS):
                    continue
                fija = (d2, q) in fijas
                # entre dos del piso 2, primero el más corto va al más largo; si no cabe, al revés
                pares.append((not fija, (largo, p) > (largo2, q) if not fija else False, dist, d, p, q))
        probados = {(s["dir"], s["de_m"], s["a_m"]) for s in sin_unir}
        pares = [x for x in sorted(pares) if (x[3], x[4], x[5]) not in probados]
        if not pares:
            break
        _, _, dist, d, p, q = pares[0]
        antes = _bajo_minimo(z, ctx, minimos)
        z2 = _mover(z, d, p, q)
        despues = _bajo_minimo(z2, ctx, minimos)
        peor = [i for i, f in despues.items() if f > antes.get(i, 0.0) + 1e-3]
        registro = {"dir": d, "de_m": p, "a_m": q, "dist_m": round(dist, 3)}
        if peor or not _puertas_en_muro(z2):
            sin_unir.append({**registro, "motivo": ("bajo su mínimo: " + ", ".join(peor)) if peor else
                             "una puerta queda fuera de su muro"})
            continue
        z = z2
        esq.zonas[clave] = z
        unidos.append(registro)
    hechos = {(u["dir"], frozenset((u["de_m"], u["a_m"]))) for u in unidos}
    sin_unir = [x for x in sin_unir if (x["dir"], frozenset((x["de_m"], x["a_m"]))) not in hechos]
    resumen = {"unidos": unidos, "sin_unir": sin_unir}
    esq.medido["ejes_unidos"] = resumen
    if sin_unir:
        z.medido.setdefault("avisos", []).extend(
            f"eje {s['dir']} {s['de_m']:.2f} a {s['dist_m']:.2f} m de {s['a_m']:.2f} sin unir ({s['motivo']})"
            for s in sin_unir)
    return resumen
