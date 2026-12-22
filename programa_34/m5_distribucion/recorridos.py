"""Recorridos de una planta sobre la grilla (etapa 3, criterios 1 y 3 del usuario): cruces y puertas del baño
compartido. Independiente del generador, sobre la planta en metros, como las reglas.

Grafo: celdas de circulación de la grilla (vecinas en 4 direcciones) y recintos. Un recinto se une a las celdas de
circulación que tocan su borde (ahí puede ir su puerta) y a otro recinto solo si el grafo de comunicación los une
(vínculo). La escalera une los pisos.

Cruces (definición de la crítica de circulaciones y de arquitectura del plan de la etapa 3). Tres recorridos:
- visitas:  entrada -> sala (o el estar principal); puede atravesar lo social formal (entrada, sala, comedor, great
  room, planta abierta).
- servicio: garaje -> cocina (o el fusionado que la contiene); puede atravesar el mudroom (y su fusión con la
  lavandería).
- familia:  cada dormitorio -> cocina (o estar); puede atravesar lo social, pero solo por vanos o sin muro (entrar por
  puerta a un recinto ajeno es cruzarlo).
Nadie atraviesa dormitorios, baños, vestier ni el garaje (salvo como origen). Un recorrido cruza si:
1. no tiene camino dentro de lo permitido, o
2. su camino permitido es más largo que 1,3 × el camino libre + 3 m (con un rodeo así se corta por donde no se debe;
   el libre puede atravesar lo social y el servicio, nunca lo privado ni el garaje), o
3. (visitas y servicio) pasa por todas las celdas donde puede ir la puerta de un recinto privado que no es su origen
   ni su destino (la puerta de un dormitorio inevitable en el recorrido de las visitas).
"""
from __future__ import annotations

import math

import networkx as nx

from programa_34.m5_distribucion.modelos import Contexto

PASO_RECINTO_M = 3.0     # largo de atravesar un recinto
ESCALERA_M = 4.0         # largo de subir un piso
RODEO = (1.3, 3.0)       # el camino permitido cruza si es más largo que a × libre + b
FORMALES = ("entrada", "sala", "comedor", "great_room", "planta_abierta")
SERVICIO_PASO = ("mudroom",)
DORMITORIOS = ("dorm", "dorm_principal", "dorm_huespedes")
# recintos donde el m6 pone cada puerta exterior de la que sale un recorrido (`recorridos.*.desde` de aberturas.yaml)
RECINTO_DE_PUERTA = {"principal": "entrada", "porton": "garaje"}
RODEO_06 = 1000.0       # como el m6: un recinto a evitar se cruza solo si no hay otro camino


class Recorridos:
    def __init__(self, planta: dict, ctx: Contexto, g: nx.Graph):
        self.ctx, self.g = ctx, g
        self.gr = ctx.config.grilla_m
        hs = [q["huella_m"] for q in planta["pisos"].values()]
        self.x0, self.y0 = min(h[0] for h in hs), min(h[1] for h in hs)
        self.red = nx.Graph()
        self.contacto: dict = {}         # recinto -> celdas de circulación donde puede ir su puerta
        for piso, q in sorted(planta["pisos"].items()):
            duenio = {}
            for r in q["recintos"]:
                for c in self._celdas(r["rect_m"]):
                    duenio[c] = r["id"]
            circ = set()
            for r in q["circulacion"]["rects_m"]:
                if min(r[2], r[3]) >= ctx.config.ancho_circulacion_m - 1e-9:
                    circ |= self._celdas(r)
            for c in sorted(circ):
                n = ("c", piso, c)
                self.red.add_node(n)
                for d in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                    v = (c[0] + d[0], c[1] + d[1])
                    if v in circ:
                        self.red.add_edge(n, ("c", piso, v), w=self.gr)
                    elif v in duenio and duenio[v] in g and any(
                            n2.startswith(f"circulacion_p{piso}#") for n2 in g[duenio[v]]):
                        self.contacto.setdefault(duenio[v], set()).add(n)
        for rid, cs in sorted(self.contacto.items()):
            for c in sorted(cs):
                self.red.add_edge(("r", rid), c, w=self.gr / 2)
        for a, b, d in sorted(g.edges(data=True), key=lambda t: (t[0], t[1])):
            if "#" in a or "#" in b:
                continue
            w = ESCALERA_M if d.get("vinculo") == "escalera" else PASO_RECINTO_M
            self.red.add_edge(("r", a), ("r", b), w=w, vinculo=d.get("vinculo"))

    def _celdas(self, r) -> set:
        i0, j0 = round((r[0] - self.x0) / self.gr), round((r[1] - self.y0) / self.gr)
        return {(i, j) for i in range(i0, i0 + round(r[2] / self.gr)) for j in range(j0, j0 + round(r[3] / self.gr))}

    def _tipos(self, i: str) -> tuple:
        e = self.ctx.espacios.get(i)
        return e.tipos if e is not None else ()

    def _camino(self, a: str, b: str, permitido=None, solo_abiertos: bool = False):
        """(largo, camino) más corto de a a b, o (inf, None). `permitido(id)`: recintos que se pueden atravesar."""
        def peso(u, v, d):
            for n in (u, v):
                if n[0] == "r" and n[1] not in (a, b):
                    e = self.ctx.espacios.get(n[1])
                    if e is None or e.tipo == "garaje" or (permitido is not None and not permitido(n[1])):
                        return None
            if (solo_abiertos and u[0] == "r" and v[0] == "r" and d.get("vinculo") not in ("vano", "abierto", "escalera")
                    and not {u[1], v[1]} & {a, b}):
                return None      # entrar por puerta a un recinto ajeno es cruzarlo
            return d["w"]
        if ("r", a) not in self.red or ("r", b) not in self.red:
            return math.inf, None
        try:
            largo, camino = nx.single_source_dijkstra(self.red, ("r", a), ("r", b), weight=peso)
            return largo, camino
        except nx.NetworkXNoPath:
            return math.inf, None

    def _primero(self, *tipos):
        for t in tipos:
            for i, e in self.ctx.espacios.items():
                if t in e.tipos and ("r", i) in self.red:
                    return i
        return None

    def cruces(self) -> tuple[int, list]:
        """(número de recorridos que cruzan, detalle ['recorrido: causa'])."""
        detalle = []
        privados = {i for i, e in self.ctx.espacios.items() if e.zona == "privado"}
        sala = self._primero("sala", "great_room", "planta_abierta", "sala_familiar")
        cocina = self._primero("cocina")
        estar = self._primero("sala_familiar", "great_room", "planta_abierta", "sala")
        casos = []
        entrada = self._primero("entrada")
        if entrada and sala:
            casos.append(("visitas", entrada, sala, lambda i: any(t in FORMALES for t in self._tipos(i))
                          or self.ctx.espacios[i].zona == "circulacion", False, True))
        garaje = self._primero("garaje")
        if garaje and cocina:
            casos.append(("servicio", garaje, cocina, lambda i: any(t in SERVICIO_PASO for t in self._tipos(i))
                          or self.ctx.espacios[i].zona == "circulacion", False, True))
        destino = cocina or estar
        for d in sorted(i for i, e in self.ctx.espacios.items() if e.tipo in DORMITORIOS):
            if destino:
                casos.append((f"familia:{d}", d, destino, lambda i: self.ctx.espacios[i].zona in ("social", "circulacion"),
                              True, False))
        detalle += self.cruces_06()
        for nombre, a, b, permitido, solo_abiertos, puertas in casos:
            libre, _ = self._camino(a, b, lambda i: self.ctx.espacios[i].zona != "privado")   # nadie cruza lo privado
            largo, camino = self._camino(a, b, permitido, solo_abiertos)
            if camino is None:
                detalle.append(f"{nombre}: sin camino permitido")
            elif largo > RODEO[0] * libre + RODEO[1] + 1e-9:
                detalle.append(f"{nombre}: rodeo de {largo:.1f} m contra {libre:.1f} m")
            elif puertas:
                pisadas = {n for n in camino if n[0] == "c"}
                cerca = pisadas | {("c", n[1], (n[2][0] + dx, n[2][1] + dy)) for n in pisadas
                                   for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1))}
                invadidos = sorted(r for r in privados - {a, b} if self.contacto.get(r) and self.contacto[r] <= cerca)
                if invadidos:
                    detalle.append(f"{nombre}: pasa por la puerta de {', '.join(invadidos)}")
        return len(detalle), detalle

    def cruces_06(self) -> list:
        """Los recorridos del m6 (`recorridos` de aberturas.yaml, salvo los que van a una puerta exterior) sobre el grafo
        de comunicación: el camino más corto que rodea lo que el recorrido debe evitar; cruza si aun así pasa por un
        recinto de `evitar`. La circulación es un solo espacio (regla `circulacion`) y no cuesta; un satélite de una
        abertura no es de paso. Detalle 'recorrido: cruza a, b'."""
        reglas = self.ctx.config.acceso
        if reglas is None:
            return []
        tipo = {i: e.tipo for i, e in self.ctx.espacios.items() if i in self.g}
        detalle = []
        for nombre, r in reglas["recorridos"].items():
            if "hacia" not in r:
                continue
            destinos = sorted((i for i in tipo if tipo[i] in r["hacia"]), key=lambda i: (r["hacia"].index(tipo[i]), i))
            if "desde_tipos" in r:
                casos = [(o, [d for d in destinos if d != o], True)
                         for o in sorted(i for i in tipo if tipo[i] in r["desde_tipos"])]
            else:
                inicio = next((i for clase in r.get("desde", ()) for i in sorted(tipo)
                               if tipo[i] == RECINTO_DE_PUERTA.get(clase)), None)
                casos = [(inicio, [d], False) for d in destinos] if inicio else []
            for origen, metas, cercano in casos:
                cruza = self._cruza(origen, [m for m in metas if m != origen], r["evitar"], reglas["una_abertura"],
                                    tipo, cercano)
                if cruza:
                    destino = "" if cercano else f" -> {metas[0]}"
                    detalle.append(f"{nombre} ({origen}{destino}): cruza {', '.join(cruza)}")
        return detalle

    def _cruza(self, origen: str, metas: list, evitar, hojas, tipo: dict, cercano: bool) -> list:
        if not metas:
            return []

        def costo(n):
            if n == origen or n in metas or n not in tipo:
                return 0.0        # el origen, los destinos y la circulación
            if tipo[n] in hojas:
                return None
            return RODEO_06 if tipo[n] in evitar else 1.0

        def peso(u, v, _):
            cu, cv = costo(u), costo(v)
            return None if cu is None or cv is None else (cu + cv) / 2 + 1e-3

        try:
            dist, caminos = nx.single_source_dijkstra(self.g, origen, weight=peso)
        except nx.NodeNotFound:
            return []
        llegan = [m for m in metas if m in dist]
        if not llegan:
            return []           # sin camino: lo dicen `conexion` y el m6 (sin_recorrido)
        fin = min(llegan, key=lambda m: (dist[m], m)) if cercano else llegan[0]
        return sorted({n for n in caminos[fin][1:-1] if n in tipo and tipo[n] in evitar})

    def puertas_privadas_m(self) -> float | None:
        """Criterio 1: por baño compartido (bano con directa a dormitorios), la menor distancia máxima por la
        circulación entre una celda de puerta del baño y la de cada uno de sus dormitorios; la peor de la planta.
        None si no hay baño compartido; inf si alguno no abre a la circulación."""
        sub = self.red.subgraph([n for n in self.red if n[0] == "c"])
        peor = None
        for b, e in sorted(self.ctx.espacios.items()):
            if e.tipo != "bano":
                continue
            dorms = [d for d, x in self.ctx.espacios.items() if x.tipo in ("dorm", "dorm_huespedes")
                     and self.ctx.rel(b, d) == "directa"]
            if not dorms:
                continue
            if not self.contacto.get(b) or any(not self.contacto.get(d) for d in dorms):
                peor = math.inf
                continue
            mejor = math.inf
            for c in sorted(self.contacto[b]):
                dist = nx.single_source_dijkstra_path_length(sub, c, weight="w")
                mejor = min(mejor, max(min((dist.get(x, math.inf) for x in self.contacto[d]), default=math.inf)
                                       for d in dorms))
            peor = mejor if peor is None else max(peor, mejor)
        return peor
