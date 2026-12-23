"""Dibuja los esquemas de zonas y ejes (etapa Z1 del m5) de las variantes de un proyecto, como PNG (herramienta de
revisión; en Z1 el esquema no se escribe en el 05).

Uso: python herramientas/dibujar_esquema.py <proyecto> <carpeta> [--n N] [id_variante ...]
     (desde la raíz del repo; sin ids, todas las variantes; N esquemas por variante, por omisión 2)

Por esquema, un PNG con los pisos lado a lado y la vía abajo: el lote, el antejardín y el patio rayados, la circulación
exterior por el retiro lateral punteada, los bloques coloreados por zona con su nombre y su área (real / objetivo),
los ejes en trazo y punto (azul: borde o exterior; violeta: agregado por luz o arriostramiento), las conexiones como
una marca sobre su borde con su largo, y en rojo lo que falla: conexiones cortas, tramos de muro alto sin muro debajo
(más largos que una viga) y los motivos de descarte.
"""
from __future__ import annotations

import importlib.util
import math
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
         "garaje": (190, 200, 185), "privado": (176, 214, 255), "escalera": (215, 215, 215), "flex": (230, 200, 240)}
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


def esquemas_de(v: dict, config, ce, poligonos, env, lote, datos=None):
    ctx = contexto_desde_variante(v, config)
    return esquemas(ctx, poligonos, env.get("frente"), ce, lote, env.get("huella_max_m2"), datos)


def trazo_punto(lz, a, b, c):
    """Línea de trazo y punto entre dos píxeles (horizontal o vertical)."""
    (xa, ya), (xb, yb) = a, b
    n = max(abs(xb - xa), abs(yb - ya))
    for t in range(n + 1):
        if t % 14 < 8 or t % 14 == 10:
            x = xa + (xb - xa) * t // max(n, 1)
            y = ya + (yb - ya) * t // max(n, 1)
            lz.punto(x, y, c)


def dibujar(s, ruta, lote):
    lx0, ly0, lx1, ly1 = lote
    pisos = sorted(s.bloques)
    ancho_m, alto_m = lx1 - lx0, ly1 - ly0
    lz = Lienzo(int(len(pisos) * (ancho_m * ESCALA + MARGEN) + MARGEN), int(alto_m * ESCALA + 2 * MARGEN + 110))
    lz.texto(MARGEN, 6, f"{s.variante}  {s.tipologia}")
    m = s.medido
    lz.texto(MARGEN, 22, f"PUNTAJE {s.puntaje:g}  CIRC {m['circulacion']['pct']:g}%  CRUJIA MAX {m['crujia_max_con_piso_m']:g} M"
                         f"  ENVOLVENTE {s.envolvente['tipo']}")
    for i, d in enumerate(s.descartes[:3]):
        lz.texto(MARGEN, 38 + 14 * i, "DESCARTE: " + d, ROJO)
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
            lz.borde(xa, ya, xb, yb, VERDE, 1, punteado=True)
            for t, ch in enumerate("CIRC EXT"):
                lz.texto((xa + xb) // 2 - 3, ya + 30 + t * 14, ch, VERDE)
        else:
            lz.borde(*caja(s.envolvente["huellas_m"][1]), (150, 150, 150), 1, punteado=True)
        for b in s.bloques[p]:
            for r in b.rects:
                lz.rect(*caja(r), COLOR.get(b.nombre, (240, 240, 240)))
        for b in s.bloques[p]:
            for r in b.rects:
                lz.borde(*caja(r), (0, 0, 0), 2)
        for b in s.bloques[p]:
            r = max(b.rects, key=lambda r: (r[2] - r[0]) * (r[3] - r[1]))
            xa, ya, xb, yb = caja(r)
            cx, cy = (xa + xb) // 2, (ya + yb) // 2
            area = f"{b.area_m2:.1f}/{b.area_objetivo_m2:.1f}"
            lz.texto(cx - ancho_texto(b.nombre) // 2, cy - 12, b.nombre)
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
            for rc in z.recintos:
                xa, ya, xb, yb = caja(rc["rect_m"])
                lz.borde(xa, ya, xb, yb, (60, 60, 60), 1)
                nombre = rc["id"].rsplit("_", 1)[0].replace("closet_blancos", "blancos")
                if xb - xa > ancho_texto(nombre) + 2:
                    lz.texto((xa + xb) // 2 - ancho_texto(nombre) // 2, (ya + yb) // 2 - 3, nombre, (40, 40, 40))
            for pu in z.puertas:
                (x0, y0), (x1, y1) = pu["tramo"]
                pa, pb = px(x0, y0), px(x1, y1)
                lz.rect(min(pa[0], pb[0]) - 1, min(pa[1], pb[1]) - 1, max(pa[0], pb[0]) + 2, max(pa[1], pb[1]) + 2,
                        (255, 255, 255))
            if z.fallas:
                lz.texto(ox, top - 30, ("Z3: " + "; ".join(z.fallas))[:110], ROJO)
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
                r_px = a.ancho_m * ESCALA
                if hor:   # bisagra en la jamba izquierda, la hoja barre hacia la zona libre
                    sy = 1 if zy0 >= y0 - 1e-6 else -1
                    for k in range(0, 91, 3):
                        ang = math.radians(k)
                        lz.punto(int(pa[0] + r_px * math.cos(ang)), int(pa[1] - sy * r_px * math.sin(ang)), c)
                    lz.rect(pa[0] - 1, int(pa[1] - (r_px if sy > 0 else 0)), pa[0] + 2,
                            int(pa[1] + (r_px if sy < 0 else 0)), c)
                else:
                    sx = 1 if zx0 >= x0 - 1e-6 else -1
                    q = pa if pa[1] > pb[1] else pb
                    for k in range(0, 91, 3):
                        ang = math.radians(k)
                        lz.punto(int(q[0] + sx * r_px * math.sin(ang)), int(q[1] - r_px * math.cos(ang)), c)
                    lz.rect(int(q[0] + min(0, sx * r_px)), q[1] - 1, int(q[0] + max(0, sx * r_px)), q[1] + 2, c)
            if not a.cabe or a.tipo in ("principal", "patio", "cortafuego", "servicio_exterior"):
                rot = {"principal": "PUERTA", "patio": "PATIO", "cortafuego": "CF", "servicio_exterior": "SERV"}.get(
                    a.tipo, a.id)
                mx, my = px((x0 + x1) / 2, (y0 + y1) / 2)
                lz.texto(mx - ancho_texto(rot) // 2, my + (8 if hor else -16), rot, c)
        lz.texto(ox, int(top + alto_m * ESCALA + 8), f"PISO {p}  VIA ABAJO", (0, 0, 0))
    leyenda = ("BLOQUES: AREA REAL/OBJETIVO M2. EJES: AZUL BORDE, VIOLETA LUZ O ARRIOSTRE. CONEXION: VERDE OK, ROJO CORTA",
               "ACCESOS: HUECO EN BLANCO, BARRIDO DE LA HOJA, ZONA LIBRE RAYADA, CF PUERTA CORTAFUEGO")
    for i, linea in enumerate(leyenda):
        lz.texto(MARGEN, int(top + alto_m * ESCALA + 26 + 14 * i), linea, (60, 60, 60))
    lz.png(ruta)


def main(argv):
    proyecto, carpeta = argv[0], Path(argv[1])
    n = 2
    ids = []
    resto = argv[2:]
    while resto:
        a = resto.pop(0)
        if a == "--n":
            n = int(resto.pop(0))
        else:
            ids.append(a)
    variantes, config, ce, poligonos, env, lote, datos = cargar(proyecto)
    carpeta.mkdir(parents=True, exist_ok=True)
    for v in variantes:
        if ids and v["id"] not in ids:
            continue
        for i, s in enumerate(esquemas_de(v, config, ce, poligonos, env, lote, datos)[:n], 1):
            ruta = carpeta / f"{v['id']}-e{i}.png"
            dibujar(s, ruta, lote)
            print(ruta, s.tipologia, s.puntaje, "valido" if s.valido else s.descartes,
                  "accesos que fallan:", s.medido.get("accesos", {}).get("fallan"))


if __name__ == "__main__":
    main(sys.argv[1:])
