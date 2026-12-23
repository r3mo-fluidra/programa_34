"""reserva_huella_pct (etapa 2 del 2026-12-09): el 03 deja sin llenar parte de la huella útil para el módulo 5.

Las pruebas usan un `factores` sintético (el del ejemplo copiado, con la reserva agregada aquí), así que no
dependen de que el perfil california la declare.
"""
import pytest

from programa_34.m3_programa import capacidad
from programa_34.m3_programa.motor import generar_programa
from programa_34.m3_programa.recalibrar import recalibrar
from programa_34.m3_programa.validacion import validar_factores
from tests.m3_programa.conftest import ARCHIVOS, construir

ENTRADAS = {k: {"archivo": v, "sha256_12": "000000000000"} for k, v in ARCHIVOS.items()}
RESERVA = 6.0


def _programas(brief, envolvente, catalogo, factores):
    salida = generar_programa(brief, envolvente, catalogo, factores, "2026-12-07T00:00:00Z", ENTRADAS)
    return {(p["pisos"], p["nivel"]): p for p in salida["programas"]}


@pytest.mark.parametrize("valor", [-1, 50, 80.0, True, "6", None])
def test_reserva_invalida(factores, valor):
    factores["factores"][1]["reserva_huella_pct"] = valor
    assert [f.campo for f in validar_factores(factores, "factores.yaml")] == ["factores.1.reserva_huella_pct"]


@pytest.mark.parametrize("valor", [0, 3.5, 49.9])
def test_reserva_valida_y_opcional(factores, valor):
    assert validar_factores(factores, "factores.yaml") == []          # sin el campo
    factores["factores"][1]["reserva_huella_pct"] = valor
    assert validar_factores(factores, "factores.yaml") == []


def test_capacidad_descuenta_la_reserva_solo_de_lo_util():
    # el garaje (no útil) no lleva reserva: se resta entero antes de aplicarla
    assert capacidad.capacidad_util_m2(209.0, 36.0, 0.82, RESERVA) == pytest.approx(173.0 * 0.94 * 0.82)
    assert capacidad.capacidad_util_m2(209.0, 36.0, 0.82, 0.0) == capacidad.capacidad_util_m2(209.0, 36.0, 0.82)


def test_modelo_lee_la_reserva_por_pisos(brief, envolvente, catalogo, factores):
    factores["factores"][1]["reserva_huella_pct"] = RESERVA
    f = construir(brief, envolvente, catalogo, factores)[3]
    assert capacidad.reserva_pct(f, 1) == RESERVA
    assert capacidad.reserva_pct(f, 2) == 0.0


def test_reserva_solo_pesa_cuando_la_huella_es_el_tope(brief, envolvente, catalogo, factores):
    factores["factores"][1].pop("reserva_huella_pct", None)          # base sin reserva, sea cual sea el perfil
    antes = _programas(brief, envolvente, catalogo, factores)
    factores["factores"][1]["reserva_huella_pct"] = RESERVA
    despues = _programas(brief, envolvente, catalogo, factores)

    # 1 piso, max: lo limita la huella menos la reserva
    # E2-D7: opt (sin sala, con despensa: 123,8 m²) ya no topa con la huella y se comporta como min (era opt y max)
    for nivel in ("max",):
        p = despues[(1, nivel)]
        cap = p["plantas"][1]["capacidad_util_m2"]
        assert cap == pytest.approx((209.0 - p["no_util_m2"]) * 0.94 * 0.82, abs=0.05)
        assert p["util_m2"] <= cap + 0.05
        assert p["util_m2"] < antes[(1, nivel)]["util_m2"]
        assert any("menos reserva_huella_pct 6 %" in a for a in p["advertencias"])
    # 1 piso, min y opt: no topan con la huella, salen igual salvo la capacidad informada y la advertencia de la reserva
    for nivel in ("min", "opt"):
        a, d = antes[(1, nivel)], despues[(1, nivel)]
        for campo in ("util_m2", "no_util_m2", "construida_m2", "opcionales_elegidos"):
            assert d[campo] == a[campo]
        assert d["plantas"][1]["capacidad_util_m2"] < a["plantas"][1]["capacidad_util_m2"]
        assert [x for x in d["advertencias"] if not x.startswith("reserva_huella_pct")] == a["advertencias"]
        assert any(x.startswith("reserva_huella_pct 6 %") for x in d["advertencias"])
    # 2 pisos: la reserva de 1 piso no los toca
    for nivel in ("min", "opt", "max"):
        assert despues[(2, nivel)] == antes[(2, nivel)]


def test_recalibrar_conserva_la_reserva(factores):
    factores["factores"][1]["reserva_huella_pct"] = RESERVA
    nuevo = recalibrar(factores, [{"pisos": 1, "muros_pct": 9.0, "circulacion_pct": 20.0}], "2026-12-09")
    assert nuevo["factores"][1]["reserva_huella_pct"] == RESERVA
    assert validar_factores(nuevo, "factores.yaml") == []
