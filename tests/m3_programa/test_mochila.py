"""Selección de opcionales (crítica 5)."""
import pytest

from programa_34.m3_programa import capacidad, espacios, mochila, modelos, motor
from tests.m3_programa.conftest import construir


def _caso(brief, envolvente, catalogo, factores, pisos, nivel):
    cat, br, env, fac = construir(brief, envolvente, catalogo, factores)
    sel = espacios.armar(cat, br, pisos)
    cands = espacios.dependencias_cumplibles(cat, set(sel.nucleo), espacios.elegibles(cat, sel, nivel))
    f = capacidad.factor_util(fac, pisos)
    huella = {i: capacidad.huella_piso_m2(env, i) for i in range(1, pisos + 1)}
    tope = capacidad.tope_util_lote_m2(env, f, 0.0)
    fac_fn = motor.verificador(cat, br, pisos, nivel, huella, f, lambda _: tope)
    return cat, sel, {t: sel.opcionales[t] for t in cands}, fac_fn


@pytest.mark.parametrize("pisos,nivel,esperados", [
    (1, "opt", {"sala_familiar", "vestier", "medio_bano"}),
    (1, "max", {"sala_familiar", "vestier", "medio_bano", "despensa", "closet_abrigos", "closet_blancos"}),
    (2, "opt", {"sala_familiar", "vestier"}),
    (2, "max", {"sala_familiar", "vestier", "loft", "despensa", "closet_abrigos", "closet_blancos"}),
])
def test_completa_y_haz_coinciden_en_el_ejemplo(brief, envolvente, catalogo, factores, pisos, nivel, esperados):
    cat, sel, cands, fac_fn = _caso(brief, envolvente, catalogo, factores, pisos, nivel)
    completa = mochila.seleccionar(cat, sel.nucleo, cands, fac_fn, metodo="completa")
    haz = mochila.seleccionar(cat, sel.nucleo, cands, fac_fn, metodo="haz")
    assert completa.metodo == "completa"   # pocos opcionales: es el método por defecto
    assert mochila.seleccionar(cat, sel.nucleo, cands, fac_fn).metodo == "completa"
    assert set(completa.elegidos) == esperados
    assert haz.elegidos == completa.elegidos
    assert haz.puntaje == pytest.approx(completa.puntaje)


def _catalogo_sintetico(ancho_haz):
    base = {"zona": "social", "lado_min_m": 1.0, "paso": "atravesable", "planta": "baja",
            "cantidad": 1, "requiere": [], "activa": True, "habitable": False, "computa_util": True}
    return modelos.catalogo_desde_dict({
        "perfil": "sintetico",
        "parametros": {"ancho_pasillo_m": 0.9, "umbral_prioridad": {"min": None, "opt": 1, "max": 1},
                       "ancho_haz": ancho_haz, "max_opcionales_completa": 0, "peso_afinidad": 0.5,
                       "valor_relacion": {"directa": 3, "indirecta": 1, "nula": 0, "negativa": -2}},
        "espacios": {
            "base": {**base, "area_m2": [10.0, 10.0, 10.0], "nucleo": True, "prioridad": 5},
            "grande": {**base, "area_m2": [8.0, 8.0, 8.0], "prioridad": 3},
            "chico_a": {**base, "area_m2": [4.0, 4.0, 4.0], "prioridad": 2},
            "chico_b": {**base, "area_m2": [4.0, 4.0, 4.0], "prioridad": 2},
        },
        "relaciones": [],
    })


def _sintetico(ancho_haz):
    cat = _catalogo_sintetico(ancho_haz)
    br = modelos.Brief(id="b", campos={}, forzar=(), excluir=(), tope_construida_m2=None)
    fac_fn = motor.verificador(cat, br, 1, "max", {1: 18.0}, 1.0, lambda _: 1000.0)   # caben 8 m² de opcionales
    cands = {"grande": 1, "chico_a": 1, "chico_b": 1}
    return cat, cands, fac_fn


def test_haz_vence_a_voraz():
    cat, cands, fac_fn = _sintetico(ancho_haz=1)
    voraz = mochila.seleccionar(cat, {"base": 1}, cands, fac_fn)
    assert voraz.metodo == "haz"                        # 3 candidatos > max_opcionales_completa (0)
    assert voraz.elegidos == ("grande",)                # el voraz toma el de 3 puntos y se llena
    cat5, _, _ = _sintetico(ancho_haz=5)
    haz = mochila.seleccionar(cat5, {"base": 1}, cands, fac_fn)
    assert haz.elegidos == ("chico_a", "chico_b")       # 2 + 2 = 4 puntos
    assert haz.puntaje - voraz.puntaje == pytest.approx(1)
    completa = mochila.seleccionar(cat5, {"base": 1}, cands, fac_fn, metodo="completa")
    assert completa.elegidos == haz.elegidos


def test_dependencias_respetadas(brief, envolvente, catalogo, factores):
    brief["briefs"][0]["excluir"] = ["cocina"]           # despensa requiere cocina
    cat, sel, cands, fac_fn = _caso(brief, envolvente, catalogo, factores, 1, "max")
    assert "despensa" not in cands
    r = mochila.seleccionar(cat, sel.nucleo, cands, fac_fn)
    assert "despensa" not in r.elegidos
