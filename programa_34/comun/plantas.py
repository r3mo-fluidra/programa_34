"""05_plantas.yaml (`plantas@2`): validación de lo que leen los módulos 6 y 7, y lectura normalizada de los pisos.

El módulo 5 lo escribe ya validado; aquí se revisa la forma, para que un 05 editado o corrupto termine en
ErrorValidacion (código 2) y no en una excepción de Python.
"""
from __future__ import annotations

import math

from programa_34.comun import esquemas
from programa_34.comun.errores import Colector
from programa_34.comun.validacion import es_entero, es_numero, es_texto, validar_esquema

VINCULOS = (None, "puerta", "vano", "abierto")


def rect(r) -> bool:
    return (isinstance(r, list) and len(r) == 4 and all(es_numero(v) and math.isfinite(v) for v in r)
            and r[2] > 0 and r[3] > 0)


def numero_piso(k):
    """La clave de un piso como entero (acepta "1"); None si no es un entero >= 1."""
    if isinstance(k, str) and k.isdigit():
        k = int(k)
    return k if es_entero(k) and k >= 1 else None


def pisos(planta: dict) -> dict:
    """{número de piso (int): piso} de una planta ya validada."""
    return {numero_piso(k): q for k, q in planta["pisos"].items()}


def sobrante(piso: dict) -> list:
    return (piso.get("sobrante") or {}).get("rects_m") or []


def _piso(c: Colector, rp: str, q) -> None:
    if not (isinstance(q, dict) and rect(q.get("huella_m")) and isinstance(q.get("recintos"), list)
            and isinstance(q.get("circulacion"), dict)):
        c.falla(rp, "{huella_m, recintos, circulacion}", q)
        return
    for j, x in enumerate(q["recintos"]):
        if not (isinstance(x, dict) and es_texto(x.get("id")) and es_texto(x.get("tipo")) and rect(x.get("rect_m"))):
            c.falla(f"{rp}.recintos[{j}]", "{id, tipo, rect_m: [x, y, ancho, alto]}", x)
    circ = q["circulacion"]
    if not (es_texto(circ.get("id")) and isinstance(circ.get("rects_m"), list) and all(rect(t) for t in circ["rects_m"])):
        c.falla(f"{rp}.circulacion", "{id, rects_m}", circ)
    s = q.get("sobrante")
    if not (s is None or (isinstance(s, dict) and isinstance(s.get("rects_m") or [], list)
                          and all(rect(t) for t in s.get("rects_m") or []))):
        c.falla(f"{rp}.sobrante", "{rects_m: [[x, y, ancho, alto], ...]}", s)
    v = q.get("vacios_m")
    if not (v is None or (isinstance(v, list) and all(rect(t) for t in v))):
        c.falla(f"{rp}.vacios_m", "rectángulos [x, y, ancho, alto]", v)


def validar_plantas(d, archivo: str) -> list:
    c = Colector(archivo)
    if not isinstance(d, dict):
        c.falla("(raíz)", "un mapa YAML")
        return c.fallas
    validar_esquema(c, d, esquemas.PLANTAS, modulo=5)
    if not es_texto(d.get("perfil")):
        c.falla("perfil", "texto", d.get("perfil"))
    sin = d.get("sin_planta", [])
    if not (isinstance(sin or [], list) and all(isinstance(s, dict) for s in sin or [])):
        c.falla("sin_planta", "lista de {variante, ...}", sin)
    plantas = d.get("plantas")
    if not isinstance(plantas, list):
        c.falla("plantas", "lista", plantas)
        return c.fallas
    for i, p in enumerate(plantas):
        r = f"plantas[{i}]"
        if not (isinstance(p, dict) and es_texto(p.get("id")) and isinstance(p.get("pisos"), dict) and p["pisos"]
                and isinstance(p.get("adyacencias"), list)):
            c.falla(r, "{id, pisos (no vacío), adyacencias}", p if not isinstance(p, dict) else sorted(map(str, p)))
            continue
        numeros, ids = [], []
        for k, q in p["pisos"].items():
            if numero_piso(k) is None:
                c.falla(f"{r}.pisos.{k}", "clave entera >= 1 (número de piso)", k)
                continue
            numeros.append(numero_piso(k))
            _piso(c, f"{r}.pisos.{k}", q)
            if isinstance(q, dict):
                ids += [x.get("id") for x in q.get("recintos") or [] if isinstance(x, dict)]
                if isinstance(q.get("circulacion"), dict):
                    ids.append(q["circulacion"].get("id"))
        if len(set(numeros)) != len(numeros):
            c.falla(f"{r}.pisos", "un número por piso (1 y \"1\" son el mismo)", sorted(map(str, p["pisos"])))
        repetidos = sorted({i for i in ids if ids.count(i) > 1 and es_texto(i)})
        if repetidos:
            c.falla(f"{r}.pisos", "ids de recintos y circulaciones únicos en la planta", repetidos)
        conocidos = set(ids)
        for j, a in enumerate(p["adyacencias"]):
            if not (isinstance(a, list) and len(a) == 4 and es_texto(a[0]) and es_texto(a[1]) and a[3] in VINCULOS):
                c.falla(f"{r}.adyacencias[{j}]", "[a, b, largo_m, puerta|vano|abierto|null]", a)
            elif not {a[0], a[1]} <= conocidos:
                c.falla(f"{r}.adyacencias[{j}]", "ids de recintos o circulaciones de la planta",
                        sorted({a[0], a[1]} - conocidos))
        for k in ("evaluacion", "medido"):
            if not isinstance(p.get(k, {}), dict):
                c.falla(f"{r}.{k}", "mapa", p.get(k))
    return c.fallas
