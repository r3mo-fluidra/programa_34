"""Una prueba por regla dura (diseño §5): se rompe a propósito una planta válida del ejemplo."""
import copy

import pytest

from programa_34.m5_distribucion.modelos import Contexto, Espacio
from programa_34.m5_distribucion.reglas import _reglas_recinto, validar_planta


@pytest.fixture
def base(corrida, ejemplo):
    p = next(x for x in corrida[1].plantas["plantas"] if len(x["pisos"]) == 2)
    ctx = ejemplo["contexto"](p["variante"])
    assert validar_planta(p, ctx, ejemplo["poligonos"], ejemplo["envolvente"]) == []
    return copy.deepcopy(p), ctx, ejemplo


def _claves(p, ctx, ej, limites=None):
    return {k for k, _ in validar_planta(p, ctx, ej["poligonos"], limites if limites is not None else ej["envolvente"])}


def _recinto(p, tipo):
    return next(r for q in p["pisos"].values() for r in q["recintos"] if r["tipo"] == tipo)


def test_dentro(base):
    p, ctx, ej = base
    _recinto(p, "garaje")["rect_m"][0] += 100
    assert "dentro" in _claves(p, ctx, ej)


def test_solape(base):
    p, ctx, ej = base
    recintos = p["pisos"][1]["recintos"]
    recintos[1]["rect_m"] = list(recintos[0]["rect_m"])
    assert "solape" in _claves(p, ctx, ej)


def test_conexion_sin_pasillo(base):
    p, ctx, ej = base
    for q in p["pisos"].values():
        q["circulacion"]["rects_m"] = []
    assert "conexion" in _claves(p, ctx, ej)


def test_area(base):
    p, ctx, ej = base
    _recinto(p, "garaje")["rect_m"][2] /= 2
    assert "area" in _claves(p, ctx, ej)


def test_completa(base):
    p, ctx, ej = base
    p["pisos"][1]["recintos"].pop()
    assert "completa" in _claves(p, ctx, ej)


def test_escalera_misma_posicion(base):
    p, ctx, ej = base
    _recinto_id = next(r for r in p["pisos"][2]["recintos"] if r["tipo"] == "escalera")
    _recinto_id["rect_m"][1] += 0.6
    assert "escalera" in _claves(p, ctx, ej)


def test_envolvente(base):
    p, ctx, ej = base
    assert "envolvente" in _claves(p, ctx, ej, {"huella_max_m2": 10.0, "area_construible_m2": 10.0, "pisos_max": 1})


def _ctx_simple(config, **espacios) -> Contexto:
    return Contexto("prueba", espacios, {}, [], {}, [], config)


def test_lado_min_proporcion_y_fachada(ejemplo):
    e = Espacio("dorm_1", "dorm", "privado", 12.0, 1, None, 3.0, "propio", ("dorm",))
    ctx = _ctx_simple(ejemplo["config"], dorm_1=e)
    huella = (0.0, 0.0, 12.0, 12.0)
    assert {k for k, _ in _reglas_recinto(ctx, e, (0.0, 0.0, 2.4, 5.0), huella)} == {"lado_min", "proporcion"}
    assert {k for k, _ in _reglas_recinto(ctx, e, (3.0, 3.0, 3.0, 4.0), huella)} == {"fachada"}
    assert _reglas_recinto(ctx, e, (0.0, 0.0, 3.0, 4.0), huella) == []


def _planta_pasillo(dorm2_toca_pasillo: bool) -> dict:
    """Pasillo vertical en x=0; entrada, dorm_1, bano_1 y dorm_2 a su derecha."""
    dorm2 = [1.2, 9.0, 3.0, 3.0] if dorm2_toca_pasillo else [4.2, 3.0, 3.0, 3.0]
    recintos = [
        {"id": "entrada_1", "tipo": "entrada", "rect_m": [1.2, 0.0, 3.0, 3.0]},
        {"id": "dorm_1", "tipo": "dorm", "rect_m": [1.2, 3.0, 3.0, 3.0]},
        {"id": "bano_1", "tipo": "bano", "rect_m": [1.2, 6.0, 3.0, 3.0]},
        {"id": "dorm_2", "tipo": "dorm", "rect_m": dorm2},
    ]
    return {"pisos": {1: {"huella_m": [0.0, 0.0, 7.2, 12.0], "recintos": recintos,
                          "circulacion": {"id": "circulacion_p1", "area_m2": 14.4, "rects_m": [[0.0, 0.0, 1.2, 12.0]]}}}}


def test_conexion_dormitorio_nunca_es_de_paso(ejemplo):
    """D-M5-5: dorm_2 solo alcanzable por dorm_1 -> bano_1 (jack and jill) es una falla; junto al pasillo, no."""
    E = Espacio
    esp = {"entrada_1": E("entrada_1", "entrada", "social", 9.0, 1, None, 1.5, "atravesable", ("entrada",)),
           "dorm_1": E("dorm_1", "dorm", "privado", 9.0, 1, None, 3.0, "propio", ("dorm",)),
           "bano_1": E("bano_1", "bano", "privado", 9.0, 1, None, 1.5, "propio", ("bano",)),
           "dorm_2": E("dorm_2", "dorm", "privado", 9.0, 1, None, 3.0, "propio", ("dorm",))}
    rel = {frozenset(("dorm_1", "bano_1")): "directa", frozenset(("dorm_2", "bano_1")): "directa"}
    ctx = Contexto("prueba", esp, rel, [], {}, [], ejemplo["config"])
    pol = {1: (0.0, 0.0, 20.0, 20.0)}
    mal = [t for k, t in validar_planta(_planta_pasillo(False), ctx, pol) if k == "conexion"]
    assert mal and "dorm_2" in mal[0]
    assert not [k for k, _ in validar_planta(_planta_pasillo(True), ctx, pol) if k == "conexion"]
