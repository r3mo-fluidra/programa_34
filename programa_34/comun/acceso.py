"""Criterios de acceso que comparten el módulo 5 (al generar) y el módulo 6 (al abrir puertas): así el 05 no aprueba
una planta que el 06 declara partida o sin baño.

- `partes`: en cuántas piezas quedan unos rectángulos (la circulación de un piso) si solo se pasa por bordes
  compartidos de al menos `paso_min` (CRC R318.6: 36 in).
- `sin_bano`: los dormitorios que no llegan a un baño completo sin cruzar los recintos de `no_cruzar`.
- `reglas_acceso`: lo que el m5 lee de `aberturas.yaml` (paso mínimo, satélites de una abertura, baño de dormitorio),
  validado.

Sin I/O. Los rectángulos son (x, y, ancho, largo) en metros.
"""
from __future__ import annotations

import networkx as nx

from programa_34.comun.errores import Colector

EPS = 1e-3      # 1 mm, como la geometría de m5 y m6


def borde_compartido(a, b) -> float:
    """Largo del borde que comparten dos rectángulos que se tocan (0 si no se tocan o solo por una esquina)."""
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    if abs(ax + aw - bx) < EPS or abs(bx + bw - ax) < EPS:
        return max(0.0, min(ay + ah, by + bh) - max(ay, by))
    if abs(ay + ah - by) < EPS or abs(by + bh - ay) < EPS:
        return max(0.0, min(ax + aw, bx + bw) - max(ax, bx))
    return 0.0


def partes(rects: list, paso_min: float) -> int:
    """Cuántas partes forman los rectángulos si solo se pasa por bordes compartidos de al menos `paso_min`."""
    g = nx.Graph()
    g.add_nodes_from(range(len(rects)))
    g.add_edges_from((i, j) for i in range(len(rects)) for j in range(i + 1, len(rects))
                     if borde_compartido(rects[i], rects[j]) >= paso_min - EPS)
    return nx.number_connected_components(g)


def sin_bano(g: nx.Graph, tipo_de: dict, regla: dict, hojas=frozenset()) -> list:
    """Nodos de `g` cuyo tipo está en `regla.dormitorios` y que no llegan a uno de `regla.banos` sin pasar por un
    recinto de `regla.no_cruzar` (aparte de sí mismos). Los tipos de `hojas` (satélites de una sola abertura) se
    alcanzan pero no se atraviesan. Los nodos sin tipo (circulación, exterior) se atraviesan."""
    sin = []
    for d in sorted(n for n in g.nodes if tipo_de.get(n) in regla["dormitorios"]):
        visto, pila, llega = {d}, [d], False
        while pila and not llega:
            for v in g.neighbors(pila.pop()):
                if v in visto:
                    continue
                visto.add(v)
                t = tipo_de.get(v)
                if t in regla["banos"]:
                    llega = True
                    break
                if t not in regla["no_cruzar"] and t not in hojas:
                    pila.append(v)
        if not llega:
            sin.append(d)
    return sin


def reglas_acceso(d, archivo: str) -> tuple[dict | None, list]:
    """({paso_min_m, una_abertura, bano_de_dormitorio, bano_de_habitable, recorridos}, fallas) de `aberturas.yaml`, solo lo que usa el
    m5 (el m6 valida el archivo entero, también los tipos de `recorridos`). Las
    listas se revisan contra las claves de `espacios` (incluye los fusionados), como en el m6."""
    c = Colector(archivo)
    if not isinstance(d, dict):
        c.falla("(raíz)", "un mapa (datos_aberturas@1)", type(d).__name__)
        return None, c.fallas
    paso = (d.get("general") or {}).get("paso_min_m") if isinstance(d.get("general"), dict) else None
    if not (isinstance(paso, (int, float)) and not isinstance(paso, bool) and 0.3 <= paso <= 1.5):
        c.falla("general.paso_min_m", "número entre 0,3 y 1,5", paso)
    defecto = d.get("por_defecto") if isinstance(d.get("por_defecto"), dict) else {}
    espacios = d.get("espacios") if isinstance(d.get("espacios"), dict) else {}
    if not espacios:
        c.falla("espacios", "mapa {tipo: {...}}", d.get("espacios"))
    una = set()
    for t, v in espacios.items():
        valor = (v or {}).get("una_abertura", defecto.get("una_abertura", False)) if isinstance(v, dict) else None
        if not isinstance(valor, bool):
            c.falla(f"espacios.{t}.una_abertura", "true o false", valor)
        elif valor:
            una.add(t)
    claves = ("dormitorios", "banos", "no_cruzar")
    banos = {}
    for nombre in ("bano_de_dormitorio", "bano_de_habitable"):     # bano_de_habitable es opcional
        regla = d.get(nombre)
        if regla is None and nombre == "bano_de_habitable":
            continue
        if not (isinstance(regla, dict) and all(isinstance(regla.get(k), list) for k in claves)):
            c.falla(nombre, "{dormitorios, banos, no_cruzar}: listas de tipos", regla)
            continue
        for k in claves:
            for t in regla[k]:
                if t not in espacios:
                    c.falla(f"{nombre}.{k}", f"tipos de espacios ({t} no lo es)", t)
        banos[nombre] = {k: frozenset(regla[k]) for k in claves}
    recorridos = {}
    for nombre, r in (d.get("recorridos") or {}).items() if isinstance(d.get("recorridos"), dict) else ():
        listas = ("desde", "desde_tipos", "hacia", "hacia_salidas", "evitar")
        if not (isinstance(r, dict) and all(isinstance(r.get(k), list) for k in listas if k in r)
                and isinstance(r.get("evitar"), list)):
            c.falla(f"recorridos.{nombre}", "{desde | desde_tipos, hacia | hacia_salidas, evitar}: listas", r)
            continue
        recorridos[nombre] = {k: tuple(r[k]) for k in listas if k in r}
    if c.fallas:
        return None, c.fallas
    return {"paso_min_m": float(paso), "una_abertura": frozenset(una),
            "bano_de_dormitorio": banos["bano_de_dormitorio"], "bano_de_habitable": banos.get("bano_de_habitable"),
            "recorridos": recorridos}, []
