"""Intercambios con datos sintéticos: el ejemplo (familia_tipo) no tiene los tipos de origen.

Se arma un programa de 2 pisos como el p2-opt del ejemplo con `teletrabajo: 1`: se le agrega
el tipo de origen del primer intercambio del catálogo, con su útil y un tope con holgura.
"""
import copy

import pytest

from programa_34.m4_variantes import modelos
from programa_34.m4_variantes.alternativas import (Aplicada, Descarte, aplicar_intercambio, estado_inicial,
                                                   grafos_de_programa)

from apoyo_m4 import programa_por_id


def _sintetico(programa_d, catalogo_d, alternativas_d, area=12.0, piso=1, holgura=10.0):
    inter = alternativas_d["intercambios"][0]
    de = inter["de"]
    cat_de = catalogo_d["espacios"][de]
    d = copy.deepcopy(programa_por_id(programa_d, "p2-opt"))
    d["id"] = "sintetico-p2-opt"
    d["espacios"].append({"id": f"{de}_1", "tipo": de, "zona": cat_de["zona"], "area_m2": area, "planta": piso,
                          "lado_min_m": cat_de["lado_min_m"], "paso": cat_de["paso"], "computa_util": True,
                          "cuenta_como": None})
    ids_por_tipo = {}
    for e in d["espacios"]:
        ids_por_tipo.setdefault(e["tipo"], []).append(e["id"])
    for a, b, rel in catalogo_d["relaciones"]:
        if de in (a, b) and rel != "nula":
            otro = b if a == de else a
            d["relaciones"] += [[f"{de}_1", o, rel] for o in ids_por_tipo.get(otro, [])]
    d["util_m2"] = round(d["util_m2"] + area, 1)
    d["plantas"][piso]["util_m2"] = round(d["plantas"][piso]["util_m2"] + area, 1)
    d["tope_util_m2"] = round(d["util_m2"] + holgura, 1)
    return d, inter


def _aplicar(d, catalogo_d, alternativas_d, i=0):
    p = modelos.programa_desde_dict(d)
    cat = modelos.catalogo_desde_dict(catalogo_d, alternativas_d)
    return p, cat, aplicar_intercambio(estado_inicial(p), cat.alternativas.intercambios[i], p, cat)


def test_intercambio_aplica_con_factor_de_escala(programa, catalogo, alternativas_simples):
    d, inter = _sintetico(programa, catalogo, alternativas_simples, area=12.0)
    p, cat, r = _aplicar(d, catalogo, alternativas_simples)
    assert isinstance(r, Aplicada)
    viejo, nuevo = cat.tipos[inter["de"]], cat.tipos[inter["a"]]
    factor = 12.0 / viejo.area("opt")
    area = round(nuevo.area("opt") * factor, 1)
    assert r.cambio == {"alternativa": f"{inter['de']}->{inter['a']}", "intercambiar": f"{inter['de']}_1", "por": f"{inter['a']}_1", "area_m2": area, "planta": 1}
    e = next(x for x in r.estado.espacios if x.tipo == inter["a"])
    assert (e.zona, e.lado_min_m, e.paso, e.computa_util) == (nuevo.zona, nuevo.lado_min_m, nuevo.paso,
                                                              nuevo.computa_util)
    assert not any(x.tipo == inter["de"] for x in r.estado.espacios)
    assert r.estado.util_m2 == pytest.approx(p.util_m2 - 12.0 + area)
    # relaciones: las del viejo se van; las del nuevo salen del catálogo, con las unidades del vecino en su piso
    assert not any(f"{inter['de']}_1" in (a, b) for a, b, _ in r.estado.relaciones)
    esperadas = set()
    for a, b, rel in catalogo["relaciones"]:
        if inter["a"] in (a, b) and rel != "nula":
            otro = b if a == inter["a"] else a
            esperadas |= {(x.id, rel) for x in r.estado.espacios if x.tipo == otro and x.planta == e.planta}
    obtenidas = {((b if a == e.id else a), rel) for a, b, rel in r.estado.relaciones if e.id in (a, b)}
    assert obtenidas == esperadas and esperadas


def test_grafos_con_fusiones_e_intercambio(programa, catalogo, alternativas_simples):
    d, inter = _sintetico(programa, catalogo, alternativas_simples)
    p = modelos.programa_desde_dict(d)
    cat = modelos.catalogo_desde_dict(catalogo, alternativas_simples)
    grafos, descartadas = grafos_de_programa(p, cat)
    f0, f1 = (f.id for f in cat.alternativas.fusiones)
    i0 = cat.alternativas.intercambios[0].id
    assert [g.alternativas for g in grafos] == [(), (f0,), (f1,), (i0,), (f0, f1), (f0, i0), (f1, i0),
                                                (f0, f1, i0)]
    assert descartadas == []
    ultimo = grafos[-1]
    assert (ultimo.fusiones, ultimo.intercambios) == (2, 1)
    assert "intercambiar" in ultimo.cambios[0]          # primero los intercambios, luego las fusiones


def _destino_mas_grande(catalogo, inter):
    """El tipo destino un poco más grande que el de origen, para que el intercambio sume útil."""
    catalogo["espacios"][inter["a"]]["area_m2"] = [10.0, 13.0, 15.0]


def test_excede_capacidad_del_piso(programa, catalogo, alternativas_simples):
    d, inter = _sintetico(programa, catalogo, alternativas_simples, holgura=50.0)
    _destino_mas_grande(catalogo, inter)
    d["plantas"][1]["capacidad_util_m2"] = d["plantas"][1]["util_m2"]
    _, _, r = _aplicar(d, catalogo, alternativas_simples)
    assert isinstance(r, Descarte) and "capacidad útil del piso 1" in r.motivo


def test_excede_tope_util(programa, catalogo, alternativas_simples):
    d, inter = _sintetico(programa, catalogo, alternativas_simples, holgura=0.0)
    _destino_mas_grande(catalogo, inter)
    _, _, r = _aplicar(d, catalogo, alternativas_simples)
    assert isinstance(r, Descarte) and "tope_util_m2" in r.motivo
    p = modelos.programa_desde_dict(d)
    grafos, descartadas = grafos_de_programa(p, modelos.catalogo_desde_dict(catalogo, alternativas_simples))
    assert len(grafos) == 4
    assert [x["alternativa"] for x in descartadas] == [modelos.catalogo_desde_dict(catalogo, alternativas_simples).alternativas
                                                      .intercambios[0].id]


def test_viola_la_planta_del_tipo(programa, catalogo, alternativas_simples):
    d, inter = _sintetico(programa, catalogo, alternativas_simples, piso=2)
    catalogo["espacios"][inter["a"]]["planta"] = "baja"
    _, _, r = _aplicar(d, catalogo, alternativas_simples)
    assert isinstance(r, Descarte) and "planta baja" in r.motivo
    d, inter = _sintetico(programa, catalogo, alternativas_simples, piso=1)
    catalogo["espacios"][inter["a"]]["planta"] = "alta"
    _, _, r = _aplicar(d, catalogo, alternativas_simples)
    assert isinstance(r, Descarte) and "planta alta" in r.motivo


def test_falta_un_requerido(programa, catalogo, alternativas_simples):
    d, inter = _sintetico(programa, catalogo, alternativas_simples)
    ausente = next(t for t in catalogo["espacios"] if t not in {e["tipo"] for e in d["espacios"]}
                   and t != inter["a"])
    catalogo["espacios"][inter["a"]]["requiere"] = [ausente]
    _, _, r = _aplicar(d, catalogo, alternativas_simples)
    assert isinstance(r, Descarte) and "requiere" in r.motivo


def test_destino_ya_existe(programa, catalogo, alternativas_simples):
    d, inter = _sintetico(programa, catalogo, alternativas_simples)
    cat_a = catalogo["espacios"][inter["a"]]
    d["espacios"].append({"id": f"{inter['a']}_1", "tipo": inter["a"], "zona": cat_a["zona"], "area_m2": 11.0,
                          "planta": 2, "lado_min_m": cat_a["lado_min_m"], "paso": cat_a["paso"],
                          "computa_util": True, "cuenta_como": None})
    _, _, r = _aplicar(d, catalogo, alternativas_simples)
    assert isinstance(r, Descarte) and "ya existe" in r.motivo
    p = modelos.programa_desde_dict(d)
    _, descartadas = grafos_de_programa(p, modelos.catalogo_desde_dict(catalogo, alternativas_simples))
    assert len(descartadas) == 2 and all("ya existe" in x["motivo"] for x in descartadas)


def test_sin_el_tipo_de_origen_no_aplica(programa, catalogo, alternativas_simples):
    _, _, r = _aplicar(programa_por_id(programa, "p2-opt"), catalogo, alternativas_simples)
    assert r is None
