"""Asignación de plantas con el ejemplo."""
import pytest

from programa_34.m3_programa import capacidad, espacios, plantas
from tests.m3_programa.conftest import construir


def _asignar(brief, envolvente, catalogo, factores, pisos, nivel="min"):
    cat, br, env, fac = construir(brief, envolvente, catalogo, factores)
    sel = espacios.armar(cat, br, pisos)
    tipos = dict(sel.nucleo)
    for t in espacios.elegibles(cat, sel, nivel):
        tipos[t] = sel.opcionales[t]
    pz = espacios.piezas(cat, br, tipos, nivel)
    f = capacidad.factor_util(fac, pisos)
    huella = {i: capacidad.huella_piso_m2(env, i) for i in range(1, pisos + 1)}
    return cat, plantas.asignar(cat, pz, pisos, huella, f)


def test_dos_pisos(brief, envolvente, catalogo, factores):
    cat, a = _asignar(brief, envolvente, catalogo, factores, 2)
    assert a.ok, a.motivo
    assert a.piso_de["lavanderia"] == a.piso_de["mudroom"] == 1   # [mudroom, lavanderia] es directa
    assert a.piso_de["cuarto_maquinas"] == 1     # junto al garaje
    assert a.piso_de["bano_principal"] == a.piso_de["dorm_principal"] == 2
    assert a.piso_de["escalera"] == (1, 2)
    assert a.no_util_m2 == {1: 41.0, 2: 0.0}                      # E2-D7: 2 × 20,5 m² (era 36)
    assert a.util_m2[1] + a.util_m2[2] == pytest.approx(112.2)    # vestier 4,0 (V2, 2026-12-24); banda min con 2 pisos (E2-D7: sin despensa)


def test_vestier_con_dorm_principal(brief, envolvente, catalogo, factores):
    _, a = _asignar(brief, envolvente, catalogo, factores, 2, "opt")
    assert a.ok
    assert a.piso_de["vestier"] == a.piso_de["bano_principal"] == a.piso_de["dorm_principal"] == 2


def test_movilidad_reducida_baja_dorm_principal(brief, envolvente, catalogo, factores):
    brief["briefs"][0]["campos"]["movilidad_reducida"] = 1
    _, a = _asignar(brief, envolvente, catalogo, factores, 2, "opt")
    assert a.ok
    assert a.piso_de["dorm_principal"] == a.piso_de["bano_principal"] == a.piso_de["vestier"] == 1


def test_alta_baja_si_no_cabe(brief, envolvente, catalogo, factores):
    envolvente["poligonos_por_piso_m"][2] = [[0, 0], [5, 0], [5, 5], [0, 5]]   # 25 m² arriba
    _, a = _asignar(brief, envolvente, catalogo, factores, 2)
    assert a.ok, a.motivo
    # 25 m² × 0.795 − 5.5 de escalera = 14.4 libres arriba: los dorm (20 m²) bajan, y el
    # dorm principal también, porque se revisa junto con su baño (13 + 5 = 18 m²)
    assert a.piso_de["dorm"] == 1
    assert a.piso_de["dorm_principal"] == a.piso_de["bano_principal"] == 1
    assert a.piso_de["bano"] == 2


def test_un_piso_todo_en_el_piso_1(brief, envolvente, catalogo, factores):
    _, a = _asignar(brief, envolvente, catalogo, factores, 1)
    assert a.ok
    assert set(a.piso_de.values()) == {1}


def test_no_cabe_da_motivo_plantas(brief, envolvente, catalogo, factores):
    envolvente["huella_max_m2"] = 50.0
    _, a = _asignar(brief, envolvente, catalogo, factores, 2)
    assert not a.ok
    assert a.motivo.startswith("plantas:")
