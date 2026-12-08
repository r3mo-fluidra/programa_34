"""Correcciones B1 a B4 del módulo 4 (ver doc/handoff_m4_refactor.md)."""
import copy

import pytest

from programa_34.m4_variantes import modelos
from programa_34.m4_variantes.alternativas import comprobar_dependencias, estado_inicial, grafos_de_programa
from programa_34.m4_variantes.motor import generar
from programa_34.m4_variantes.validacion import validar_alternativas

from apoyo_m4 import marcar_opcionales, programa_por_id
from test_m4_intercambios import _sintetico
from test_m4_seleccion import _variante_igual_en_fusion


def _grafos(programa_d, catalogo_d, alternativas_d):
    p = modelos.programa_desde_dict(programa_d)
    return grafos_de_programa(p, modelos.catalogo_desde_dict(catalogo_d, alternativas_d))


def _motivos(descartadas):
    return [d["motivo"] for d in descartadas]


def _renombrar(d, viejo, nuevo):
    """Cambia el id de un espacio del programa y de sus relaciones."""
    for e in d["espacios"]:
        if e["id"] == viejo:
            e["id"] = nuevo
    d["relaciones"] = [[nuevo if x == viejo else x for x in r[:2]] + [r[2]] for r in d["relaciones"]]


# --- B1: una fusión no mezcla espacios útiles y no útiles ------------------------------

def test_b1_catalogo_rechaza_fusion_mezclada(catalogo, alternativas_simples):
    util = next(t for t, e in catalogo["espacios"].items() if e.get("computa_util", True))
    no_util = next(t for t, e in catalogo["espacios"].items() if e.get("computa_util") is False)
    alternativas_simples["fusiones"].append(
        {"id": "mezcla", "tipos": [util, no_util], "en": "mezcla", "zona": "social", "lado_min_m": 3.0,
         "paso": "atravesable"})
    campos = [(f.campo, f.esperado) for f in validar_alternativas(alternativas_simples, "alt", catalogo["espacios"])]
    assert any(c.endswith(".tipos") and "computa_util" in e for c, e in campos)


def test_b1_programa_con_parte_no_util_se_descarta(programa, catalogo, alternativas_simples):
    d = copy.deepcopy(programa_por_id(programa, "p2-opt"))
    parte = alternativas_simples["fusiones"][0]["tipos"][1]
    next(e for e in d["espacios"] if e["tipo"] == parte)["computa_util"] = False
    _, descartadas = _grafos(d, catalogo, alternativas_simples)
    assert any(m.startswith("mezcla espacios útiles y no útiles") for m in _motivos(descartadas))


def test_b1_fusion_no_cambia_el_util(programa, catalogo, alternativas_simples):
    d = programa_por_id(programa, "p2-opt")
    grafos, _ = _grafos(d, catalogo, alternativas_simples)
    for g in grafos:
        assert g.estado.util_m2 == pytest.approx(d["util_m2"], abs=0.05)


# --- B2: ids únicos -------------------------------------------------------------------

@pytest.mark.parametrize("en", ["sala", "great_room_otra"])
def test_b2_catalogo_rechaza_en_repetido_o_del_catalogo(catalogo, alternativas_simples, en):
    f0 = alternativas_simples["fusiones"][0]
    otra = dict(f0, id="otra", en=f0["en"] if en == "great_room_otra" else en)
    alternativas_simples["fusiones"].append(otra)
    assert any(f.campo.endswith(".en") for f in validar_alternativas(alternativas_simples, "alt", catalogo["espacios"]))


def test_b2_intercambio_con_id_ocupado_se_descarta(programa, catalogo, alternativas_simples):
    d, inter = _sintetico(programa, catalogo, alternativas_simples)
    otro = next(e["id"] for e in d["espacios"] if e["tipo"] not in (inter["de"], inter["a"]) and
                isinstance(e["planta"], int))
    _renombrar(d, otro, f"{inter['a']}_1")
    _, descartadas = _grafos(d, catalogo, alternativas_simples)
    assert f"ya existe un espacio {inter['a']}_1" in _motivos(descartadas)


# --- B3: dependencias después de cada alternativa -------------------------------------

def test_b3_fusion_cubre_lo_que_absorbe(programa, catalogo, alternativas_simples):
    """p1-max tiene despensa (requiere cocina) y la fusión absorbe la cocina: no se descarta."""
    d = marcar_opcionales(programa_por_id(programa, "p1-max"), "dorm_huespedes")   # el intercambio también aplica
    f0 = alternativas_simples["fusiones"][0]
    requerido = next(t for t in f0["tipos"] if any(t in (e.get("requiere") or [])
                                                    for e in catalogo["espacios"].values()))
    assert any(requerido in (catalogo["espacios"][e["tipo"]].get("requiere") or []) for e in d["espacios"])
    grafos, descartadas = _grafos(d, catalogo, alternativas_simples)
    assert descartadas == []
    g = next(g for g in grafos if g.alternativas == (f0["id"],))
    assert g.cambios[0]["cubre"] == f0["tipos"]
    assert requerido in g.estado.tipos_cubiertos()


def test_b3_intercambio_que_quita_un_requerido_se_descarta(programa, catalogo, alternativas_simples):
    d = programa_por_id(programa, "p1-max")
    tipos = {e["tipo"] for e in d["espacios"]}
    dependiente = next(t for t in tipos if catalogo["espacios"][t].get("requiere") and
                       catalogo["espacios"][t].get("misma_planta_que") is None)
    requerido = catalogo["espacios"][dependiente]["requiere"][0]
    destino = next(t for t, e in catalogo["espacios"].items() if t not in tipos and not e.get("requiere")
                   and e.get("planta") in ("cualquiera", "baja") and e.get("computa_util", True))
    alternativas_simples["fusiones"] = []
    alternativas_simples["intercambios"] = [{"de": requerido, "a": destino}]
    d = marcar_opcionales(copy.deepcopy(d), requerido)
    d["tope_util_m2"] = 10_000.0
    for v in d["plantas"].values():
        v["capacidad_util_m2"] = 10_000.0
    _, descartadas = _grafos(d, catalogo, alternativas_simples)
    assert _motivos(descartadas) == [f"{dependiente}_1 requiere {requerido}, que ya no está en el programa"]


def test_b3_intercambio_que_quita_la_referencia_de_planta_se_descarta(programa, catalogo, alternativas_simples):
    d = copy.deepcopy(programa_por_id(programa, "p1-opt"))
    seguidores = [t for t, e in catalogo["espacios"].items() if e.get("misma_planta_que")]
    ref = catalogo["espacios"][seguidores[0]]["misma_planta_que"]
    for t in seguidores:                       # sin `requiere`, para probar solo `misma_planta_que`
        catalogo["espacios"][t]["requiere"] = []
    destino = next(t for t, e in catalogo["espacios"].items() if t not in {x["tipo"] for x in d["espacios"]}
                   and not e.get("requiere") and e.get("planta") == "cualquiera")
    alternativas_simples["fusiones"] = []
    alternativas_simples["intercambios"] = [{"de": ref, "a": destino}]
    marcar_opcionales(d, ref)
    d["tope_util_m2"] = 10_000.0
    for v in d["plantas"].values():
        v["capacidad_util_m2"] = 10_000.0
    _, descartadas = _grafos(d, catalogo, alternativas_simples)
    assert len(descartadas) == 1 and f"va en la planta de {ref}, que ya no está" in descartadas[0]["motivo"]


def test_b3_todas_las_variantes_cumplen_sus_dependencias(programa, catalogo, alternativas_simples):
    cat = modelos.catalogo_desde_dict(catalogo, alternativas_simples)
    for p in modelos.programas_viables(programa):
        assert comprobar_dependencias(estado_inicial(p), cat) is None
        grafos, _ = grafos_de_programa(p, cat)
        for g in grafos:
            assert comprobar_dependencias(g.estado, cat) is None


# --- B4: igual_a e igual_a_variante ---------------------------------------------------

def test_b4_igual_a_variante_none_si_el_conservado_no_quedo_elegido(programa, catalogo, alternativas_simples):
    d, otro = _variante_igual_en_fusion(programa, catalogo, alternativas_simples)
    alternativas_simples["n_max"] = 1             # el conservado (con fusión) queda fuera
    cat = modelos.catalogo_desde_dict(catalogo, alternativas_simples)
    res = generar([modelos.programa_desde_dict(x) for x in (otro, d)], cat)
    assert res.duplicados
    assert all(x["igual_a"].startswith(f"{d['id']}-c") for x in res.duplicados)
    assert all(x["igual_a_variante"] is None for x in res.duplicados)
