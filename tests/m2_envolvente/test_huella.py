"""Huella de partida de la cabida (E1, usuario 2026-12-25): F, P, opciones, tipo de lote y forma, en lotes
sintéticos (el ejemplo no se toca; el lote bandera no se desarrolla)."""
import copy
import math
from pathlib import Path

import pytest

from programa_34.comun.errores import ErrorValidacion
from programa_34.comun.normativa import validar_normativa
from programa_34.comun.yaml_io import cargar
from programa_34.m1_sitio.sitio import analizar_sitio
from programa_34.m2_envolvente.envolvente import calcular_envolvente
from programa_34.m2_envolvente.huella import huella_partida

RAIZ = Path(__file__).resolve().parents[2]
_NORMATIVA = cargar((RAIZ / "datos/normativa/san_diego_rs_1_7.yaml").read_bytes())
_LOTE = cargar((RAIZ / "proyectos/ejemplo/insumos/lote.yaml").read_bytes())
RET = _NORMATIVA["retiros_m"]
RECT_15X30 = [[0, 0], [15, 0], [15, 30], [0, 30]]


def _huella(poligono=None, tipos=None, **normativa) -> dict:
    lote = copy.deepcopy(_LOTE)
    if poligono is not None:
        lote["poligono_m"] = poligono
    if tipos is not None:
        lote["tipos_lado"] = tipos
    n = copy.deepcopy(_NORMATIVA)
    n.update(normativa)
    sitio = analizar_sitio(lote, n, "x", {}, {"lote": "lote.yaml", "normativa": "n.yaml"})
    env = calcular_envolvente(sitio, n, "x", {}, {"sitio": "01.yaml", "normativa": "n.yaml"})
    return huella_partida(sitio, env, n["ancho_min_habitable_m"])


def _cul_de_sac() -> list:
    """Frente en arco cóncavo (55° en 4 tramos) y lote que se abre hacia el fondo."""
    arco = [[round(7.5 + 10 * math.cos(math.radians(a)), 3), round(-8 + 10 * math.sin(math.radians(a)), 3)]
            for a in (117.5, 103.75, 90, 76.25, 62.5)]
    return arco + [[20, 30], [-5, 30]]


def test_ejemplo_medianera_rectangular():
    h = _huella()
    assert (h["tipo_lote"], h["forma"]) == ("medianera", "rectangular")
    assert (h["frente_edificable_m"], h["fondo_edificable_m"], h["proporcion"]) == (12.80, 21.95, 1.71)
    assert h["linea_frente_m"] == [[1.22, 4.57], [14.02, 4.57]]
    assert h["marco"] == {"origen_m": [0.0, 0.0], "eje_x": [1.0, 0.0], "eje_y": [0.0, 1.0]}
    assert h["opciones"] == [{"retraso_m": 0.0, "x0_m": 1.22, "ancho_m": 12.8, "fondo_m": 21.95}]
    assert h["lado_via"] is None


def test_esquina_frente_en_la_calle_corta_con_dos_retiros_laterales_distintos():
    h = _huella(RECT_15X30, {"L1": "via", "L4": "via"})
    assert h["tipo_lote"] == "esquina" and h["lado_via"] == "izq"
    assert h["frente_edificable_m"] == round(15 - RET["lateral"] - RET["lateral_via"], 2)   # 12,26
    assert h["fondo_edificable_m"] == round(30 - RET["frente"] - RET["fondo"], 2)
    assert _huella(RECT_15X30, {"L1": "via", "L2": "via"})["lado_via"] == "der"


def test_esquina_con_frente_esquina_calle_larga():
    h = _huella(RECT_15X30, {"L1": "via", "L4": "via"}, frente_esquina="calle_larga")
    assert h["tipo_lote"] == "esquina"
    assert h["marco"]["eje_y"] == [1.0, 0.0]                  # el frente es L4 (x = 0): el lote entra hacia +x
    assert h["frente_edificable_m"] == round(30 - RET["lateral"] - RET["lateral_via"], 2)
    assert h["fondo_edificable_m"] == round(15 - RET["frente"] - RET["fondo"], 2)


def test_frente_esquina_invalido_falla():
    n = copy.deepcopy(_NORMATIVA)
    n["frente_esquina"] = "la_bonita"
    assert [f.campo for f in validar_normativa(n, "n.yaml")] == ["frente_esquina"]
    with pytest.raises(ErrorValidacion):
        _huella(frente_esquina="la_bonita")


def test_san_diego_aun_sin_frente_esquina():
    assert "frente_esquina" not in _NORMATIVA   # se agrega al regenerar la cadena del ejemplo (usuario, 2026-12-25)


def test_cul_de_sac_cuna_con_opciones_que_ganan_ancho_al_retrasar():
    h = _huella(_cul_de_sac(), {"L1": "via", "L2": "via", "L3": "via", "L4": "via"})
    assert (h["tipo_lote"], h["forma"]) == ("cul_de_sac", "cuna")
    ops = h["opciones"]
    assert len(ops) >= 3
    assert ops[0]["retraso_m"] == 0.0 and ops[0]["ancho_m"] == pytest.approx(h["frente_edificable_m"], abs=0.2)
    for a, b in zip(ops, ops[1:]):                             # más atrás: más ancho y menos fondo
        assert b["retraso_m"] > a["retraso_m"] and b["ancho_m"] >= a["ancho_m"] + 0.6 - 1e-6
        assert b["fondo_m"] < a["fondo_m"]
    assert all(min(o["ancho_m"], o["fondo_m"]) >= _NORMATIVA["ancho_min_habitable_m"] for o in ops)
    (x0, y0), (x1, y1) = h["linea_frente_m"]
    assert y0 == y1 and x1 - x0 == pytest.approx(h["frente_edificable_m"], abs=0.2)


def test_cuna_invertida_es_medianera_con_frente_ancho():
    h = _huella([[0, 0], [20, 0], [15, 30], [5, 30]], {"L1": "via"})
    assert (h["tipo_lote"], h["forma"]) == ("medianera", "cuna_invertida")
    assert h["frente_edificable_m"] == pytest.approx(16.0, abs=0.1)
    assert all(o["retraso_m"] == 0.0 for o in h["opciones"])   # retrasar no da más ancho


def test_pasante_fondo_hasta_el_retiro_de_la_via_de_atras():
    h = _huella(RECT_15X30, {"L1": "via", "L3": "via"})
    assert h["tipo_lote"] == "pasante"
    assert h["fondo_edificable_m"] == round(30 - RET["frente"] - RET["fondo_via"], 2)


def test_lote_estrecho_10x30():
    h = _huella([[0, 0], [10, 0], [10, 30], [0, 30]], {"L1": "via"})
    assert (h["tipo_lote"], h["forma"]) == ("medianera", "rectangular")
    assert (h["frente_edificable_m"], h["proporcion"]) == (7.56, 2.84)


def test_marco_de_un_lote_girado():
    """El mismo rectángulo girado 90° (calle en x mínima): F y P no cambian, el marco gira."""
    h = _huella([[0, 0], [30, 0], [30, 15], [0, 15]], {"L4": "via"})
    assert h["marco"]["eje_y"] == [1.0, 0.0]
    assert (h["frente_edificable_m"], h["fondo_edificable_m"]) == (
        round(15 - 2 * RET["lateral"], 2), round(30 - RET["frente"] - RET["fondo"], 2))
