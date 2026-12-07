"""Recalibración de factores (crítica 4): mueve el factor 20 % hacia lo medido."""
import copy

import pytest

from programa_34.m3_programa.recalibrar import recalibrar
from programa_34.m3_programa.validacion import validar_factores


def test_recalibrar(factores):
    original = copy.deepcopy(factores)
    medidas = [{"pisos": 2, "muros_pct": 10.0, "circulacion_pct": 14.0},
               {"pisos": 2, "muros_pct": 9.0, "circulacion_pct": 12.0}]
    nuevo = recalibrar(factores, medidas, "2026-12-07")
    assert factores == original                      # pura: no toca la entrada
    alfa = factores["recalibracion"]["alfa"]
    f2 = nuevo["factores"][2]
    # medido = promedio de las plantas: muros 9,5; circulación 13,0
    assert f2["muros_pct"] == pytest.approx((1 - alfa) * 8.5 + alfa * 9.5)
    assert f2["circulacion_pct"] == pytest.approx((1 - alfa) * 12.0 + alfa * 13.0)
    assert f2["fuente"] == "recalibrado"
    assert nuevo["factores"][1] == original["factores"][1]   # sin medidas, sin cambio
    assert nuevo["historial"] == [
        {"fecha": "2026-12-07", "pisos": 2, "campo": "muros_pct", "antes": 8.5, "medido": 9.5,
         "despues": 8.7, "plantas_usadas": 2},
        {"fecha": "2026-12-07", "pisos": 2, "campo": "circulacion_pct", "antes": 12.0, "medido": 13.0,
         "despues": 12.2, "plantas_usadas": 2},
    ]
    assert validar_factores(nuevo, "factores.yaml") == []
    assert recalibrar(factores, medidas, "2026-12-07") == nuevo   # determinista


def test_recalibrar_sin_cambios_no_agrega_historial(factores):
    medidas = [{"pisos": 1, "muros_pct": 8.0, "circulacion_pct": 10.0}]
    nuevo = recalibrar(factores, medidas, "2026-12-07")
    assert nuevo["historial"] == []
    assert nuevo["factores"][1]["fuente"] == factores["factores"][1]["fuente"]
