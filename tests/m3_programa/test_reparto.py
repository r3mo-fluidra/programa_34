"""Reparto del área sobrante (crítica 6)."""
import pytest

from programa_34.m3_programa import capacidad, espacios, mochila, motor, reparto
from tests.m3_programa.conftest import construir


def _repartir(brief, envolvente, catalogo, factores, pisos, nivel):
    cat, br, env, fac = construir(brief, envolvente, catalogo, factores)
    sel = espacios.armar(cat, br, pisos)
    cands = espacios.dependencias_cumplibles(cat, set(sel.nucleo), espacios.elegibles(cat, sel, nivel))
    f = capacidad.factor_util(fac, pisos)
    huella = capacidad.huellas_m2(env, pisos)
    tope = capacidad.tope_util_lote_m2(env, f, 0.0)
    r = mochila.seleccionar(cat, sel.nucleo, {t: sel.opcionales[t] for t in cands},
                            motor.verificador(cat, br, pisos, nivel, huella, f, lambda _: tope))
    tipos = dict(sel.nucleo)
    tipos.update({t: sel.opcionales[t] for t in r.elegidos})
    pz = espacios.piezas(cat, br, tipos, nivel)
    a = r.asignacion
    cap = {i: capacidad.capacidad_util_m2(huella[i], a.no_util_m2[i], f) for i in huella}
    rep = reparto.repartir(pz, a.piso_de, pisos, cap, [tope])
    return pz, cap, rep


def test_reparto_sobrante_un_piso_max(brief, envolvente, catalogo, factores):
    pz, cap, rep = _repartir(brief, envolvente, catalogo, factores, 1, "max")
    assert cap[1] == pytest.approx(132.02)
    # reparto puro con el garaje del nivel max (48 m²); el motor luego reintenta con el garaje en su mínimo
    assert rep.fraccion == pytest.approx(0.148, abs=0.001)
    assert rep.area_m2["sala"] == pytest.approx(15.8)
    assert rep.util_por_piso_m2[1] <= cap[1] + 1e-9
    assert cap[1] - rep.util_por_piso_m2[1] < 1.0        # sobra menos de 1 m²
    assert rep.util_por_piso_m2[1] == pytest.approx(132.0, abs=0.1)


@pytest.mark.parametrize("pisos,nivel", [(p, n) for p in (1, 2) for n in ("min", "opt", "max")])
def test_ningun_piso_pasa_su_capacidad(brief, envolvente, catalogo, factores, pisos, nivel):
    pz, cap, rep = _repartir(brief, envolvente, catalogo, factores, pisos, nivel)
    for i in cap:
        assert rep.util_por_piso_m2[i] <= cap[i] + 1e-9
    for t, p in pz.items():
        if p.computa_util and not p.en_todas:
            assert p.area_min_m2 - 1e-9 <= rep.area_m2[t] <= p.area_nivel_m2 + 1e-9
            assert round(rep.area_m2[t] * 10) == pytest.approx(rep.area_m2[t] * 10)   # múltiplo de 0,1


def test_escalera_fija_en_su_minimo(brief, envolvente, catalogo, factores):
    pz, _, rep = _repartir(brief, envolvente, catalogo, factores, 2, "max")
    todas = [t for t, p in pz.items() if p.en_todas]
    assert todas and all(rep.area_m2[t] == pz[t].area_min_m2 for t in todas)
    assert rep.fraccion == pytest.approx(1.0)        # 2 pisos máx: todo en su área máxima


def test_tope_total_recorta_todos_los_pisos(brief, envolvente, catalogo, factores):
    envolvente["area_construible_m2"] = 150.0        # tope útil 150 × 0.795 = 119.25
    pz, cap, rep = _repartir(brief, envolvente, catalogo, factores, 2, "max")
    assert sum(rep.util_por_piso_m2.values()) <= 150.0 * 0.795 + 1e-9
    assert rep.fraccion < 1.0
