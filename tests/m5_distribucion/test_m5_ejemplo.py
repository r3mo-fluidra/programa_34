"""Criterios M5 sobre el ejemplo (familia_tipo en el lote de 12,2 × 19,8 m edificables)."""
import copy

import pytest

from programa_34.m5_distribucion.metricas import evaluar
from programa_34.m5_distribucion.reglas import validar_planta

from conftest import RAIZ, leer


def _plantas(corrida):
    return corrida[1].plantas


def test_m5_1_la_familia_tipo_tiene_plantas(corrida):
    """PDF: al menos una planta sin solapes, dentro del polígono y con todos los recintos conectados."""
    plantas = _plantas(corrida)
    assert plantas["resumen"]["plantas"] >= 1
    assert plantas["resumen"]["variantes"] == len(leer("variantes")["variantes"])


PROGRAMAS_CON_PLANTA = ["familia_tipo-p2-max", "familia_tipo-p2-opt", "familia_tipo-p1-min"]
# Sin planta en la v1 (se reportan en sin_planta): p1-max no cabe en huella_max_m2 = 209 (recintos ~190 m² +
# pasillo ~20 m²); p2-min pasa la construida del 04 + 25 % (escalera en U y pasillo en dos pisos chicos).
PROGRAMAS_SIN_PLANTA = ["familia_tipo-p1-max", "familia_tipo-p2-min"]


@pytest.mark.parametrize("programa", PROGRAMAS_CON_PLANTA)
def test_m5_1_cada_programa_tiene_al_menos_una_planta(corrida, programa):
    assert any(p["variante"].startswith(programa + "-") for p in _plantas(corrida)["plantas"])


@pytest.mark.xfail(reason="v1: ver PROGRAMAS_SIN_PLANTA", strict=True)
@pytest.mark.parametrize("programa", PROGRAMAS_SIN_PLANTA)
def test_m5_1_programas_aun_sin_planta(corrida, programa):
    assert any(p["variante"].startswith(programa + "-") for p in _plantas(corrida)["plantas"])


def test_m5_2_a_6_toda_planta_cumple_las_reglas(corrida, ejemplo):
    for p in _plantas(corrida)["plantas"]:
        ctx = ejemplo["contexto"](p["variante"])
        assert validar_planta(p, ctx, ejemplo["poligonos"], ejemplo["envolvente"]) == [], p["id"]


def test_m5_7_medido_se_puede_recalcular(corrida, ejemplo):
    for p in _plantas(corrida)["plantas"]:
        ctx = ejemplo["contexto"](p["variante"])
        evaluacion, medido, ady = evaluar(copy.deepcopy(p), ctx)
        assert (evaluacion, medido, ady) == (p["evaluacion"], p["medido"], p["adyacencias"]), p["id"]


def test_m5_7_medidas_razonables(corrida):
    for p in _plantas(corrida)["plantas"]:
        m = p["medido"]
        assert 0 < m["muros_pct"] < 30 and 0 < m["circulacion_pct"] < 60 and m["sobrante_pct"] < 10, p["id"]
        assert 0 <= m["relaciones_directas_cumplidas_pct"] <= 100


def test_m5_10_igual_al_05_del_repo_byte_a_byte(corrida):
    almacen, r = corrida
    assert almacen.archivos[r.destino] == (RAIZ / r.destino).read_bytes()


def test_sin_planta_dice_por_que(corrida):
    for s in _plantas(corrida)["sin_planta"]:
        assert s["intentos"] > 0 and s["fallas"], s


def test_escalera_en_la_misma_posicion(corrida):
    for p in _plantas(corrida)["plantas"]:
        rects = {r["id"]: r["rect_m"] for q in p["pisos"].values() for r in q["recintos"] if r["tipo"] == "escalera"}
        assert len({tuple(v) for v in rects.values()}) <= 1, p["id"]
