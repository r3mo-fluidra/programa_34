"""Zonas del piso 1 (etapa 1 de las correcciones del usuario del 2026-12-23, noche, sobre la planta mínima, y reglas
S1–S8 del servicio sacadas de sus referencias el 2026-12-24):

- servicio: la puerta cortafuego al centro del muro del garaje parte el servicio en dos. Del lado de la casa, el
  mudroom (con la despensa en su punta, si hay); del lado del retiro, la lavandería (con el cuarto de máquinas en su
  punta). La hoja de la cortafuego abre contra el muro que los separa.
- bajo la escalera: el medio baño bajo el extremo alto del segundo tramo de la U, con puerta al pie (la otra mitad del
  lado corto es el arranque, desde la entrada). Con cielo de 8 ft no llega a la altura libre de norma en todo su fondo:
  queda como aviso, no como falla (decisión del usuario).

Mismo formato que la zona privada (`ResultadoZona`), para el dibujo. No puntúan (puntaje 0).
"""
from __future__ import annotations

from programa_34.m5_distribucion.esquema.accesos import mitades_pie
from programa_34.m5_distribucion.esquema.zona_privada import ResultadoZona

MARCO = 0.10


def _r(v: float) -> float:
    return round(v + 1e-9, 2)


def _tipo(ctx, eid: str) -> str:
    return ctx.espacios[eid].tipo


def _ancho_para(area: float, fondo: float, lado_min: float) -> float:
    return _r(max(lado_min, area / fondo if fondo else lado_min))


def _puerta_en(muro: tuple, ancho: float, desde_fin: bool, entre: list, hacia: str) -> dict:
    """Puerta de `ancho` sobre el muro ((x0, y0), (x1, y1)), pegada a una punta (con el marco), bisagra en esa punta."""
    (x0, y0), (x1, y1) = muro
    hor = abs(y0 - y1) < 1e-6
    a, b = (min(x0, x1), max(x0, x1)) if hor else (min(y0, y1), max(y0, y1))
    ancho = min(ancho, max(0.6, b - a - 2 * MARCO))
    if desde_fin:
        s1 = b - MARCO
        s0 = s1 - ancho
        bis = s1
    else:
        s0 = a + MARCO
        s1 = s0 + ancho
        bis = s0
    if hor:
        tramo, bisagra = ((_r(s0), y0), (_r(s1), y0)), (_r(bis), y0)
    else:
        tramo, bisagra = ((x0, _r(s0)), (x0, _r(s1))), (x0, _r(bis))
    return {"entre": entre, "tramo": tramo, "abre_hacia": hacia, "bisagra": bisagra}


def _arriba(v: float, paso: float = 0.05) -> float:
    return _r(int(v / paso - 1e-9) * paso + (paso if v / paso - int(v / paso - 1e-9) > 1e-9 else 0.0))


def _anchos(ctx, espacios, fondo: float, cfg: dict, sin_mudroom: bool, paso_cf: float | None = None) -> dict:
    """Largo de cada pieza del servicio a lo largo de la franja (S2, S3): el mudroom con el paso de la cortafuego al
    vano y el guardado (lockers y closet de escobas) junto a él; la lavandería con su lado mínimo; un tipo fusionado
    o suelto, con su área."""
    paso = max(float(cfg.get("paso_m", 1.05)), paso_cf or 0.0)
    guardado = float(cfg.get("lockers_largo_min_m", 0.9)) + float(cfg.get("escobas_m", 0.6))
    salida = {}
    for e in espacios:
        esp = ctx.espacios[e]
        a = esp.area_m2 / fondo if fondo else esp.lado_min_m
        if esp.tipo == "mudroom":
            salida[e] = 0.0 if sin_mudroom else _arriba(max(esp.lado_min_m, a, paso + guardado))
        elif esp.tipo == "lavanderia":
            salida[e] = _arriba(max(esp.lado_min_m, float(cfg.get("lavanderia_lado_min_m", 1.6)), a))
        else:
            salida[e] = _arriba(max(esp.lado_min_m, a))
    return salida


def largo_servicio(ctx, espacios, fondo: float, cfg: dict, sin_mudroom: bool = False) -> float:
    """Largo justo de la franja de servicio de `fondo` metros (para cortar el bloque en Z1)."""
    return _r(sum(_anchos(ctx, espacios, fondo, cfg, sin_mudroom).values()))


def llenar_servicio(esq, ctx, puertas: dict, cfg: dict | None = None) -> ResultadoZona | None:
    """Usuario (2026-12-24, S-A y reglas S1–S8 de sus referencias): el mudroom en la punta del lado de la casa, con la
    cortafuego y el vano a la cocina enfrente (recorrido recto pegado a un muro); en el muro del garaje, junto a la
    cortafuego, lockers o banca y en el rincón el closet de escobas (S2); la lavandería en el otro extremo, contra el
    muro exterior (ventilada), sin salida, con su puerta desde el mudroom en la punta lejos del garaje (S3). El
    cuarto de máquinas va en el garaje (M5). Sin mudroom (M6): la lavandería ocupa el servicio y abre a la cocina;
    los lockers van en el vestíbulo junto a la cortafuego. None si no aplica."""
    cfg = cfg or {}
    b = esq.bloque(1, "servicio")
    if b is None or len(b.rects) != 1:
        return None
    tipos = {e: _tipo(ctx, e) for e in b.espacios}
    mud = [e for e, t in tipos.items() if t == "mudroom"]
    lav = [e for e, t in tipos.items() if t == "lavanderia"]
    if esq.medido.get("sin_mudroom"):
        return _servicio_sin_mudroom(esq, ctx, b, mud, lav, cfg)
    cf = next((a for a in esq.accesos if a.id == "garaje_servicio"), None)
    if cf is None or cf.tramo is None or not mud or not lav:
        return None
    maq = [e for e, t in tipos.items() if t == "cuarto_maquinas"]   # sin `en_garaje`: en el rincón de la lavandería
    x0, y0, x1, y1 = b.rects[0]
    (a0, b0), (a1, b1) = cf.tramo
    hor = abs(b0 - b1) < 1e-6                 # muro garaje–servicio horizontal: los cortes son verticales
    lo, hi = (x0, x1) if hor else (y0, y1)
    fondo = (y1 - y0) if hor else (x1 - x0)
    centro_cf = (a0 + a1) / 2 if hor else (b0 + b1) / 2
    casa_en_lo = abs(centro_cf - lo) <= abs(hi - centro_cf)
    garaje_en_0 = abs((b0 if hor else a0) - (y0 if hor else x0)) < 1e-6   # el garaje del lado y0 (o x0)
    res = ResultadoZona("servicio", 1)
    cf_lejos = max(a0, a1) if hor else max(b0, b1)
    cf_cerca = min(a0, a1) if hor else min(b0, b1)
    paso_cf = (cf_lejos - lo + MARCO) if casa_en_lo else (hi - cf_cerca + MARCO)
    anchos = _anchos(ctx, [mud[0], lav[0]], fondo, cfg, False, paso_cf)
    a_lav = ctx.espacios[lav[0]].area_m2 + sum(ctx.espacios[e].area_m2 for e in maq)
    w_lav = max(anchos[lav[0]], _arriba(a_lav / fondo))
    w_mud = anchos[mud[0]]
    corte = lo + w_mud if casa_en_lo else hi - w_mud
    # falta largo (la grilla): cede primero la lavandería hasta su lado mínimo; después, el mudroom
    w_lav_min = _arriba(max(ctx.espacios[lav[0]].lado_min_m, float(cfg.get("lavanderia_lado_min_m", 1.6))))
    if (casa_en_lo and hi - corte < w_lav_min - 1e-6) or (not casa_en_lo and corte - lo < w_lav_min - 1e-6):
        corte = hi - w_lav_min if casa_en_lo else lo + w_lav_min
    hasta = cfg.get("mudroom_hasta_m")   # usuario (2026-12-25): el vano se corrió a la cocina; el mudroom llega
    if hasta is not None:                 #   hasta él
        corte = max(corte, hasta) if casa_en_lo else min(corte, hasta)
    w_lav = max(w_lav_min, (hi - corte) if casa_en_lo else (corte - lo))
    if (casa_en_lo and corte < cf_lejos + 0.6) or (not casa_en_lo and corte > cf_cerca - 0.6):
        res.fallas.append(f"la lavandería ({w_lav:.2f} m) no deja el paso del mudroom")
        corte = cf_lejos + 0.6 if casa_en_lo else cf_cerca - 0.6

    def rect(a, c, p=None, q=None):
        p = (y0 if hor else x0) if p is None else p
        q = (y1 if hor else x1) if q is None else q
        return (_r(min(a, c)), _r(min(p, q)), _r(max(a, c)), _r(max(p, q))) if hor else \
            (_r(min(p, q)), _r(min(a, c)), _r(max(p, q)), _r(max(a, c)))

    r_mud = rect(lo, corte) if casa_en_lo else rect(corte, hi)
    r_lav = rect(corte, hi) if casa_en_lo else rect(lo, corte)
    res.recintos.append({"id": mud[0], "rect_m": r_mud})
    lado_g = (y0 if garaje_en_0 else y1) if hor else (x0 if garaje_en_0 else x1)
    if maq:   # rincón exterior de la lavandería, del lado del garaje
        a_m = ctx.espacios[maq[0]].area_m2
        prof = _r(max(ctx.espacios[maq[0]].lado_min_m, 0.9))
        largo = _r(max(0.9, a_m / prof))
        ext = hi if casa_en_lo else lo
        u0, u1 = (ext - largo, ext) if casa_en_lo else (ext, ext + largo)
        p0, p1 = (lado_g, lado_g + prof) if garaje_en_0 else (lado_g - prof, lado_g)
        res.recintos.append({"id": maq[0], "rect_m": rect(u0, u1, p0, p1)})
        q0, q1 = (p1, (y1 if hor else x1)) if garaje_en_0 else ((y0 if hor else x0), p0)
        res.recintos.append({"id": lav[0], "rect_m": rect(u0, u1, q0, q1), "anexo": True})
        res.recintos.append({"id": lav[0], "rect_m": rect(corte, u0) if casa_en_lo else rect(u1, corte)})
        muro_m = ((u0 if casa_en_lo else u1, p0), (u0 if casa_en_lo else u1, p1)) if hor else \
            ((p0, u0 if casa_en_lo else u1), (p1, u0 if casa_en_lo else u1))
        res.puertas.append(_puerta_en(muro_m, puertas.get("cuarto_maquinas", 0.71), not garaje_en_0,
                                      [lav[0], maq[0]], maq[0]))
    else:
        res.recintos.append({"id": lav[0], "rect_m": r_lav})
    sueltos = [e for e in b.espacios if e not in {r["id"] for r in res.recintos}]
    if sueltos:
        res.medido["en_el_mudroom"] = sueltos
    # S2: guardado contra el muro del garaje, entre la cortafuego y el muro de la lavandería
    g0 = cf_lejos + MARCO if casa_en_lo else corte
    g1 = corte if casa_en_lo else cf_cerca - MARCO
    disp = g1 - g0
    esc, lmin = float(cfg.get("escobas_m", 0.6)), float(cfg.get("lockers_largo_min_m", 0.9))
    fl = float(cfg.get("lockers_fondo_m", 0.5))
    guardado = []

    def franja(u0, u1, prof):
        return rect(u0, u1, lado_g, lado_g + prof) if garaje_en_0 else rect(u0, u1, lado_g - prof, lado_g)

    if disp >= esc + lmin - 1e-6:   # el closet de escobas en el rincón del muro de la lavandería
        e0, e1 = (g1 - esc, g1) if casa_en_lo else (g0, g0 + esc)
        guardado.append({"tipo": "escobas", "rect_m": franja(e0, e1, esc)})
        guardado.append({"tipo": "lockers", "rect_m": franja(g0, e0, fl) if casa_en_lo else franja(e1, g1, fl)})
    elif disp >= lmin - 1e-6:
        guardado.append({"tipo": "lockers", "rect_m": franja(g0, g1, fl)})
    elif disp >= 0.6 - 1e-6:
        guardado.append({"tipo": "banca", "rect_m": franja(g0, g1, 0.4)})
    res.medido["guardado"] = guardado
    # mudroom → lavandería: en el muro del corte, en la punta lejos del garaje (fuera del paso cortafuego–vano)
    muro = ((corte, y0), (corte, y1)) if hor else ((x0, corte), (x1, corte))
    res.puertas.append(_puerta_en(muro, puertas.get("lavanderia", 0.76), garaje_en_0, [mud[0], lav[0]], lav[0]))
    res.medido["corte_m"] = _r(corte)
    res.medido["lavanderia_al_extremo"] = True
    return res


def _servicio_sin_mudroom(esq, ctx, b, mud, lav, cfg) -> ResultadoZona | None:
    """M6: la lavandería ocupa el servicio (puerta a la cocina, del acceso servicio–social); el mudroom pasa al
    vestíbulo como lockers contra el muro del garaje, entre la puerta principal y la cortafuego."""
    if not lav:
        return None
    res = ResultadoZona("servicio", 1)
    res.recintos.append({"id": lav[0], "rect_m": tuple(_r(v) for v in b.rects[0])})
    for e in b.espacios:
        if e != lav[0] and e not in mud:
            res.medido.setdefault("en_la_lavanderia", []).append(e)
    cf = next((a for a in esq.accesos if a.id == "garaje_entrada"), None)
    pr = next((a for a in esq.accesos if a.id == "principal"), None)
    guardado = []
    if cf is not None and cf.tramo is not None and abs(cf.tramo[0][0] - cf.tramo[1][0]) < 1e-6:
        xm = cf.tramo[0][0]                       # muro garaje–vestíbulo vertical
        ent = esq.bloque(1, "entrada")
        r = next((r for r in ent.rects if abs(r[0] - xm) < 1e-6 or abs(r[2] - xm) < 1e-6), None) if ent else None
        if r is not None:
            fl = float(cfg.get("lockers_fondo_m", 0.5))
            ys = sorted((cf.tramo[0][1], cf.tramo[1][1]))
            tope = (pr.zona_libre[3] if pr is not None and pr.zona_libre else r[1]) + MARCO
            if ys[0] - MARCO - tope >= float(cfg.get("lockers_largo_min_m", 0.9)) - 1e-6:
                xa, xb = (xm - fl, xm) if abs(r[2] - xm) < 1e-6 else (xm, xm + fl)
                guardado.append({"tipo": "lockers", "rect_m": (_r(xa), _r(tope), _r(xb), _r(ys[0] - MARCO))})
    res.medido["guardado"] = guardado
    res.medido["sin_mudroom"] = True
    res.medido["parcial"] = False
    return res


def llenar_garaje(esq, ctx, cfg: dict) -> ResultadoZona | None:
    """M5 (usuario, 2026-12-24): el cuarto de máquinas en el rincón del fondo del garaje, contra el muro del
    servicio, en la punta del lado exterior (junto a la lavandería), elevado del piso (CPC 507.13). Zona parcial."""
    b = esq.bloque(1, "garaje")
    tipos = tuple(cfg.get("tipos") or ())
    if b is None or not tipos:
        return None
    eids = [e for e in b.espacios if _tipo(ctx, e) in tipos]
    if not eids:
        return None
    gx0, gy0, gx1, gy1 = b.rects[0]
    serv = esq.bloque(1, "servicio")
    huella = esq.envolvente["huellas_m"][1]
    ext_der = abs(gx1 - huella[2]) < 1e-6 or not abs(gx0 - huella[0]) < 1e-6
    if serv is not None:   # la punta del servicio más cerca del muro exterior: ahí la lavandería
        sx0, _, sx1, _ = serv.rects[0]
        ext_der = abs(sx1 - gx1) < abs(sx0 - gx0) if abs(sx1 - gx1) != abs(sx0 - gx0) else ext_der
    fondo, largo = float(cfg.get("fondo_m", 0.9)), float(cfg.get("largo_m", 1.1))
    r = (gx1 - largo, gy1 - fondo, gx1, gy1) if ext_der else (gx0, gy1 - fondo, gx0 + largo, gy1)
    res = ResultadoZona("garaje", 1)
    res.recintos.append({"id": eids[0], "rect_m": tuple(_r(v) for v in r)})
    res.medido["parcial"] = True
    res.medido["elevado_m"] = float(cfg.get("elevado_m", 0.46))
    res.medido["nota"] = "calentador y equipo elevados ≥ 18 in y protegidos del auto (CPC 507.13)"
    return res


def nicho_despensa(esq, ctx) -> ResultadoZona | None:
    """Usuario (2026-12-24): la despensa es un nicho empotrado (0,6 m) que abre a la cocina, en el muro de lo social
    contra el servicio, junto al vano del mudroom (del lado lejos de la cortafuego). Zona parcial de lo social."""
    soc = esq.bloque(1, "social")
    if soc is None:
        return None
    desp = [e for e in soc.espacios if _tipo(ctx, e) == "despensa"]
    vano = next((a for a in esq.accesos if a.id == "servicio_social"), None)
    if not desp or vano is None or vano.tramo is None:
        return None
    (p0, q0), (p1, q1) = vano.tramo
    if abs(q0 - q1) > 1e-6:
        return None
    y = q0
    largo = _r(max(1.2, min(1.8, ctx.espacios[desp[0]].area_m2 / 0.6)))
    xa = max(p0, p1) + MARCO
    for r in soc.rects:   # la pieza de lo social que toca ese muro
        if abs(r[1] - y) < 1e-6 and r[0] - 1e-6 <= xa and xa + largo <= r[2] + 1e-6:
            res = ResultadoZona("social", 1)
            res.recintos.append({"id": desp[0], "rect_m": (_r(xa), _r(y), _r(xa + largo), _r(y + 0.6))})
            res.medido["parcial"] = True   # solo el nicho: lo social no se distribuye aquí
            return res
        if abs(r[1] - y) < 1e-6 and r[0] - 1e-6 <= min(p0, p1) - MARCO - largo:
            xb = min(p0, p1) - MARCO
            res = ResultadoZona("social", 1)
            res.recintos.append({"id": desp[0], "rect_m": (_r(xb - largo), _r(y), _r(xb), _r(y + 0.6))})
            res.medido["parcial"] = True
            return res
    return None


def llenar_bajo_escalera(esq, ctx, puertas: dict, cfg: dict) -> ResultadoZona | None:
    """El medio baño bajo la U: la mitad del pie que no es el arranque, con el fondo de su área (≥ fondo_min, ≤ el
    tramo). Mide la altura libre bajo el tramo y la deja como aviso si no llega."""
    b = esq.bloque(1, "escalera")
    tipos_bajo = tuple(cfg.get("tipos") or ())
    if b is None or not tipos_bajo:
        return None
    mit = mitades_pie(esq, tipos_bajo)
    if not mit:
        return None
    eid = next((e for e in b.espacios if _tipo(ctx, e) in tipos_bajo), None)
    if eid is None:
        return None
    (p0, q0), (p1, q1) = mit[1]
    x0, y0, x1, y1 = b.rects[0]
    hor = abs(q0 - q1) < 1e-6
    ancho = abs(p1 - p0) if hor else abs(q1 - q0)
    largo_u = (y1 - y0) if hor else (x1 - x0)
    tramo = largo_u - float(cfg.get("descanso_m", 1.2))
    fondo = min(tramo, max(float(cfg.get("fondo_min_m", 1.5)), ctx.espacios[eid].area_m2 / ancho))
    fondo = _r(round(fondo / 0.05) * 0.05)
    if hor:
        pie_y = q0
        r = (min(p0, p1), pie_y - fondo, max(p0, p1), pie_y) if abs(pie_y - y1) < 1e-6 else \
            (min(p0, p1), pie_y, max(p0, p1), pie_y + fondo)
    else:
        pie_x = p0
        r = (pie_x - fondo, min(q0, q1), pie_x, max(q0, q1)) if abs(pie_x - x1) < 1e-6 else \
            (pie_x, min(q0, q1), pie_x + fondo, max(q0, q1))
    r = tuple(_r(v) for v in r)
    res = ResultadoZona("escalera", 1)
    res.recintos.append({"id": eid, "rect_m": r})
    # la puerta en el pie, del lado de la esquina exterior (lejos del arranque): abre hacia el medio baño
    (s0, t0), (s1, t1) = mit[0]
    arr = ((s0 + s1) / 2, (t0 + t1) / 2)
    desde_fin = (max(p0, p1) - arr[0] > 0) if hor else (max(q0, q1) - arr[1] > 0)
    res.puertas.append(_puerta_en(mit[1], puertas.get(_tipo(ctx, eid), 0.71), desde_fin,
                                  ["entrada", eid], eid))
    # altura libre bajo el extremo alto del segundo tramo (cielo en el pie, baja con la pendiente del tramo)
    cielo = float(cfg.get("cielo_m", 2.44))
    subida = (cielo + float(cfg.get("entrepiso_m", 0.3))) / 2
    pend = subida / tramo if tramo > 0 else 0.0
    minimo = float(cfg.get("altura_libre_min_m", 2.03))
    util = _r(max(0.0, (cielo - minimo) / pend)) if pend else fondo
    res.medido["altura_libre"] = {"en_la_puerta_m": _r(cielo), "al_fondo_m": _r(cielo - pend * fondo),
                                  "fondo_m": fondo, "largo_con_minimo_m": min(util, fondo), "minimo_m": minimo}
    if util < fondo - 1e-6:
        res.medido.setdefault("avisos", []).append(
            f"{eid} bajo la escalera: {minimo:g} m libres solo en {min(util, fondo):.2f} de {fondo:.2f} m "
            f"(al fondo {cielo - pend * fondo:.2f} m; CRC R305.1)")
    return res


def _celdas_arriba(v: float, g: float) -> float:
    """`v` redondeado hacia arriba a la grilla `g` (con tolerancia de redondeo)."""
    import math
    return _r(math.ceil(v / g - 1e-6) * g)


def llenar_social(esq, ctx, puertas: dict, cfg: dict | None = None) -> ResultadoZona | None:
    """Usuario (2026-12-25, desde sus referencias y el crítico arquitectónico): lo social del piso 1 con el garaje al
    frente y el servicio detrás.

    - sala: la columna fuera del garaje, detrás de la franja en L, hasta el muro trasero de los dos pisos; el eje de
      la puerta principal remata en ella (y en el patio), no en la cocina;
    - cocina y comedor: la columna del garaje, detrás del servicio. La cocina recibe el vano del mudroom (garaje →
      mudroom → cocina) y va del lado exterior si cabe (si no, el comedor cede ese lado); el comedor, del lado de la
      sala;
    - el hueco que deja el servicio de largo justo (opción A): despensa pegada al mudroom, abierta al comedor, y el
      resto nicho de aparador del comedor. Tapa la cocina desde la entrada;
    - lo de un piso detrás del alto: el comedor detrás de la columna del garaje y la sala familiar (si el programa
      trae sala y sala familiar) detrás de la sala; si no, lo toman la cocina y la sala.
    Planta abierta: entre cocina, comedor y sala no hay muros. None si la tipología no es esta."""
    cfg = cfg or {}
    soc, serv, gar = esq.bloque(1, "social"), esq.bloque(1, "servicio"), esq.bloque(1, "garaje")
    if soc is None or serv is None or gar is None or len(serv.rects) != 1:
        return None
    vano = next((a for a in esq.accesos if a.id == "servicio_social"), None)
    if vano is None or vano.tramo is None or abs(vano.tramo[0][1] - vano.tramo[1][1]) > 1e-6:
        return None
    g = 0.6
    gx0, _, gx1, gy1 = gar.rects[0]
    sx0, sy0, sx1, ys = serv.rects[0]
    if abs(sy0 - gy1) > 1e-6:
        return None
    hx0, _, hx1, fondo = esq.envolvente["huellas_m"][1]
    garaje_izq = abs(gx0 - hx0) < 1e-6
    lado_sala = (gx1, hx1) if garaje_izq else (hx0, gx0)
    # el hueco: lo social detrás del garaje, junto al servicio; la pieza detrás de la franja en L
    hueco = next((r for r in soc.rects if abs(r[1] - gy1) < 1e-6 and gx0 - 1e-6 <= r[0] and r[2] <= gx1 + 1e-6), None)
    pieza_l = next((r for r in soc.rects if r[1] < ys - 1e-6 and r is not hueco), None)
    y_sala = pieza_l[1] if pieza_l else ys
    alto = esq.envolvente["huellas_m"].get(2)
    y_dos = min(fondo, alto[3]) if alto else fondo   # el muro trasero de los dos pisos
    tipos = {e: _tipo(ctx, e) for e in soc.espacios}
    de = lambda t: next((e for e, tt in tipos.items() if tt == t), None)  # noqa: E731
    cocina, comedor, desp = de("cocina"), de("comedor"), de("despensa")
    sala, familiar = de("sala"), de("sala_familiar")
    if cocina is None or comedor is None or (sala or familiar) is None:
        return None
    if sala is None:
        sala, familiar = familiar, None
    un_piso = fondo - y_dos if fondo - y_dos >= 2.4 - 1e-6 else 0.0
    banda = (y_dos if un_piso else fondo) - ys
    # cocina y comedor en la columna del garaje. La cocina recibe el vano del mudroom entero; va del lado exterior
    # (sala | comedor | cocina, como el min). Si el vano no le cae, se corre a la cocina y el mudroom se alarga hasta
    # él (crítico arquitectónico, usuario 2026-12-25); solo si tampoco así se invierte el orden.
    v0, v1 = sorted((vano.tramo[0][0], vano.tramo[1][0]))
    vw = v1 - v0
    if abs(sx0 - gx0) < 1e-6 and abs(sx1 - gx1) < 1e-6:   # servicio de todo el ancho: lo exterior, lejos de la sala
        ext_izq = garaje_izq
    else:                                                   # servicio de largo justo: del lado de la lavandería
        ext_izq = abs(sx0 - gx0) < 1e-6
    lav = next((e for e in serv.espacios if _tipo(ctx, e) == "lavanderia"), None)
    lav_min = max(float(cfg.get("lavanderia_lado_min_m", 1.6)),
                  (ctx.espacios[lav].area_m2 / (ys - sy0)) if lav else 0.0)
    # dónde puede ir el vano: dentro del mudroom alargado, dejando a la lavandería su lado mínimo
    lim_a, lim_b = (sx0 + lav_min + MARCO, sx1 - MARCO) if ext_izq else (sx0 + MARCO, sx1 - lav_min - MARCO)
    ancho_col = gx1 - gx0
    sp = {e: ctx.espacios[e] for e in (cocina, comedor)}
    con_comedor = not un_piso   # con un piso detrás, la cocina toma la columna y el comedor sale al jardín
    mejor = None
    for orden in (("cocina", "comedor"), ("comedor", "cocina")) if con_comedor else (("cocina",),):
        for k in range(1, int(ancho_col / g + 1e-9) + (0 if con_comedor else 1)):
            w1 = k * g if con_comedor else ancho_col
            w = {orden[0]: w1, orden[-1]: ancho_col - w1} if con_comedor else {"cocina": ancho_col}
            if con_comedor and min(w.values()) < 1e-6:
                continue
            x_ext = gx0 if ext_izq else gx1
            sgn = 1 if ext_izq else -1
            rects, pos = {}, x_ext
            for n in orden:
                a_, b_ = sorted((pos, pos + sgn * w[n]))
                rects[n] = (_r(a_), _r(ys), _r(b_), _r(ys + banda))
                pos += sgn * w[n]
            rc = rects["cocina"]
            nuevo_v = None
            if not (rc[0] + MARCO - 1e-6 <= v0 and v1 <= rc[2] - MARCO + 1e-6):
                # el vano a la cocina, del lado de la casa (lo más cerca de la cortafuego); si no entra con su
                # ancho, con el mínimo (`vano_min_m`, el paso de una puerta)
                nuevo_v = None
                for ancho_v in (vw, min(vw, float(cfg.get("vano_min_m", 0.9)))):
                    if ext_izq:
                        n1 = min(rc[2], lim_b + MARCO) - MARCO
                        cand = (n1 - ancho_v, n1)
                    else:
                        n0 = max(rc[0], lim_a - MARCO) + MARCO
                        cand = (n0, n0 + ancho_v)
                    if (lim_a - 1e-6 <= cand[0] and cand[1] <= lim_b + 1e-6
                            and rc[0] + MARCO - 1e-6 <= cand[0] and cand[1] <= rc[2] - MARCO + 1e-6):
                        nuevo_v = cand
                        break
                if nuevo_v is None:
                    continue
            falta, ok = 0.0, True
            for n, r in rects.items():
                e = sp[cocina if n == "cocina" else comedor]
                lado = min(r[2] - r[0], r[3] - r[1])
                if lado < _celdas_arriba(e.lado_min_m, g) - 1e-6:
                    ok = False
                falta += max(0.0, e.area_m2 - (r[2] - r[0]) * (r[3] - r[1])) / e.area_m2
            if not ok:
                continue
            ancho_v = (nuevo_v[1] - nuevo_v[0]) if nuevo_v else vw
            clave = (round(falta, 6), orden != ("cocina", "comedor"), -round(ancho_v, 3), nuevo_v is not None,
                     w.get("cocina", 0))
            if mejor is None or clave < mejor[0]:
                mejor = (clave, rects, nuevo_v)
    if mejor is None:
        return None
    rects, nuevo_v = mejor[1], mejor[2]
    res = ResultadoZona("social", 1)
    res.medido["abierta"] = True
    if nuevo_v is not None:   # el vano se corre a la cocina; el mudroom llega hasta él (llenar_servicio)
        y = vano.tramo[0][1]
        dx = nuevo_v[0] - v0
        vano.ancho_m = _r(nuevo_v[1] - nuevo_v[0])
        vano.tramo = ((_r(nuevo_v[0]), y), (_r(nuevo_v[1]), y))
        if vano.zona_libre:
            z_ = vano.zona_libre
            vano.zona_libre = (_r(z_[0] + dx), z_[1], _r(z_[2] + dx), z_[3])
        res.medido["vano_corrido_m"] = _r(dx)
        res.medido["mudroom_hasta_m"] = _r(nuevo_v[0] - MARCO) if ext_izq else _r(nuevo_v[1] + MARCO)
        v0, v1 = nuevo_v
    res.recintos.append({"id": cocina, "rect_m": rects["cocina"]})
    sx_a, sx_b = lado_sala
    res.recintos.append({"id": sala, "rect_m": (_r(sx_a), _r(y_sala), _r(sx_b), _r(y_dos if un_piso else fondo))})
    if "comedor" in rects:
        res.recintos.append({"id": comedor, "rect_m": rects["comedor"]})
    elif familiar:   # un piso detrás (crítico, 2026-12-25): la sala familiar detrás de la cocina (gran sala cocina–
        #              familiar) y el comedor detrás de la sala (lo formal junto)
        res.recintos.append({"id": familiar, "rect_m": (_r(gx0), _r(y_dos), _r(gx1), _r(fondo))})
        res.recintos.append({"id": comedor, "rect_m": (_r(sx_a), _r(y_dos), _r(sx_b), _r(fondo))})
    else:
        res.recintos.append({"id": comedor, "rect_m": (_r(gx0), _r(y_dos), _r(gx1), _r(fondo))})
        res.recintos.append({"id": sala, "rect_m": (_r(sx_a), _r(y_dos), _r(sx_b), _r(fondo)), "anexo": True})
    # la despensa (usuario, 2026-12-25): nicho empotrado de la cocina, en su muro contra el servicio, junto al vano
    # del lado lejos del comedor; abre a la cocina
    rc = rects["cocina"]
    fd = float(cfg.get("despensa_fondo_m", 0.6))
    area_d = ctx.espacios[desp].area_m2 if desp else 0.0
    largo_d = _r(max(1.2, min(1.8, area_d / fd if area_d else 1.2)))
    if ext_izq:
        tramo_d = (max(rc[0], v0 - MARCO - largo_d), v0 - MARCO)
    else:
        tramo_d = (v1 + MARCO, min(rc[2], v1 + MARCO + largo_d))
    if tramo_d[1] - tramo_d[0] >= 1.2 - 1e-6:
        r_d = (_r(tramo_d[0]), _r(ys), _r(tramo_d[1]), _r(ys + fd))
        res.recintos.append({"id": desp or "despensa", "rect_m": r_d, "cerrado": True})
        pu = _puerta_en(((r_d[0], r_d[3]), (r_d[2], r_d[3])), r_d[2] - r_d[0], False,
                        [desp or "despensa", cocina], desp or "despensa")
        pu.pop("bisagra")   # corrediza a todo el frente (aberturas.yaml): sin barrido sobre la cocina
        res.puertas.append(pu)
        if desp is None:
            res.medido["despensa_sin_programa"] = True
    else:
        res.medido.setdefault("avisos", []).append("la despensa no cabe junto al vano en el muro de la cocina")
    # el hueco del servicio justo: nicho de aparador del comedor (abierto a él)
    if hueco is not None:
        duenio = comedor if "comedor" in rects else cocina
        res.recintos.append({"id": duenio, "rect_m": tuple(_r(v) for v in hueco), "anexo": True, "uso": "aparador"})
    # eje de la puerta principal: ¿remata en la sala?
    pr = next((a for a in esq.accesos if a.id == "principal"), None)
    if pr is not None and pr.tramo is not None:
        cx = (pr.tramo[0][0] + pr.tramo[1][0]) / 2
        res.medido["eje_entrada_en_sala"] = bool(sx_a - 1e-6 <= cx <= sx_b + 1e-6)
    res.medido["areas_m2"] = {rc["id"]: _r((rc["rect_m"][2] - rc["rect_m"][0]) * (rc["rect_m"][3] - rc["rect_m"][1]))
                              for rc in res.recintos if not rc.get("anexo")}
    return res


def closet_abrigos(esq, ctx, puertas: dict, cfg: dict | None = None) -> ResultadoZona | None:
    """Usuario (2026-12-25, crítico arquitectónico): el closet de abrigos en el vestíbulo, contra el muro del garaje,
    pasada la zona libre de la puerta principal (fondo 0,6, largo ≥ 1,2), dejando paso libre al lado. Sin mudroom los
    lockers ocupan ese muro y el closet no va. Zona parcial de la entrada."""
    cfg = cfg or {}
    ent, gar = esq.bloque(1, "entrada"), esq.bloque(1, "garaje")
    if ent is None or gar is None or esq.medido.get("sin_mudroom"):
        return None
    eid = next((e for e in ent.espacios if _tipo(ctx, e) == "closet_abrigos"), None)
    pr = next((a for a in esq.accesos if a.id == "principal"), None)
    if eid is None or pr is None or pr.tramo is None or not pr.zona_libre:
        return None
    gx0, _, gx1, _ = gar.rects[0]
    fondo_c = float(cfg.get("closet_fondo_m", 0.6))
    paso = float(cfg.get("closet_paso_m", 1.2))
    largo = _r(max(float(cfg.get("closet_largo_min_m", 1.2)), ctx.espacios[eid].area_m2 / fondo_c))
    for r in ent.rects:   # la columna del vestíbulo, pegada al garaje
        pega_der = abs(r[0] - gx1) < 1e-6
        if not (pega_der or abs(r[2] - gx0) < 1e-6) or r[2] - r[0] < fondo_c + paso - 1e-6:
            continue
        y0 = _r(max(r[1], pr.zona_libre[3]) + MARCO)
        if y0 + largo > r[3] + 1e-6:
            return None
        res = ResultadoZona("entrada", 1)
        # crítico arquitectónico (usuario, 2026-12-25): si la columna da para vestíbulo + estudio (max), el estudio va
        # en la esquina de la vía, del lado de la escalera, con el closet detrás abierto a la franja en L
        est_min = float(cfg.get("estudio_lado_min_m", 2.13))   # IRC R304: lado ≥ 7 ft, área ≥ 6,5 m²
        vest = float(cfg.get("vestibulo_ancho_m", 1.2))
        p0, p1 = sorted((pr.tramo[0][0], pr.tramo[1][0]))
        if pega_der:   # garaje a la izquierda: vestíbulo junto a él, estudio a la derecha (lado de la escalera)
            e0, e1 = max(r[0] + vest, p1 + MARCO), r[2]
        else:          # garaje a la derecha
            e0, e1 = r[0], min(r[2] - vest, p0 - MARCO)
        fondo_est = r[3] - r[1] - fondo_c
        if e1 - e0 >= est_min - 1e-6 and (e1 - e0) * fondo_est >= 6.5 - 1e-6:
            r_e = (_r(e0), _r(r[1]), _r(e1), _r(r[1] + fondo_est))
            res.recintos.append({"id": "estudio", "rect_m": r_e, "cerrado": True})
            muro = ((r_e[2], r_e[1]), (r_e[2], r_e[3])) if not pega_der else ((r_e[0], r_e[1]), (r_e[0], r_e[3]))
            res.puertas.append(_puerta_en(muro, puertas.get("dorm", 0.81), True, ["entrada", "estudio"], "estudio"))
            rc = (r_e[0], r_e[3], r_e[2], _r(r[3]))
            pu = _puerta_en(((rc[0], rc[3]), (rc[2], rc[3])), rc[2] - rc[0], False, ["entrada", eid], eid)
            pu.pop("bisagra")
            res.recintos.append({"id": eid, "rect_m": rc})
            res.puertas.append(pu)
            res.medido.update({"parcial": True, "estudio_sin_programa": True, "paso_libre_m": _r(vest),
                               "estudio_m2": _r((e1 - e0) * fondo_est)})
            return res
        x0, x1 = (r[0], r[0] + fondo_c) if pega_der else (r[2] - fondo_c, r[2])
        rc = (_r(x0), y0, _r(x1), _r(y0 + largo))
        res.recintos.append({"id": eid, "rect_m": rc})
        frente = x1 if pega_der else x0
        pu = _puerta_en(((frente, rc[1]), (frente, rc[3])), rc[3] - rc[1], False, ["entrada", eid], eid)
        pu.pop("bisagra")   # corrediza de dos hojas a todo el frente (aberturas.yaml): sin barrido
        res.puertas.append(pu)
        res.medido["parcial"] = True
        res.medido["paso_libre_m"] = _r(r[2] - r[0] - fondo_c)
        return res
    return None
