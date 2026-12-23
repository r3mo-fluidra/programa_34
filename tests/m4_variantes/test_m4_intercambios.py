"""Intercambios con datos sintéticos: el ejemplo (familia_tipo) no tiene los tipos de origen.

Se arma un programa de 2 pisos como el p2-opt del ejemplo con `teletrabajo: 1` y sin visitas: se le quita
el tipo destino del primer intercambio (si lo tiene) y se le agrega el de origen, marcado como opcional
(un intercambio solo quita opcionales), con su útil y un tope con holgura.
"""
import copy

import pytest

from programa_34.m4_variantes import modelos
from programa_34.m4_variantes.alternativas import (Aplicada, Descarte, aplicar_intercambio, estado_inicial,
                                                   grafos_de_programa)

from apoyo_m4 import marcar_opcionales, programa_por_id


def _sintetico(programa_d, catalogo_d, alternativas_d, area=12.0, piso=1, holgura=10.0):
    inter = alternativas_d["intercambios"][0]
    de = inter["de"]
    cat_de = catalogo_d["espacios"][de]
    d = copy.deepcopy(programa_por_id(programa_d, "p2-opt"))
    d["id"] = "sintetico-p2-opt"
    for e in [x for x in d["espacios"] if x["tipo"] == inter["a"]]:      # sin visitas: sin el tipo destino
        d["espacios"].remove(e)
        d["relaciones"] = [r for r in d["relaciones"] if e["id"] not in r[:2]]
        d["util_m2"] = round(d["util_m2"] - e["area_m2"], 1)
        d["plantas"][e["planta"]]["util_m2"] = round(d["plantas"][e["planta"]]["util_m2"] - e["area_m2"], 1)
    marcar_opcionales(d, de)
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
    # E2-D7: p2-opt ya no tiene sala: sala_comedor (f1) no aplica; la combinación de las dos fusiones con un
    # intercambio la prueba test_grafos_del_ejemplo_con_huespedes_opcional en max
    assert "sala" not in {e.tipo for e in p.espacios}
    assert [g.alternativas for g in grafos] == [(), (f0,), (i0,), (f0, i0)]
    assert descartadas == []
    ultimo = grafos[-1]
    assert [("intercambiar" in c, "fusionar" in c) for c in ultimo.cambios] == [(True, False), (False, True)]
    assert "intercambiar" in ultimo.cambios[0]          # primero los intercambios, luego las fusiones


def _destino_mas_grande(catalogo, inter):
    """El destino con un mínimo de catálogo (13 m²) mayor que el origen (12 m²): el intercambio no pasa del
    área del reemplazado, salvo para no bajar del mínimo del catálogo; así suma 1 m² de útil."""
    catalogo["espacios"][inter["a"]]["area_m2"] = [13.0, 14.0, 15.0]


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
    assert len(grafos) == 2                    # base y great_room (E2-D7: sin sala no hay sala_comedor; eran 4)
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
    marcar_opcionales(d, inter["a"])          # el inverso también llega a la regla del destino
    _, _, r = _aplicar(d, catalogo, alternativas_simples)
    assert isinstance(r, Descarte) and "ya existe" in r.motivo
    p = modelos.programa_desde_dict(d)
    _, descartadas = grafos_de_programa(p, modelos.catalogo_desde_dict(catalogo, alternativas_simples))
    assert len(descartadas) == 2 and all("ya existe" in x["motivo"] for x in descartadas)


def test_sin_el_tipo_de_origen_no_aplica(programa, catalogo, alternativas_simples):
    _, _, r = _aplicar(programa_por_id(programa, "p2-opt"), catalogo, alternativas_simples)
    assert r is None


# --- Regla del núcleo y grupos ------------------------------------------------------------

def test_intercambio_del_nucleo_se_descarta(programa_visitas, catalogo, alternativas_simples):
    """Un intercambio solo quita opcionales: lo que no está en opcionales_elegidos lo pide el brief."""
    d = programa_por_id(programa_visitas, "p2-opt")         # dorm_huespedes es núcleo (visitas)
    inter = alternativas_simples["intercambios"][1]
    assert inter["de"] in {e["tipo"] for e in d["espacios"]} and inter["de"] not in d["opcionales_elegidos"]
    _, cat, r = _aplicar(d, catalogo, alternativas_simples, i=1)
    assert r == Descarte(f"{inter['de']} lo pide el brief (está en el núcleo del programa)")
    p = modelos.programa_desde_dict(d)
    _, descartadas = grafos_de_programa(p, cat)
    assert descartadas == [{"programa": p.id, "alternativa": cat.alternativas.intercambios[1].id,
                            "motivo": r.motivo}]
    # el mismo tipo, marcado como opcional, sí se intercambia
    _, _, r = _aplicar(marcar_opcionales(d, inter["de"]), catalogo, alternativas_simples, i=1)
    assert isinstance(r, Aplicada)


def _sin_unico_estar(programa, catalogo, alternativas_simples, sufijo):
    d = marcar_opcionales(programa_por_id(programa, sufijo), "sala_familiar")
    alternativas_simples["fusiones"] = []
    alternativas_simples["intercambios"] = [{"de": "sala_familiar", "a": "estudio"}]
    p = modelos.programa_desde_dict(d)
    return p, grafos_de_programa(p, modelos.catalogo_desde_dict(catalogo, alternativas_simples))


def test_intercambio_que_deja_el_programa_sin_estar_se_descarta(programa, catalogo, alternativas_simples):
    """p2-min no tiene sala: su único estar es la sala familiar; cambiarla por estudio lo deja sin estar."""
    assert catalogo["espacios"]["sala_familiar"]["grupo"] == "estar"
    assert not any(catalogo["espacios"][e["tipo"]].get("grupo") == "estar" and e["tipo"] != "sala_familiar"
                   for e in programa_por_id(programa, "p2-min")["espacios"])
    p, (grafos, descartadas) = _sin_unico_estar(programa, catalogo, alternativas_simples, "p2-min")
    assert [g.alternativas for g in grafos] == [()]
    assert descartadas == [{"programa": p.id, "alternativa": "sala_familiar->estudio",
                            "motivo": "el programa se queda sin estar"}]


def test_intercambio_que_conserva_otro_estar_aplica(programa, catalogo, alternativas_simples):
    """p1-max tiene además la sala: sin la sala familiar sigue teniendo estar.

    E2-D7: era p2-opt, que ya no tiene sala; p2-max no sirve (todo en su máximo: el área liberada no cabe)."""
    _, (grafos, descartadas) = _sin_unico_estar(programa, catalogo, alternativas_simples, "p1-max")
    assert descartadas == [] and [g.alternativas for g in grafos] == [(), ("sala_familiar->estudio",)]


# --- Conservación del área (D5) -----------------------------------------------------------

def test_intercambio_conserva_el_area_util(programa, catalogo, alternativas_simples):
    """Si el nuevo es más chico, lo que sobra pasa a otro espacio del mismo piso (`area_a`): el útil no cambia."""
    d, inter = _sintetico(programa, catalogo, alternativas_simples, area=12.0)
    catalogo["espacios"][inter["a"]].update(area_m2=[6.0, 7.0, 8.0], lado_min_m=2.0)
    p, _, r = _aplicar(d, catalogo, alternativas_simples)
    assert isinstance(r, Aplicada)
    nuevo = next(x for x in r.estado.espacios if x.tipo == inter["a"])
    assert nuevo.area_m2 <= 8.0                                           # no pasa del máximo del catálogo
    receptores = r.cambio["area_a"]                                       # repartido sin pasar máximos
    assert sum(x["area_m2"] for x in receptores) == pytest.approx(12.0 - nuevo.area_m2)
    for receptor in receptores:
        antes = next((e for e in p.espacios if e.id == receptor["espacio"]), None)
        despues = next(e for e in r.estado.espacios if e.id == receptor["espacio"])
        base = antes.area_m2 if antes is not None else nuevo.area_m2 - receptor["area_m2"]
        assert despues.area_m2 == pytest.approx(base + receptor["area_m2"])
        assert despues.planta == nuevo.planta and despues.computa_util
    assert r.estado.util_m2 == pytest.approx(p.util_m2)
    assert r.estado.util_por_piso == pytest.approx({k: v.util_m2 for k, v in p.plantas.items()})


def test_intercambio_no_baja_de_lado_al_cuadrado(programa, catalogo, alternativas_simples):
    """El recinto nuevo tiene que caber: aunque el catálogo y el reemplazado den menos, no baja de lado²."""
    d, inter = _sintetico(programa, catalogo, alternativas_simples, area=12.0, holgura=20.0)
    catalogo["espacios"][inter["a"]].update(area_m2=[6.0, 7.0, 8.0], lado_min_m=4.0)
    p, _, r = _aplicar(d, catalogo, alternativas_simples)
    assert isinstance(r, Aplicada)
    assert r.cambio["area_m2"] == 16.0 and "area_a" not in r.cambio
    assert r.estado.util_m2 == pytest.approx(p.util_m2 + 4.0)
