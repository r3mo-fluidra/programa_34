"""Dibuja cada planta de un 05_plantas.yaml como PNG, para que los críticos la vean (herramienta de revisión, no
salida del módulo 5).

Uso: python -I herramientas/dibujar_plantas.py <05_plantas.yaml> <04_variantes.yaml> <carpeta> [id ...]

Sin dependencias (PNG con zlib y una fuente de 3 × 5 píxeles incluida). Escala 40 px/m; los pisos van lado a lado,
con la vía (y mínima) abajo. Colores por zona del 04; circulación gris claro; sobrante rayado; anexos y partes, si
existen, con borde punteado. En cada muro compartido con vínculo, una marca en su centro: marrón = puerta,
verde = vano, azul = abierto. Etiqueta: id del recinto (o sus iniciales si no cabe) y área.
"""
import struct
import sys
import zlib
from pathlib import Path

import yaml

ESCALA = 40          # px por metro
MARGEN = 40
TXT = 2              # escala de la fuente
COLOR = {"social": (255, 226, 160), "privado": (176, 214, 255), "servicio": (205, 232, 190),
         "circulacion": (226, 226, 226)}
VINCULO = {"puerta": (150, 80, 20), "vano": (40, 150, 40), "abierto": (40, 90, 220)}
FUENTE = {   # 3 × 5, filas de arriba abajo
    "A": "010101111101101", "B": "110101110101110", "C": "011100100100011", "D": "110101101101110",
    "E": "111100110100111", "F": "111100110100100", "G": "011100101101011", "H": "101101111101101",
    "I": "111010010010111", "J": "001001001101010", "K": "101101110101101", "L": "100100100100111",
    "M": "101111111101101", "N": "110101101101101", "O": "010101101101010", "P": "110101110100100",
    "Q": "010101101110011", "R": "110101110101101", "S": "011100010001110", "T": "111010010010010",
    "U": "101101101101111", "V": "101101101101010", "W": "101101111111101", "X": "101101010101101",
    "Y": "101101010010010", "Z": "111001010100111", "0": "111101101101111", "1": "010110010010111",
    "2": "110001010100111", "3": "110001010001110", "4": "101101111001001", "5": "111100110001110",
    "6": "011100111101111", "7": "111001010010010", "8": "111101111101111", "9": "111101111001110",
    "_": "000000000000111", "-": "000000111000000", ".": "000000000000010", " ": "000000000000000",
    "%": "101001010100101", ":": "000010000010000", "/": "001001010100100", "+": "000010111010000",
    "<": "001010100010001", ">": "100010001010100", "=": "000111000111000", "(": "010100100100010",
    ")": "010001001001010",
}


class Lienzo:
    def __init__(self, ancho, alto):
        self.w, self.h = ancho, alto
        self.px = bytearray(b"\xff" * (ancho * alto * 3))

    def punto(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def rect(self, x0, y0, x1, y1, c):
        for y in range(max(0, y0), min(self.h, y1)):
            i = (y * self.w + max(0, x0)) * 3
            n = min(self.w, x1) - max(0, x0)
            if n > 0:
                self.px[i:i + 3 * n] = bytes(c) * n

    def borde(self, x0, y0, x1, y1, c, grosor=1, punteado=False):
        for t in range(grosor):
            for x in range(x0, x1):
                if not punteado or (x // 4) % 2 == 0:
                    self.punto(x, y0 + t, c)
                    self.punto(x, y1 - 1 - t, c)
            for y in range(y0, y1):
                if not punteado or (y // 4) % 2 == 0:
                    self.punto(x0 + t, y, c)
                    self.punto(x1 - 1 - t, y, c)

    def rayado(self, x0, y0, x1, y1, c):
        for y in range(y0, y1):
            for x in range(x0, x1):
                if (x + y) % 8 == 0:
                    self.punto(x, y, c)

    def texto(self, x, y, s, c=(0, 0, 0), escala=TXT):
        for k, ch in enumerate(s.upper()):
            glifo = FUENTE.get(ch, FUENTE[" "])
            for f in range(5):
                for col in range(3):
                    if glifo[f * 3 + col] == "1":
                        self.rect(x + (k * 4 + col) * escala, y + f * escala,
                                  x + (k * 4 + col + 1) * escala, y + (f + 1) * escala, c)

    def png(self, ruta):
        filas = b"".join(b"\x00" + bytes(self.px[y * self.w * 3:(y + 1) * self.w * 3]) for y in range(self.h))

        def trozo(tipo, datos):
            return struct.pack(">I", len(datos)) + tipo + datos + struct.pack(">I", zlib.crc32(tipo + datos))
        Path(ruta).write_bytes(b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0))
                               + trozo(b"IDAT", zlib.compress(filas, 9)) + trozo(b"IEND", b""))


def ancho_texto(s, escala=TXT):
    return len(s) * 4 * escala


def iniciales(i):
    partes = i.split("_")
    return "".join(x[0] for x in partes if not x.isdigit()) + (partes[-1] if partes[-1].isdigit() else "")


def segmento(a, b):
    """Muro compartido entre dos rectángulos [x, y, w, h] (m): ((x0, y0), (x1, y1)) o None."""
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    e = 1e-6
    if abs(ax + aw - bx) < e or abs(bx + bw - ax) < e:
        x = bx if abs(ax + aw - bx) < e else ax
        y0, y1 = max(ay, by), min(ay + ah, by + bh)
        return ((x, y0), (x, y1)) if y1 - y0 > e else None
    if abs(ay + ah - by) < e or abs(by + bh - ay) < e:
        y = by if abs(ay + ah - by) < e else ay
        x0, x1 = max(ax, bx), min(ax + aw, bx + bw)
        return ((x0, y), (x1, y)) if x1 - x0 > e else None
    return None


def dibujar(p, var, ruta):
    zona = {e["id"]: e["zona"] for e in var["espacios"]}
    pisos = sorted(p["pisos"])
    x0 = min(p["pisos"][k]["huella_m"][0] for k in pisos)
    y0 = min(p["pisos"][k]["huella_m"][1] for k in pisos)
    anchos = [p["pisos"][k]["huella_m"][0] + p["pisos"][k]["huella_m"][2] - x0 for k in pisos]
    alto_m = max(p["pisos"][k]["huella_m"][1] + p["pisos"][k]["huella_m"][3] - y0 for k in pisos)
    ancho_px = int(sum(a * ESCALA for a in anchos) + MARGEN * (len(pisos) + 1))
    alto_px = int(alto_m * ESCALA + MARGEN * 2 + 60)
    lz = Lienzo(max(ancho_px, 700), alto_px)
    m = p["medido"]
    lz.texto(MARGEN, 8, p["id"])
    lz.texto(MARGEN, 24, f"CIRC {m['circulacion_pct']}% DIR {m['relaciones_directas_cumplidas_pct']}% "
                         f"EXC {m['construida_exceso_pct']}% PUNTAJE {p['evaluacion']['puntaje']}")
    ox = MARGEN
    for k, a in zip(pisos, anchos):
        q = p["pisos"][k]

        def px(x, y, ox=ox):   # metros -> píxeles, con la vía (y mínima) abajo
            return int(ox + (x - x0) * ESCALA), int(MARGEN + 40 + (alto_m - (y - y0)) * ESCALA)

        def caja(r):
            xa, ya = px(r[0], r[1] + r[3])
            xb, yb = px(r[0] + r[2], r[1])
            return xa, ya, xb, yb
        rects = {}
        for r in q["circulacion"]["rects_m"]:
            lz.rect(*caja(r), COLOR["circulacion"])
        for r in (q.get("sobrante") or {}).get("rects_m", []):
            lz.rayado(*caja(r), (120, 120, 120))
        for r in q["recintos"]:
            rects[r["id"]] = r["rect_m"]
            lz.rect(*caja(r["rect_m"]), COLOR.get(zona.get(r["id"]), (240, 240, 240)))
        for r in q["recintos"]:
            for extra in r.get("anexos", []) + r.get("partes", []):
                lz.borde(*caja(extra["rect_m"]), (90, 90, 90), punteado=True)
            xa, ya, xb, yb = caja(r["rect_m"])
            lz.borde(xa, ya, xb, yb, (0, 0, 0), 2)
            nombre = r["id"] if ancho_texto(r["id"]) < xb - xa - 6 else iniciales(r["id"])
            area = f"{r['area_m2']:g}"
            cx, cy = (xa + xb) // 2, (ya + yb) // 2
            lz.texto(cx - ancho_texto(nombre) // 2, cy - 12, nombre)
            lz.texto(cx - ancho_texto(area) // 2, cy + 2, area, (70, 70, 70))
        huella = q["huella_m"]
        lz.borde(*caja(huella), (200, 0, 0), 1)
        circ = q["circulacion"]["rects_m"]
        for a_id, b_id, _, v in p["adyacencias"]:
            if v not in VINCULO:
                continue
            ra = [rects[a_id]] if a_id in rects else (circ if a_id.startswith("circulacion_p" + str(k)) else [])
            rb = [rects[b_id]] if b_id in rects else (circ if b_id.startswith("circulacion_p" + str(k)) else [])
            for x in ra:
                for y in rb:
                    s = segmento(x, y)
                    if s:
                        (sx0, sy0), (sx1, sy1) = s
                        mx, my = (sx0 + sx1) / 2, (sy0 + sy1) / 2
                        h = 0.45
                        if abs(sx0 - sx1) < 1e-6:
                            xa, ya = px(mx, my + h)
                            lz.rect(xa - 3, ya, xa + 3, ya + int(2 * h * ESCALA), VINCULO[v])
                        else:
                            xa, ya = px(mx - h, my)
                            lz.rect(xa, ya - 3, xa + int(2 * h * ESCALA), ya + 3, VINCULO[v])
        lz.texto(ox, MARGEN + 46 + int(alto_m * ESCALA), f"PISO {k}  VIA ABAJO")
        ox += int(a * ESCALA) + MARGEN
    lz.png(ruta)


def main():
    plantas = yaml.safe_load(open(sys.argv[1]))
    var = {v["id"]: v for v in yaml.safe_load(open(sys.argv[2]))["variantes"]}
    carpeta = Path(sys.argv[3])
    carpeta.mkdir(parents=True, exist_ok=True)
    elegidas = set(sys.argv[4:])
    for p in plantas["plantas"]:
        if not elegidas or p["id"] in elegidas:
            dibujar(p, var[p["variante"]], carpeta / f"{p['id']}.png")
            print(carpeta / f"{p['id']}.png")


if __name__ == "__main__":
    main()
