"""Entradas mal formadas de los módulos 0, 1, 2, 6 y 7: cada una termina en ErrorValidacion con el campo culpable,
nunca en una excepción de Python (KeyError, TypeError, GEOSException...), que la CLI no traduce a código 2.
"""
import copy
from pathlib import Path

import pytest

from programa_34.comun.errores import ErrorValidacion
from programa_34.comun.yaml_io import cargar
from programa_34.m0_brief.brief import resolver_brief
from programa_34.m1_sitio.sitio import analizar_sitio
from programa_34.m2_envolvente.envolvente import calcular_envolvente
from programa_34.m6_aberturas.aberturas import ubicar_aberturas
from programa_34.m7_evaluacion.evaluacion import evaluar

RAIZ = Path(__file__).resolve().parents[1]
P, D = "proyectos/ejemplo/", "datos/perfiles/california/"
GENERADO = "2026-12-22T00:00:00Z"
ARCHIVOS = dict.fromkeys(["entrada", "esquema_brief", "arquetipos", "lote", "normativa", "sitio", "plantas",
                          "aberturas", "variantes", "programa", "envolvente", "brief", "pesos", "factores"], "x")


def _leer(ruta: str):
    return cargar((RAIZ / ruta).read_bytes())


_D = {"entrada": _leer(P + "insumos/brief.yaml"), "esquema": _leer("datos/esquema_brief.yaml"),
      "arquetipos": _leer(D + "arquetipos_familia.yaml"), "lote": _leer(P + "insumos/lote.yaml"),
      "normativa": _leer("datos/normativa/california_generico.yaml"), "sitio": _leer(P + "01_sitio.yaml"),
      "envolvente": _leer(P + "02_envolvente.yaml"), "plantas": _leer(P + "05_plantas.yaml"),
      "datos_aberturas": _leer(D + "aberturas.yaml"), "aberturas": _leer(P + "06_aberturas.yaml"),
      "variantes": _leer(P + "04_variantes.yaml"), "programa": _leer(P + "03_programa.yaml"),
      "brief": _leer(P + "00_brief.yaml"), "pesos": _leer(D + "pesos_evaluacion.yaml"),
      "factores": _leer(D + "factores.yaml")}


def _correr(modulo: str, cambio) -> None:
    d = copy.deepcopy(_D)
    cambio(d)
    if modulo == "m0":
        resolver_brief(d["entrada"], d["esquema"], d["arquetipos"], GENERADO, {}, ARCHIVOS)
    elif modulo == "m1":
        analizar_sitio(d["lote"], d["normativa"], GENERADO, {}, ARCHIVOS)
    elif modulo == "m2":
        calcular_envolvente(d["sitio"], d["normativa"], GENERADO, {}, ARCHIVOS)
    elif modulo == "m6":
        ubicar_aberturas(d["plantas"], d["sitio"], d["envolvente"], d["datos_aberturas"], GENERADO, {}, ARCHIVOS)
    else:
        evaluar({k: d[k] for k in ("aberturas", "plantas", "variantes", "programa", "envolvente", "brief", "pesos",
                                   "factores")}, GENERADO, {}, ARCHIVOS)


def _planta(d):
    return d["plantas"]["plantas"][0]


def _piso(d):
    return next(iter(_planta(d)["pisos"].values()))


def _renombrar_piso(d):
    pisos = _planta(d)["pisos"]
    pisos["alta"] = pisos.pop(next(iter(pisos)))


def _dorm_egreso_sin_ventana(d):
    a = d["datos_aberturas"]
    a["por_defecto"].pop("ventana", None)
    a["espacios"]["dorm"] = {**a["espacios"].get("dorm", {}), "luz": "ninguna", "egreso": True}
    a["espacios"]["dorm"].pop("ventana", None)


CASOS = [
    ("m0", lambda d: d["entrada"].update(modo="dado", briefs=[{"id": "a", "campos": 5}]), "briefs[0].campos"),
    ("m0", lambda d: d["arquetipos"].update(por_defecto=[1]), "por_defecto"),
    ("m0", lambda d: d["entrada"].update(modo="default", briefs=[{"id": "a", "tope_construida_m2": float("inf")}]),
     "briefs[0].tope_construida_m2"),
    ("m1", lambda d: d["lote"].update(tipos_lado={"L9": "via"}), "tipos_lado.L9"),
    ("m1", lambda d: d["lote"].update(servidumbres=[{"id": "s", "poligono_m": [[0, 0], [1, 0], [2, 0]]}]),
     "servidumbres[0].poligono_m"),
    ("m1", lambda d: d["lote"].update(poligono_m=[[0, 0], [float("inf"), 0], [0, 1]]), "poligono_m"),
    ("m1", lambda d: d["normativa"].update(arboles=[1]), "arboles.margen_raiz_m"),
    ("m2", lambda d: d["sitio"]["zonas"].append({"tipo": "costo_extra", "sobrecosto_pct": 10,
                                                 "poligono_m": [[0, 0], [30, 0], [30, 30], [0, 30]]}), "zonas[0]"),
    ("m2", lambda d: d["sitio"]["lote"].update(poligono_m=[[0, 0], [20, 30], [20, 0], [0, 30]]), "lote"),
    ("m2", lambda d: d["sitio"]["lados"].append({"de": [0, 0], "a": [0, 0], "posicion": "frente"}), "lados[4]"),
    ("m6", _renombrar_piso, "plantas[0].pisos.alta"),
    ("m6", lambda d: _piso(d).update(sobrante=[1]), "plantas[0].pisos.1.sobrante"),
    ("m6", _dorm_egreso_sin_ventana, "espacios.dorm.ventana"),
    ("m6", lambda d: d["sitio"]["lados"].append({"id": "Lx", "tipo": "vecino", "de": [0, 0], "a": [0, 0],
                                                 "posicion": "lateral"}), "lados[4]"),
    ("m6", lambda d: _planta(d).update(pisos={}), "plantas[0]"),
    ("m6", lambda d: d["envolvente"].update(exigencias={"parqueaderos_min": "x"}), "exigencias.parqueaderos_min"),
    ("m7", lambda d: d["factores"].setdefault("recalibracion", {}).update(alfa=2), "recalibracion.alfa"),
    ("m7", lambda d: d["factores"].pop("factores"), "factores"),
    ("m7", lambda d: _planta(d).pop("pisos"), "plantas[0]"),
    ("m7", lambda d: d["aberturas"]["plantas"][0].pop("fallas"), "plantas[0].fallas"),
    ("m7", lambda d: d["aberturas"]["plantas"][0]["ventanas"].append({"recinto": "x"}), "plantas[0].ventanas"),
    ("m7", lambda d: _planta(d).update(variante="nope"), "plantas[0].variante"),
    ("m7", lambda d: d["pesos"].update(normalizacion=[1]), "normalizacion"),
    ("m7", lambda d: d["plantas"].update(sin_planta=["x"]), "sin_planta"),
    ("m7", lambda d: d["envolvente"].pop("huella_max_m2"), "huella_max_m2"),
]


@pytest.mark.parametrize(("modulo", "cambio", "campo"), CASOS,
                         ids=[f"{m}-{c}" for m, _, c in CASOS])
def test_entrada_malformada_da_error_de_validacion(modulo, cambio, campo):
    with pytest.raises(ErrorValidacion) as e:
        _correr(modulo, cambio)
    assert any(f.campo.startswith(campo) for f in e.value.fallas), [f.campo for f in e.value.fallas]


def test_espacio_que_hereda_la_ventana_de_por_defecto_es_valido():
    def cambio(d):
        d["datos_aberturas"]["por_defecto"]["ventana"] = "corrediza"
        d["datos_aberturas"]["espacios"]["sala"] = {"luz": "requerida"}
    _correr("m6", cambio)


def test_vacios_m_nulo_es_valido():
    _correr("m6", lambda d: _piso(d).update(vacios_m=None))
