"""Dibuja los esquemas de zonas y ejes (etapa Z1 del m5) de las variantes de un proyecto, como PNG (herramienta de
revisión; en Z1 el esquema no se escribe en el 05).

Uso: python herramientas/dibujar_esquema.py <proyecto> <carpeta> [--n N] [--mutar] [id_variante ...]
     (desde la raíz del repo; sin ids, todas las variantes; N esquemas por variante, por omisión 2)
     --mutar (E2-D8/D9 de doc/e1_e2_referencias.md): el min se resuelve primero y el opt y el max de la misma casa
     (mismo brief, pisos y número de variante; hoy solo la v1 tiene par seguro) crecen sobre su mejor esquema.

Por esquema, un PNG con los pisos lado a lado y la vía abajo: el lote, el antejardín y el patio rayados, la circulación
exterior por el retiro lateral punteada, los bloques coloreados por zona con su nombre y su área (real / objetivo),
los ejes en trazo y punto (azul: borde o exterior; violeta: agregado por luz o arriostramiento), las conexiones como
una marca sobre su borde con su largo, y en rojo lo que falla: conexiones cortas, tramos de muro alto sin muro debajo
(más largos que una viga) y los motivos de descarte.
"""
from __future__ import annotations

import importlib.util
import math
import dataclasses
import sys
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from programa_34.comun.acceso import reglas_acceso  # noqa: E402
from programa_34.m5_distribucion.esquema import config_esquema, datos_accesos, esquemas  # noqa: E402
from programa_34.m5_distribucion.modelos import (con_acceso, con_catalogo, config_desde_dict,  # noqa: E402
                                                 contexto_desde_variante)
from programa_34.m5_distribucion.validacion import poligonos_por_piso  # noqa: E402

_spec = importlib.util.spec_from_file_location("dibujar_plantas", Path(__file__).with_name("dibujar_plantas.py"))
_dp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_dp)
Lienzo, ancho_texto = _dp.Lienzo, _dp.ancho_texto

ESCALA = 32
MARGEN = 30
COLOR = {"entrada": (255, 200, 140), "social": (255, 226, 160), "servicio": (205, 232, 190),
         "garaje": (190, 200, 185), "privado": (176, 214, 255), "escalera": (215, 215, 215), "flex": (230, 200, 240),
         "estudio": (250, 236, 205)}
ROJO, AZUL, VIOLETA, VERDE = (210, 0, 0), (60, 110, 200), (150, 60, 190), (30, 130, 30)


def cargar(proyecto: str):
    """(variantes, config del m5, config del esquema, polígonos, envolvente, lote) de un proyecto del perfil."""
    leer = lambda r: yaml.safe_load((RAIZ / r).read_text())  # noqa: E731
    variantes = leer(f"{proyecto}/04_variantes.yaml")
    perfil = variantes["perfil"]
    dist = leer(f"datos/perfiles/{perfil}/distribucion.yaml")
    aberturas = leer(f"datos/perfiles/{perfil}/aberturas.yaml")
    acceso, _ = reglas_acceso(aberturas, "aberturas")
    config = con_acceso(con_catalogo(config_desde_dict(dist), leer(f"datos/perfiles/{perfil}/catalogo_espacios.yaml")),
                        acceso)
    env = leer(f"{proyecto}/02_envolvente.yaml")
    poligonos, _ = poligonos_por_piso(env, {1, 2}, "02")
    pol = leer(f"{proyecto}/01_sitio.yaml")["lote"]["poligono_m"]
    lote = (min(p[0] for p in pol), min(p[1] for p in pol), max(p[0] for p in pol), max(p[1] for p in pol))
    datos = datos_accesos(aberturas, dist["esquema"])
    return variantes["variantes"], config, config_esquema(dist), poligonos, env, lote, datos


def esquemas_de(v: dict, config, ce, poligonos, env, lote, datos=None, semilla=None):
    ctx = contexto_desde_variante(v, config)
    return esquemas(ctx, poligonos, env.get("frente"), ce, lote, env.get("huella_max_m2"), datos, semilla)


NIVELES = ("min", "opt", "max")


def casa_y_nivel(vid: str):
    """('familia_tipo-p2', 'min', 'v1') de 'familia_tipo-p2-min-v1'; None si el id no sigue esa forma."""
    partes = vid.rsplit("-", 2)
    if len(partes) == 3 and partes[1] in NIVELES:
        return partes[0], partes[1], partes[2]
    return None


def trazo_punto(lz, a, b, c):
    """Línea de trazo y punto entre dos píxeles (horizontal o vertical)."""
    (xa, ya), (xb, yb) = a, b
    n = max(abs(xb - xa), abs(yb - ya))
    for t in range(n + 1):
        if t % 14 < 8 or t % 14 == 10:
            x = xa + (xb - xa) * t // max(n, 1)
            y = ya + (yb - ya) * t // max(n, 1)
            lz.punto(x, y, c)


def _centro(rects):
    r = max(rects, key=lambda r: (r[2] - r[0]) * (r[3] - r[1]))
    return (r[0] + r[2]) / 2, (r[1] + r[3]) / 2


def explicar(s, ce) -> list:
    """Por qué el puntaje: [(puntos, texto, [(piso, x, y)])] de cada penalización, de la mayor a la menor."""
    pen, w = s.medido["penalizaciones"], ce.puntaje
    bloques = [b for p in sorted(s.bloques) for b in s.bloques[p]]
    items = []
    if pen["area_pct"]:
        difs = sorted(((b.area_m2 - b.area_objetivo_m2, b) for b in bloques), key=lambda x: -abs(x[0]))
        difs = [(d, b) for d, b in difs if abs(d) >= 1.0][:4]
        txt = ", ".join(f"{b.nombre} p{b.piso} {d:+.1f} m2 ({100 * d / b.area_objetivo_m2:+.0f}%)" for d, b in difs)
        items.append((w["area_pct"] * pen["area_pct"], f"AREA: bloques lejos de su objetivo: {txt}",
                      [(b.piso, *_centro(b.rects)) for _, b in difs]))
    if pen.get("faltante_bloque_pct"):
        cortos = [b for b in bloques if b.nombre not in ("garaje", "escalera")
                  and b.area_m2 < 0.97 * b.area_objetivo_m2]
        items.append((w.get("faltante_bloque_pct", 0) * pen["faltante_bloque_pct"],
                      "FALTA AREA: " + ", ".join(f"{b.nombre} p{b.piso} {b.area_m2:.1f} de {b.area_objetivo_m2:.1f} m2"
                                                 for b in cortos),
                      [(b.piso, *_centro(b.rects)) for b in cortos]))
    if pen["circulacion_fuera_pct"]:
        c = s.medido["circulacion"]
        holg = sorted(((b.area_m2 - b.programa_m2 - b.pasillo_m2, b) for b in bloques
                       if b.nombre not in ("garaje", "escalera")), key=lambda x: -x[0])
        holg = [(h, b) for h, b in holg if h >= 3.0][:3]
        items.append((w["circulacion_pct"] * pen["circulacion_fuera_pct"],
                      f"CIRCULACION {c['pct']:g}% (meta {c['meta_pct'][0]:g}-{c['meta_pct'][1]:g}): escalera "
                      f"{c['escalera_m2']:g}, pasillo {c['pasillo_m2']:g} m2 (aparte, holgura {c['holgura_m2']:g} m2 en "
                      + ", ".join(f"{b.nombre} p{b.piso} {h:.1f} m2" for h, b in holg) + ")",
                      [(b.piso, *_centro(b.rects)) for _, b in holg]))
    if pen["sobre_garaje"]:
        garaje = s.bloque(1, "garaje")
        marcas = []
        for b in s.bloques.get(2, []):
            for r in b.rects:
                for q in (garaje.rects if garaje else []):
                    x0, y0, x1, y1 = max(r[0], q[0]), max(r[1], q[1]), min(r[2], q[2]), min(r[3], q[3])
                    if x1 > x0 and y1 > y0:
                        marcas.append((2, (x0 + x1) / 2, (y0 + y1) / 2))
        items.append((w["sobre_garaje"], "SOBRE GARAJE: habitable encima del garaje", marcas[:1]))
    if pen["conexiones_cortas"]:
        cortas = [c for c in s.conexiones if not c.obligatoria and not c.cumple]
        items.append((w["conexion"] * pen["conexiones_cortas"],
                      "CONEXION CORTA: " + ", ".join(f"{c.a}-{c.b} {c.largo_m:g} < {c.minimo_m:g} m" for c in cortas),
                      [(c.piso, (c.borde[0][0] + c.borde[1][0]) / 2, (c.borde[0][1] + c.borde[1][1]) / 2)
                       for c in cortas if c.borde]))
    if pen["formas"]:
        det = s.medido.get("formas_detalle", [])
        items.append((w["forma"] * pen["formas"],
                      "FORMA: " + ", ".join(f"{d['bloque']} p{d['piso']} {d['motivo']}" for d in det),
                      [(d["piso"], *_centro(s.bloque(d["piso"], d["bloque"]).rects)) for d in det
                       if s.bloque(d["piso"], d["bloque"])]))
    if pen["implantacion"]:
        soc = s.bloque(1, "social")
        items.append((w["implantacion"], "IMPLANTACION: lo social no da hacia donde pide el 04 (toca: "
                      + ", ".join(s.medido.get("social_toca", [])) + ")",
                      [(1, *_centro(soc.rects))] if soc else []))
    if pen["apilar"]:
        items.append((w["apilar"] * pen["apilar"], f"APILAR: {pen['apilar']} fila(s) de apilar del 04 sin humedo debajo",
                      []))
    if pen["patio"]:
        items.append((w["patio"], f"PATIO: lado {s.medido['patio_lado_m']:g} m < minimo", []))
    if pen["crujia_exceso_m"]:
        items.append((w["crujia_m"] * pen["crujia_exceso_m"], f"CRUJIA: {pen['crujia_exceso_m']:g} m sobre la luz", []))
    if pen["muro_alto_sin_apoyo_m"]:
        items.append((w["muro_alto_m"] * pen["muro_alto_sin_apoyo_m"],
                      f"MURO ALTO SIN APOYO: {pen['muro_alto_sin_apoyo_m']:g} m (rojo en el piso alto)",
                      [(2, (t["desde_m"] + t["hasta_m"]) / 2 if t["dir"] == "y" else t["pos_m"],
                        t["pos_m"] if t["dir"] == "y" else (t["desde_m"] + t["hasta_m"]) / 2)
                       for t in s.medido["muro_alto_sin_apoyo"]]))
    for (p, _), z in sorted(s.zonas.items()):
        if z.fallas:
            items.append((0.0, f"Z3 PISO {p} (no resta, pero invalida la zona): " + "; ".join(z.fallas), []))
        if z.medido.get("avisos"):
            items.append((0.0, f"AVISO PISO {p} (no resta): " + "; ".join(z.medido["avisos"]), []))
        if z.medido.get("nota"):
            items.append((0.0, f"NOTA PISO {p} ({z.bloque}): {z.medido['nota']}", []))
    return sorted(items, key=lambda x: -x[0])


def _partir(texto: str, ancho_px: int) -> list:
    lineas, linea = [], ""
    for palabra in texto.split(" "):
        prueba = (linea + " " + palabra).strip()
        if ancho_texto(prueba) > ancho_px and linea:
            lineas.append(linea)
            linea = "    " + palabra
        else:
            linea = prueba
    return lineas + [linea]


def dibujar(s, ruta, lote, ce=None):
    lx0, ly0, lx1, ly1 = lote
    pisos = sorted(s.bloques)
    ancho_m, alto_m = lx1 - lx0, ly1 - ly0
    ancho_px = int(len(pisos) * (ancho_m * ESCALA + MARGEN) + MARGEN)
    items = explicar(s, ce) if ce is not None else []
    panel = []
    if items:
        titulo = f"POR QUE EL PUNTAJE ES {s.puntaje:g}: 100 MENOS LO QUE SIGUE; EL NUMERO ROJO LO SENALA EN LA PLANTA"
        panel += [(ln, (0, 0, 0)) for ln in _partir(titulo, ancho_px - 2 * MARGEN)]
        for i, (pts, txt, _) in enumerate(items, 1):
            for j, ln in enumerate(_partir(f"[{i}] -{pts:.1f}  {txt}", ancho_px - 2 * MARGEN)):
                panel.append((ln, ROJO if pts >= 10 else (90, 40, 0)))
    lz = Lienzo(ancho_px, int(alto_m * ESCALA + 2 * MARGEN + 110 + 14 * len(panel) + (10 if panel else 0)))
    lz.texto(MARGEN, 6, f"{s.variante}  {s.tipologia}")
    m = s.medido
    lz.texto(MARGEN, 22, f"PUNTAJE {s.puntaje:g}  CIRC {m['circulacion']['pct']:g}%  CRUJIA MAX {m['crujia_max_con_piso_m']:g} M"
                         f"  ENVOLVENTE {s.envolvente['tipo']}")
    mut = m.get("mutacion")
    lineas = ([("MUTACION: crece sobre " + mut["semilla"] + (" | CONFLICTO: " + "; ".join(mut["conflictos"])
                                                              if mut["conflictos"] else " sin conflictos"),
                ROJO if mut["conflictos"] else VERDE)] if mut else [])
    lineas += [("DESCARTE: " + d, ROJO) for d in s.descartes[:3]]
    for i, (t, c) in enumerate(lineas):
        lz.texto(MARGEN, 38 + 14 * i, t, c)
    top = 90
    for k, p in enumerate(pisos):
        ox = int(MARGEN + k * (ancho_m * ESCALA + MARGEN))

        def px(x, y, ox=ox):
            return int(ox + (x - lx0) * ESCALA), int(top + (ly1 - y) * ESCALA)

        def caja(r):
            xa, ya = px(r[0], r[3])
            xb, yb = px(r[2], r[1])
            return xa, ya, xb, yb
        lz.borde(*caja(lote), (0, 0, 0), 1)
        if p == 1:
            for nombre in [k for k in ("antejardin", "patio", "antejardin_entrada") if k in s.exteriores]:
                r = s.exteriores[nombre]
                lz.rayado(*caja(r), (120, 170, 120))
                xa, ya, xb, yb = caja(r)
                lz.texto((xa + xb) // 2 - ancho_texto(nombre) // 2, (ya + yb) // 2 - 5, nombre, VERDE)
            xa, ya, xb, yb = caja(s.exteriores["circulacion_exterior"])
            if s.medido.get("circulacion_exterior", True):
                lz.borde(xa, ya, xb, yb, VERDE, 1, punteado=True)
                for t, ch in enumerate("CIRC EXT"):
                    lz.texto((xa + xb) // 2 - 3, ya + 30 + t * 14, ch, VERDE)
            else:   # usuario (2026-12-24): sin salida lateral no hay circulación: es retiro (jardín)
                lz.rayado(xa, ya, xb, yb, (120, 170, 120))
            for po in s.medido.get("porches") or ():   # usuario (2026-12-25): porches con techo propio y postes
                xa, ya, xb, yb = caja(po["rect_m"])
                lz.rect(xa, ya, xb, yb, (236, 222, 196))
                lz.borde(xa, ya, xb, yb, (120, 90, 50), 1, punteado=True)
                et = f"PORCHE {po['area_m2']:.1f}"
                if xb - xa > ancho_texto(et) + 2:
                    lz.texto((xa + xb) // 2 - ancho_texto(et) // 2, (ya + yb) // 2 - 5, et, (100, 70, 30))
                for x_, y_ in po["postes_m"]:
                    cx, cy = px(x_, y_)
                    lz.rect(cx - 3, cy - 3, cx + 4, cy + 4, (60, 40, 20))
        else:
            for po in s.medido.get("porches") or ():   # el techo del porche, visto desde arriba
                lz.borde(*caja(po["rect_m"]), (160, 130, 90), 1, punteado=True)
            lz.borde(*caja(s.envolvente["huellas_m"][1]), (150, 150, 150), 1, punteado=True)
        for b in s.bloques[p]:
            for r in b.rects:
                lz.rect(*caja(r), COLOR.get(b.nombre, (240, 240, 240)))
        for b in s.bloques[p]:
            for r in b.rects:
                lz.borde(*caja(r), (0, 0, 0), 2)
        # planta abierta: entre las partes de lo social (sala–comedor y cocina) no hay muro, solo una línea de puntos
        abierta = any(a.get("cocina_social") == "abierto" for a in s.anclas if a.get("bloque") == "social")
        for b in s.bloques[p]:
            # usuario (2026-12-24): el vestíbulo en L es un solo espacio, abierto (sin muro entre sus partes)
            if not ((b.nombre == "social" and abierta) or b.nombre == "entrada"):
                continue
            for i, r1 in enumerate(b.rects):
                for r2 in b.rects[i + 1:]:
                    for (a0, a1), _, fijo, hor in _comunes(r1, r2):
                        if hor:
                            pa, pb = px(a0, fijo), px(a1, fijo)
                            lz.rect(pa[0] + 2, pa[1] - 2, pb[0] - 2, pa[1] + 3, COLOR.get(b.nombre))
                        else:
                            pa, pb = px(fijo, a1), px(fijo, a0)
                            lz.rect(pa[0] - 2, pa[1] + 2, pa[0] + 3, pb[1] - 2, COLOR.get(b.nombre))
                        trazo_punto(lz, pa, pb, (150, 150, 150))
        rotulos_pie = []
        for b in s.bloques[p]:
            zona_b = s.zonas.get((p, b.nombre))
            if (zona_b is not None and not zona_b.medido.get("parcial")) or b.nombre == "escalera":
                # zona llena (o la escalera, con sus tramos dibujados): el rótulo va al pie
                rotulos_pie.append(f"{b.nombre} {b.area_m2:.1f}/{b.area_objetivo_m2:.1f} M2")
                continue
            r = max(b.rects, key=lambda r: (r[2] - r[0]) * (r[3] - r[1]))
            xa, ya, xb, yb = caja(r)
            cx, cy = (xa + xb) // 2, (ya + yb) // 2
            area = f"{b.area_m2:.1f}/{b.area_objetivo_m2:.1f}"
            nombre_b = "loft" if (p > 1 and b.nombre == "social" and any("loft" in e for e in b.espacios)) else b.nombre
            lz.texto(cx - ancho_texto(nombre_b) // 2, cy - 12, nombre_b)
            lz.texto(cx - ancho_texto(area) // 2, cy + 2, area, (70, 70, 70))
            for r2 in b.rects:   # las otras partes de una L llevan su nombre: en lo social, el paso entrada → social
                if r2 is r:
                    continue
                xa, ya, xb, yb = caja(r2)
                rotulo = b.nombre
                if b.nombre == "social":   # en la escalonada la L detrás del servicio es la cocina
                    rotulo = "cocina" if s.envolvente.get("tipo") == "escalonada" else "paso"
                if xb - xa >= ancho_texto(rotulo) + 4:
                    lz.texto((xa + xb) // 2 - ancho_texto(rotulo) // 2, (ya + yb) // 2 - 5, rotulo, (90, 90, 90))
        # ejes: en el piso 1 todos; en el alto, los que rigen sobre él
        for e in s.ejes:
            c = AZUL if e.origen in ("borde", "exterior") else VIOLETA
            for a, b in e.tramos:
                if e.dir == "x":
                    trazo_punto(lz, px(e.pos, a), px(e.pos, b), c)
                else:
                    trazo_punto(lz, px(a, e.pos), px(b, e.pos), c)
        for e in s.ejes:   # rótulo del eje fuera de la huella
            if e.dir == "x":
                x, _ = px(e.pos, 0)
                lz.texto(x - 4, top - 14, e.id, AZUL)
        # muro alto sin muro debajo
        if p > 1:
            for t in m["muro_alto_sin_apoyo"] + m["vigas_declaradas"]:
                c = ROJO if t in m["muro_alto_sin_apoyo"] else VIOLETA
                if t["dir"] == "x":
                    xa, ya = px(t["pos_m"], t["hasta_m"])
                    lz.rect(xa - 2, ya, xa + 3, px(t["pos_m"], t["desde_m"])[1], c)
                else:
                    xa, ya = px(t["desde_m"], t["pos_m"])
                    lz.rect(xa, ya - 2, px(t["hasta_m"], t["pos_m"])[0], ya + 3, c)
        # etapa 4: machones del piso 1 (con la columna en la punta, bajo la viga del alto) y columnas de los ejes de luz
        if p == 1:
            for t in m.get("machones_p1", []):
                if t["dir"] == "x":
                    xa, ya = px(t["pos_m"], t["hasta_m"])
                    lz.rect(xa - 2, ya, xa + 3, px(t["pos_m"], t["desde_m"])[1], (40, 40, 40))
                else:
                    xa, ya = px(t["desde_m"], t["pos_m"])
                    lz.rect(xa, ya - 2, px(t["hasta_m"], t["pos_m"])[0], ya + 3, (40, 40, 40))
            for v in m.get("vigas_declaradas", []):   # la viga del alto, punteada sobre el piso 1, y sus apoyos
                if v.get("tipo") != "viga":
                    continue
                a_ = px(v["pos_m"], v["desde_m"]) if v["dir"] == "x" else px(v["desde_m"], v["pos_m"])
                b_ = px(v["pos_m"], v["hasta_m"]) if v["dir"] == "x" else px(v["hasta_m"], v["pos_m"])
                trazo_punto(lz, a_, b_, VIOLETA)
                for q in v.get("apoyos_m", []):
                    cx, cy = px(v["pos_m"], q) if v["dir"] == "x" else px(q, v["pos_m"])
                    lz.rect(cx - 4, cy - 4, cx + 4, cy + 4, VIOLETA)
            for e in m.get("ejes_columnas", []):
                for q in e["columnas_m"]:
                    cx, cy = px(e["pos_m"], q) if e["dir"] == "x" else px(q, e["pos_m"])
                    lz.rect(cx - 4, cy - 4, cx + 4, cy + 4, VIOLETA)
        # conexiones
        for cx_ in s.conexiones:
            if cx_.piso != p or cx_.borde is None:
                continue
            (x0, y0), (x1, y1) = cx_.borde
            c = VERDE if cx_.cumple else ROJO
            if not cx_.obligatoria and cx_.cumple:
                c = (120, 120, 120)
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            xa, ya = px(mx, my)
            lz.rect(xa - 4, ya - 4, xa + 5, ya + 5, c)
            etiqueta = f"{cx_.largo_m:g}"
            lz.texto(xa + 7, ya - 5, etiqueta, c)
        # zonas (Z3): recintos con su nombre, pasillo rayado, sobrante en gris y puertas interiores
        for (zp_, _), z in s.zonas.items():
            if zp_ != p:
                continue
            for rr in z.circulacion:
                lz.rayado(*caja(rr), (120, 120, 120))
            for rr in z.sobrante:
                lz.rect(*caja(rr), (235, 235, 235))
            principales = {rc["id"]: rc["rect_m"] for rc in z.recintos if not rc.get("anexo")}
            for rc in z.recintos:
                xa, ya, xb, yb = caja(rc["rect_m"])
                if z.medido.get("abierta") and not rc.get("cerrado"):   # planta abierta (2026-12-25): sin muros
                    for pa, pb in (((xa, ya), (xb, ya)), ((xb, ya), (xb, yb)), ((xa, yb), (xb, yb)),
                                   ((xa, ya), (xa, yb))):
                        trazo_punto(lz, pa, pb, (150, 150, 150))
                    continue
                lz.borde(xa, ya, xb, yb, (60, 60, 60), 1)
            for rc in z.recintos:   # anexo (usuario, 2026-12-24): parte del mismo recinto, sin muro con su rect
                if rc.get("uso"):   # nicho (aparador): su rótulo
                    xa, ya, xb, yb = caja(rc["rect_m"])
                    t = rc["uso"] if xb - xa > ancho_texto(rc["uso"]) + 2 else rc["uso"][:3]
                    lz.texto((xa + xb) // 2 - ancho_texto(t) // 2, (ya + yb) // 2 - 3, t, (90, 90, 90))
                if not rc.get("anexo") or rc["id"] not in principales:
                    continue
                for (a0, a1), _, fijo, hor in _comunes(tuple(rc["rect_m"]), tuple(principales[rc["id"]])):
                    pa, pb = (px(a0, fijo), px(a1, fijo)) if hor else (px(fijo, a1), px(fijo, a0))
                    if hor:
                        lz.rect(pa[0] + 1, pa[1] - 1, pb[0] - 1, pa[1] + 2, COLOR.get(z.bloque, (240, 240, 240)))
                    else:
                        lz.rect(pa[0] - 1, pa[1] + 1, pa[0] + 2, pb[1] - 1, COLOR.get(z.bloque, (240, 240, 240)))
                    trazo_punto(lz, pa, pb, (150, 150, 150))
            for rc in z.recintos:
                if rc.get("anexo"):
                    continue
                xa, ya, xb, yb = caja(rc["rect_m"])
                nombre = rc["id"].rsplit("_", 1)[0].replace("closet_blancos", "blancos")
                if xb - xa <= ancho_texto(nombre) + 2:   # rótulo corto para los recintos chicos
                    nombre = CORTOS.get(nombre, nombre)
                if xb - xa > ancho_texto(nombre) + 2:
                    lz.texto((xa + xb) // 2 - ancho_texto(nombre) // 2, (ya + yb) // 2 - 3, nombre, (40, 40, 40))
            rect_de = {rc["id"]: rc["rect_m"] for rc in z.recintos}
            for pu in z.puertas:
                (x0, y0), (x1, y1) = pu["tramo"]
                pa, pb = px(x0, y0), px(x1, y1)
                lz.rect(min(pa[0], pb[0]) - 1, min(pa[1], pb[1]) - 1, max(pa[0], pb[0]) + 2, max(pa[1], pb[1]) + 2,
                        (255, 255, 255))
                rr = rect_de.get(pu["abre_hacia"])
                if rr and pu.get("bisagra"):
                    hoja(lz, px, pu["tramo"], pu["bisagra"], ((rr[0] + rr[2]) / 2, (rr[1] + rr[3]) / 2), (60, 60, 60))
            for gu in z.medido.get("guardado") or ():   # S2 (2026-12-24): lockers, banca y closet de escobas
                xa, ya, xb, yb = caja(gu["rect_m"])
                lz.rayado(xa, ya, xb, yb, (120, 150, 110))
                lz.borde(xa, ya, xb, yb, (90, 110, 80), 1)
                et = {"lockers": "LOCK", "escobas": "ESC", "banca": "BANCA", "barra": "", "estantes": "EST",
                      "blancos": "BL"}.get(gu["tipo"], gu["tipo"])
                if et and xb - xa > ancho_texto(et) + 2:
                    lz.texto((xa + xb) // 2 - ancho_texto(et) // 2, (ya + yb) // 2 - 3, et, (40, 60, 30))
                if gu.get("muro_nicho_m"):   # usuario (2026-12-25): el closet en nicho, con su muro
                    (ma, mb) = gu["muro_nicho_m"]
                    pa, pb = px(*ma), px(*mb)
                    lz.rect(min(pa[0], pb[0]) - 1, min(pa[1], pb[1]), max(pa[0], pb[0]) + 2, max(pa[1], pb[1]),
                            (40, 40, 40))
            if z.fallas:
                lz.texto(ox, top - 30, ("Z3: " + "; ".join(z.fallas))[:110], ROJO)
        escalera_u(lz, px, s, p)
        # accesos (Z2): hueco en blanco sobre el muro, zona libre rayada, barrido de la hoja y rótulo
        for a in s.accesos:
            if a.piso != p or a.tramo is None:
                continue
            c = (20, 20, 20) if a.cabe else ROJO
            if a.zona_libre:
                lz.rayado(*caja(a.zona_libre), (150, 150, 220) if a.cabe else ROJO)
            (x0, y0), (x1, y1) = a.tramo
            pa, pb = px(x0, y0), px(x1, y1)
            hor = abs(y0 - y1) < 1e-6
            if hor:
                lz.rect(min(pa[0], pb[0]), pa[1] - 3, max(pa[0], pb[0]) + 1, pa[1] + 4, (255, 255, 255))
            else:
                lz.rect(pa[0] - 3, min(pa[1], pb[1]), pa[0] + 4, max(pa[1], pb[1]) + 1, (255, 255, 255))
            for q in (pa, pb):   # jambas
                lz.rect(q[0] - 2, q[1] - 2, q[0] + 3, q[1] + 3, c)
            if a.operacion == "batiente" and a.zona_libre:
                zx0, zy0, zx1, zy1 = a.zona_libre
                hoja(lz, px, a.tramo, a.bisagra, ((zx0 + zx1) / 2, (zy0 + zy1) / 2), c)
            if not a.cabe or a.tipo in ("principal", "patio", "cortafuego", "servicio_exterior"):
                rot = {"principal": "PUERTA", "patio": "PATIO", "cortafuego": "CF", "servicio_exterior": "SERV"}.get(
                    a.tipo, a.id)
                mx, my = px((x0 + x1) / 2, (y0 + y1) / 2)
                lz.texto(mx - ancho_texto(rot) // 2, my + (8 if hor else -16), rot, c)
        # por qué el puntaje: número rojo donde ocurre cada penalización
        usados: dict = {}
        for i, (_, _, marcas) in enumerate(items, 1):
            for (mp, mx, my) in marcas:
                if mp != p:
                    continue
                xa, ya = px(mx, my)
                n = usados.get((xa // 20, ya // 20), 0)
                usados[(xa // 20, ya // 20)] = n + 1
                et = str(i)
                bx, by = xa - 6 + 20 * n, ya + 16
                lz.rect(bx - 2, by - 2, bx + ancho_texto(et) + 3, by + 11, ROJO)
                lz.texto(bx, by, et, (255, 255, 255))
        rn = m.get("ranura") if p > 1 else None
        if rn and rn.get("uso") == "techo" and rn.get("rect_m"):   # R2-A: el rincón sobre la escalera, sin construir
            xa, ya, xb, yb = caja(rn["rect_m"])
            lz.borde(xa, ya, xb, yb, (120, 120, 120), 1, punteado=True)
            lz.texto((xa + xb) // 2 - ancho_texto("techo") // 2, (ya + yb) // 2 - 5, "techo", (110, 110, 110))
        lz.texto(ox, int(top + alto_m * ESCALA + 8), "  ".join([f"PISO {p}  VIA ABAJO"] + rotulos_pie), (0, 0, 0))
    leyenda = ("BLOQUES: AREA REAL/OBJETIVO M2. EJES: AZUL BORDE, VIOLETA LUZ O ARRIOSTRE. CONEXION: VERDE OK, ROJO CORTA",
               "ACCESOS: HUECO EN BLANCO, BARRIDO DE LA HOJA, ZONA LIBRE RAYADA, CF PUERTA CORTAFUEGO")
    for i, linea in enumerate(leyenda):
        lz.texto(MARGEN, int(top + alto_m * ESCALA + 26 + 14 * i), linea, (60, 60, 60))
    y0 = int(top + alto_m * ESCALA + 26 + 14 * len(leyenda) + 10)
    for i, (ln, c) in enumerate(panel):
        lz.texto(MARGEN, y0 + 14 * i, ln, c)
    lz.png(ruta)


def _comunes(r1, r2):
    """Tramos de borde que comparten dos rectángulos: [((desde, hasta), _, coordenada fija, horizontal)]."""
    out = []
    for y in (r1[1], r1[3]):
        if any(abs(y - v) < 1e-6 for v in (r2[1], r2[3])):
            a0, a1 = max(r1[0], r2[0]), min(r1[2], r2[2])
            if a1 - a0 > 1e-6:
                out.append(((a0, a1), None, y, True))
    for x in (r1[0], r1[2]):
        if any(abs(x - v) < 1e-6 for v in (r2[0], r2[2])):
            a0, a1 = max(r1[1], r2[1]), min(r1[3], r2[3])
            if a1 - a0 > 1e-6:
                out.append(((a0, a1), None, x, False))
    return out


CORTOS = {"bano_principal": "BP", "vestier": "VE", "blancos": "BL", "dorm_principal": "PPAL", "bano": "B",
          "lavanderia": "LAV", "dorm": "D", "medio_bano": "MB", "cuarto_maquinas": "CM", "despensa": "DESP",
          "mudroom": "MUD"}


def linea(lz, a, b, c, punteada=False, grosor=1):
    """Recta entre dos píxeles (cualquier dirección); punteada: trazos de 4 px cada 8."""
    (xa, ya), (xb, yb) = a, b
    n = max(abs(xb - xa), abs(yb - ya), 1)
    for t in range(n + 1):
        if punteada and t % 8 >= 4:
            continue
        x, y = xa + (xb - xa) * t // n, ya + (yb - ya) * t // n
        lz.rect(x, y, x + grosor, y + grosor, c)


def escalera_u(lz, px, s, p):
    """Usuario (2026-12-24): la U en planta como se dibuja una escalera. Tramo 1 en la mitad del arranque (junto al
    vestíbulo), del pie hacia el descanso; descanso lleno en la otra punta; tramo 2 de vuelta, en la otra mitad.
    Piso 1: tramo 1 con huellas hasta la línea de corte (diagonal), lo de arriba del corte punteado, flecha SUBE; bajo
    el tramo 2 el medio baño (su recinto). Lado hacia el vestíbulo: baranda (línea fina), no muro. Piso alto: los dos
    tramos y el descanso, flecha BAJA desde la llegada."""
    b = s.bloque(p, "escalera")
    arr = next((a for a in s.accesos if a.id == "escalera_1"), None)
    if b is None or arr is None or arr.tramo is None:
        return
    x0, y0, x1, y1 = b.rects[0]
    (ax0, ay0), (ax1, ay1) = arr.tramo
    if y1 - y0 < x1 - x0 or abs(ay0 - ay1) > 1e-6:
        return   # solo la U con su largo a lo hondo y el pie en un lado corto (la del ejemplo)
    xm = (x0 + x1) / 2
    pie_atras = abs(ay0 - y1) < abs(ay0 - y0)
    h1 = (x0, xm) if (ax0 + ax1) / 2 < xm else (xm, x1)          # mitad del tramo 1 (arranque)
    h2 = (xm, x1) if h1[0] == x0 else (x0, xm)
    desc = 1.2
    yd0, yd1 = (y0, y0 + desc) if pie_atras else (y1 - desc, y1)  # descanso
    ya_, yb_ = (yd1, y1) if pie_atras else (y0, yd0)              # largo de los tramos
    n = 7
    gris, negro = (90, 90, 90), (20, 20, 20)
    corte = ya_ + (yb_ - ya_) * 0.45 if pie_atras else yb_ - (yb_ - ya_) * 0.45
    mb = next((tuple(r["rect_m"]) for r in s.zonas.get((1, "escalera")).recintos), None) \
        if p == 1 and s.zonas.get((1, "escalera")) else None
    for k in range(1, n):
        y = ya_ + (yb_ - ya_) * k / n
        bajo_corte = (y > corte) if pie_atras else (y < corte)
        punteada = p == 1 and not bajo_corte
        linea(lz, px(h1[0], y), px(h1[1], y), gris, punteada)
        if mb is None or not (mb[1] - 1e-6 <= y <= mb[3] + 1e-6):
            linea(lz, px(h2[0], y), px(h2[1], y), gris, p == 1)
    linea(lz, px(xm, ya_), px(xm, yb_), negro, False, 2)           # muro entre tramos (ojo de la U)
    linea(lz, px(x0, yd1 if pie_atras else yd0), px(x1, yd1 if pie_atras else yd0), gris, p == 1)   # borde descanso
    if p == 1:   # línea de corte en diagonal sobre el tramo 1
        linea(lz, px(h1[0], corte - 0.25), px(h1[1], corte + 0.25), negro, False, 2)
    # flecha: SUBE desde el pie (piso 1) o BAJA desde la llegada (piso alto)
    cx = (h1[0] + h1[1]) / 2 if p == 1 else (h2[0] + h2[1]) / 2
    y_ini = yb_ - 0.2 if pie_atras else ya_ + 0.2
    y_fin = (corte if p == 1 else ya_ + 0.3) if pie_atras else (corte if p == 1 else yb_ - 0.3)
    linea(lz, px(cx, y_ini), px(cx, y_fin), negro, False, 2)
    d = -0.15 if y_fin < y_ini else 0.15
    linea(lz, px(cx, y_fin), px(cx - 0.15, y_fin - d), negro, False, 2)
    linea(lz, px(cx, y_fin), px(cx + 0.15, y_fin - d), negro, False, 2)
    rot = "SUBE" if p == 1 else "BAJA"
    tx, ty = px(cx, y_ini)
    lz.texto(tx - ancho_texto(rot) // 2, ty + (4 if pie_atras else -14), rot, negro)
    if p == 1:   # baranda hacia el vestíbulo: el muro lleno se cambia por una línea fina
        ent = s.bloque(1, "entrada")
        for r in (ent.rects if ent else []):
            for (a0, a1), _, fijo, hor in _comunes((x0, y0, x1, y1), tuple(r)):
                if hor:
                    continue
                pa, pb = px(fijo, a1), px(fijo, a0)
                lz.rect(pa[0] - 1, pa[1] + 2, pa[0] + 2, pb[1] - 2, COLOR.get("entrada", (240, 240, 240)))
                linea(lz, pa, pb, negro, False, 1)


def hoja(lz, px, tramo, bisagra, hacia, c):
    """Barrido de una puerta batiente: arco de 90° con centro en la `bisagra` y la hoja abierta contra el muro, del
    lado de `hacia` (un punto del recinto al que abre)."""
    (x0, y0), (x1, y1) = tramo
    if bisagra is None:
        bisagra = (x0, y0)
    hx, hy = bisagra
    ox, oy = (x1, y1) if math.dist((x0, y0), bisagra) < math.dist((x1, y1), bisagra) else (x0, y0)
    r = math.dist((hx, hy), (ox, oy))
    if r < 1e-6:
        return
    ux, uy = (ox - hx) / r, (oy - hy) / r
    nx, ny = -uy, ux
    if (hacia[0] - hx) * nx + (hacia[1] - hy) * ny < 0:
        nx, ny = -nx, -ny
    for k in range(0, 91, 3):
        t = math.radians(k)
        lz.punto(*px(hx + r * (math.cos(t) * ux + math.sin(t) * nx), hy + r * (math.cos(t) * uy + math.sin(t) * ny)), c)
    for k in range(0, 21):   # la hoja abierta, contra el muro
        f = k / 20
        q = px(hx + r * f * nx, hy + r * f * ny)
        lz.rect(q[0] - 1, q[1] - 1, q[0] + 1, q[1] + 1, c)


def main(argv):
    proyecto, carpeta = argv[0], Path(argv[1])
    n = 2
    ids = []
    mutar = False
    sin_mud = False
    resto = argv[2:]
    while resto:
        a = resto.pop(0)
        if a == "--n":
            n = int(resto.pop(0))
        elif a == "--mutar":
            mutar = True
        elif a == "--sin-mudroom":   # M6 (2026-12-24): alternativa del min, el garaje entra al vestíbulo
            sin_mud = True
        else:
            ids.append(a)
    variantes, config, ce, poligonos, env, lote, datos = cargar(proyecto)
    if sin_mud:
        ce = dataclasses.replace(ce, sin_mudroom=True)
    carpeta.mkdir(parents=True, exist_ok=True)
    if mutar:   # el min antes que el opt y el max de su casa
        variantes = sorted(variantes, key=lambda v: (casa_y_nivel(v["id"]) or (v["id"], "", ""))[0::2] +
                           (NIVELES.index(casa_y_nivel(v["id"])[1]) if casa_y_nivel(v["id"]) else 0,))
    semillas = {}
    for v in variantes:
        if ids and v["id"] not in ids:
            continue
        cn = casa_y_nivel(v["id"]) if mutar else None
        semilla = semillas.get((cn[0], cn[2])) if cn and cn[1] != "min" else None
        lista = esquemas_de(v, config, ce, poligonos, env, lote, datos, semilla)
        if cn and cn[1] == "min" and lista:
            semillas[(cn[0], cn[2])] = lista[0].semilla
        for i, s in enumerate(lista[:n], 1):
            ruta = carpeta / f"{v['id']}-e{i}{'-sin_mudroom' if sin_mud else ''}.png"
            dibujar(s, ruta, lote, ce)
            print(ruta, s.tipologia, s.puntaje, "valido" if s.valido else s.descartes,
                  "accesos que fallan:", s.medido.get("accesos", {}).get("fallan"))


if __name__ == "__main__":
    main(sys.argv[1:])
