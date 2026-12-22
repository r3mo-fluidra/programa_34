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


# p1-max tiene planta desde reserva_huella_pct 4 % en factores.yaml (antes el 03 llenaba 208,9 de los 209 m²).
# Plan m4/m5, paso A: la única planta de p1-max (v2) dejaba dorm_2 sin baño; con la regla `bano` no queda ninguna
# hasta la fase C (el m4 no publica programas que no caben). Se marca como fallo esperado para que avise al volver.
PROGRAMAS_CON_PLANTA = ["familia_tipo-p2-max", "familia_tipo-p2-opt", "familia_tipo-p2-min", "familia_tipo-p1-min",
                        pytest.param("familia_tipo-p1-max", marks=pytest.mark.xfail(
                            strict=True, reason="p1-max sin planta válida hasta la fase C del plan de m4/m5"))]


@pytest.mark.parametrize("programa", PROGRAMAS_CON_PLANTA)
def test_m5_1_cada_programa_tiene_al_menos_una_planta(corrida, programa):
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


def test_cobertura_de_la_huella(corrida):
    """Recintos, circulación y sobrante cubren la huella de cada piso, sin solapes (crítica de código del plan de la
    etapa 3: los bolsillos, el recorte del pasillo, los anexos y los vacíos no pueden dejar huecos sin dueño)."""
    for p in _plantas(corrida)["plantas"]:
        for piso, q in p["pisos"].items():
            h = q["huella_m"]
            rects = [r["rect_m"] for r in q["recintos"]] + q["circulacion"]["rects_m"] + q["sobrante"]["rects_m"]
            rects += [a["rect_m"] for r in q["recintos"] for a in r.get("anexos", [])] + q.get("vacios_m", [])
            assert abs(h[2] * h[3] - sum(r[2] * r[3] for r in rects)) < 1e-6, (p["id"], piso)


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


def test_escalera_con_vinculo_solo_en_el_lado_del_descanso(corrida):
    """Decisión (d): el muro de la escalera con vínculo (circulación o recinto) es su lado corto, el del descanso; el
    lado largo puede tocar la circulación, pero en una fila sin vínculo."""
    for p in _plantas(corrida)["plantas"]:
        for q in p["pisos"].values():
            for r in q["recintos"]:
                if r["tipo"] == "escalera":
                    con_vinculo = sum(m for a, b, m, v in p["adyacencias"] if r["id"] in (a, b) and v is not None)
                    assert abs(con_vinculo - min(r["rect_m"][2:])) < 1e-6, (p["id"], r["id"])


def test_entrada_y_garaje_en_la_fila_de_la_via(corrida):
    """fachada_04: lo que el 04 puso a la vía va primero en su franja (y = borde de la vía de la huella)."""
    for p in _plantas(corrida)["plantas"]:
        bajo = p["pisos"][min(p["pisos"])]
        for r in bajo["recintos"]:
            if r["tipo"] in ("entrada", "garaje"):
                assert abs(r["rect_m"][1] - bajo["huella_m"][1]) < 1e-6, (p["id"], r["id"])
