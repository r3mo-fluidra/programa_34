"""Robustez de la validación del módulo 3: ningún valor de tipo inesperado hace caer el núcleo.

Se cambia una hoja (o la raíz) de una entrada por un valor raro y se corre el núcleo completo: debe
terminar bien o con ErrorValidacion (el CLI sale con 2), nunca con otra excepción (traceback, código 1).
La muestra es determinista; el recorrido completo (~28 000 casos con el módulo 4) tarda ~30 s.
"""
import copy
import random

import pytest

from programa_34.comun.errores import ErrorValidacion
from programa_34.m3_programa.motor import generar_programa
from tests.m3_programa.conftest import ARCHIVOS, _BRIEF, _CATALOGO, _ENVOLVENTE, _FACTORES

RAROS = [None, [1], {"a": 1}, "x", -1, 0, 1.5, True, ""]
ENTRADAS = {k: {"archivo": r, "sha256_12": "0" * 12} for k, r in ARCHIVOS.items()}
BASE = {"brief": _BRIEF, "envolvente": _ENVOLVENTE, "catalogo": _CATALOGO, "factores": _FACTORES}


def hojas(d, ruta=()):
    """Todas las rutas (tuplas de claves e índices) de un dict o lista anidados."""
    if isinstance(d, dict):
        for k, v in d.items():
            yield from hojas(v, ruta + (k,))
    elif isinstance(d, list):
        for i, v in enumerate(d):
            yield from hojas(v, ruta + (i,))
    if ruta:
        yield ruta


def poner(d, ruta, valor):
    for k in ruta[:-1]:
        d = d[k]
    d[ruta[-1]] = valor


def _correr(dd):
    try:
        generar_programa(dd["brief"], dd["envolvente"], dd["catalogo"], dd["factores"], "g", ENTRADAS)
    except ErrorValidacion:
        pass


def _casos(n=1500, semilla=0):
    todos = [(nombre, ruta, v) for nombre, d in BASE.items() for ruta in sorted(set(hojas(d)), key=str) for v in RAROS]
    return random.Random(semilla).sample(todos, n)


@pytest.mark.parametrize("nombre", list(BASE))
@pytest.mark.parametrize("valor", [None, [1], 3, "texto", {}])
def test_raiz_de_tipo_inesperado(nombre, valor):
    dd = copy.deepcopy(BASE)
    dd[nombre] = valor
    _correr(dd)


def test_hojas_de_tipo_inesperado():
    for nombre, ruta, valor in _casos():
        dd = copy.deepcopy(BASE)
        poner(dd[nombre], ruta, valor)
        try:
            _correr(dd)
        except Exception as e:  # noqa: BLE001 - se informa qué entrada lo provocó
            raise AssertionError(f"{nombre}{list(ruta)} = {valor!r}: {type(e).__name__}: {e}") from e
