import copy
from dataclasses import replace

import pytest

from programa_34.m4_variantes import modelos
from programa_34.m4_variantes.alternativas import aplicar_fusion, estado_inicial
from programa_34.m4_variantes.implantacion import combinaciones
from programa_34.m4_variantes.motor import generar
from programa_34.m4_variantes.seleccion import distancia

from apoyo_m4 import programa_por_id


def _cat(catalogo_d, alternativas_d, **alt):
    a = copy.deepcopy(alternativas_d)
    a.update(alt)
    return modelos.catalogo_desde_dict(catalogo_d, a)


def test_implantacion_segun_pisos(programa, catalogo, alternativas_simples):
    cat = modelos.catalogo_desde_dict(catalogo, alternativas_simples)
    imp = alternativas_simples["implantacion"]
    (n1, v1), (n2, v2) = imp.items()
    p1 = modelos.programa_desde_dict(programa_por_id(programa, "p1-opt"))
    p2 = modelos.programa_desde_dict(programa_por_id(programa, "p2-opt"))
    # con 1 piso la escalera no combina
    assert combinaciones(p1, cat) == [{n1: v, n2: None} for v in v1]
    # con 2 pisos: producto en el orden del catálogo, el primer parámetro varía más lento
    assert combinaciones(p2, cat) == [{n1: a, n2: b} for a in v1 for b in v2]


# grafos por programa con las alternativas simples y el cuarto de huéspedes opcional: min 4 (great_room ×
# intercambio; sin sala), opt y max 8 (dos fusiones × intercambio)
GRAFOS = {"min": 4, "opt": 8, "max": 8}


def test_ejemplo_cuentas_y_diversidad(programa_huespedes_opcional, catalogo, alternativas_simples):
    cat = modelos.catalogo_desde_dict(catalogo, alternativas_simples)
    res = generar(modelos.programas_viables(programa_huespedes_opcional), cat)
    # grafos × implantaciones: (4 + 8 + 8) × 2 con 1 piso + (4 + 8 + 8) × 6 con 2 pisos
    assert res.candidatos == 160 and res.duplicados == [] and res.descartadas == []
    assert [p.puntaje for p, _ in res.elegidas] == sorted((p.puntaje for p, _ in res.elegidas), reverse=True)
    assert sum(len(e) for _, e in res.elegidas) == 24                           # 4 + 4 + 4 por número de pisos
    for p, elegidos in res.elegidas:
        assert len(elegidos) == min(cat.alternativas.n_max, GRAFOS[p.nivel])     # n_max cuenta grafos distintos
        assert elegidos[0].alternativas == () and elegidos[0].orden == 0          # empieza por el base
        assert len({c.alternativas for c in elegidos}) == len(elegidos)          # una variante por grafo
        assert len({c.firma_implantacion() for c in elegidos}) >= 2


def test_n_max_nunca_se_pasa(programa_huespedes_opcional, catalogo, alternativas_simples):
    progs = modelos.programas_viables(programa_huespedes_opcional)
    for n in (1, 2, 3, 10, 30):
        res = generar(progs, _cat(catalogo, alternativas_simples, n_max=n))
        for p, elegidos in res.elegidas:
            assert len(elegidos) == min(n, GRAFOS[p.nivel])
    res = generar(progs, _cat(catalogo, alternativas_simples, n_max=10))
    p2opt = next(e for p, e in res.elegidas if p.id.endswith("p2-opt"))
    assert len({c.alternativas for c in p2opt}) == 8


def test_distancia():
    class C:
        def __init__(self, alt, imp):
            self.alternativas, self.implantacion = alt, imp
    a = C((), {"x": "u", "y": "s"})
    b = C(("f", "g"), {"x": "v", "y": "s"})
    assert distancia(a, b) == 3 and distancia(b, a) == 3 and distancia(a, a) == 0


def _variante_igual_en_fusion(programa_d, catalogo_d, alternativas_d):
    """Otro programa cuyo base difiere, pero que coincide con el original tras la 2.ª fusión."""
    fusion = alternativas_d["fusiones"][1]
    a_t, b_t = fusion["tipos"]
    d = copy.deepcopy(programa_por_id(programa_d, "p2-opt"))
    otro = copy.deepcopy(d)
    otro["id"] = "otro-p2-opt"
    otro["puntaje"] = d["puntaje"] - 10
    ea = next(e for e in otro["espacios"] if e["tipo"] == a_t)
    eb = next(e for e in otro["espacios"] if e["tipo"] == b_t)
    ea["area_m2"] -= 3.0
    eb["area_m2"] += 3.0                       # misma suma: la fusión da el mismo espacio
    return d, otro


def test_dedup_global_no_quita_cupos(programa, catalogo, alternativas_simples):
    d, otro = _variante_igual_en_fusion(programa, catalogo, alternativas_simples)
    cat = modelos.catalogo_desde_dict(catalogo, alternativas_simples)
    res = generar([modelos.programa_desde_dict(x) for x in (otro, d)], cat)
    assert res.candidatos == 48
    # chocan los candidatos con la 2.ª fusión (sola o con la 1.ª): 2 grafos × 6 implantaciones
    assert len(res.duplicados) == 12
    assert all(x["variante_candidata"].startswith("otro-") for x in res.duplicados)
    assert all(x["igual_a"].startswith(d["id"]) for x in res.duplicados)
    perdedor = next(e for p, e in res.elegidas if p.id == "otro-p2-opt")
    ganador = next(e for p, e in res.elegidas if p.id == d["id"])
    assert len(ganador) == 4 and len(perdedor) == 2           # el perdedor se queda con sus grafos no repetidos
    f1 = cat.alternativas.fusiones[1].id
    assert all(f1 not in c.alternativas for c in perdedor)
    # `igual_a` es siempre el id de candidato; `igual_a_variante`, el id de variante si quedó elegido
    assert all(x["igual_a"].startswith(f"{d['id']}-c") for x in res.duplicados)
    elegidas = {f"{p.id}-v{n}" for p, e in res.elegidas for n in range(1, len(e) + 1)}
    assert any(x["igual_a_variante"] in elegidas for x in res.duplicados)
    assert all(x["igual_a_variante"] is None or x["igual_a_variante"] in elegidas for x in res.duplicados)


def test_gana_el_de_menos_cambios(programa, catalogo, alternativas_simples):
    """Un programa ya fusionado (0 cambios) le gana al candidato fusionado de otro de más puntaje."""
    cat = modelos.catalogo_desde_dict(catalogo, alternativas_simples)
    a = modelos.programa_desde_dict(programa_por_id(programa, "p1-min"))
    est = aplicar_fusion(estado_inicial(a), cat.alternativas.fusiones[0]).estado     # p1-min: aplica great_room
    b = replace(a, id="ya-fusionado", puntaje=a.puntaje - 50, espacios=est.espacios, relaciones=est.relaciones)
    res = generar([a, b], cat)
    assert len(res.duplicados) == 2                       # 1 grafo × 2 implantaciones
    assert all(x["variante_candidata"].startswith(a.id) for x in res.duplicados)
    assert all(x["igual_a"].startswith("ya-fusionado") for x in res.duplicados)
    sel_a = next(e for p, e in res.elegidas if p is a)
    assert len(sel_a) == 1 and sel_a[0].alternativas == ()       # su único grafo propio: el base


def test_colision_de_hash_en_candidatos(programa_huespedes_opcional, catalogo, alternativas_simples):
    cat = modelos.catalogo_desde_dict(catalogo, alternativas_simples)
    res = generar(modelos.programas_viables(programa_huespedes_opcional), cat, clave=lambda g: "ffffffffffff")
    assert res.candidatos == 160 and res.duplicados == []
    assert sum(len(e) for _, e in res.elegidas) == 24


def test_determinista(programa, catalogo, alternativas_simples):
    cat = modelos.catalogo_desde_dict(catalogo, alternativas_simples)
    progs = modelos.programas_viables(programa)
    a = [(p.id, [(c.orden, c.clave) for c in e]) for p, e in generar(progs, cat).elegidas]
    b = [(p.id, [(c.orden, c.clave) for c in e]) for p, e in generar(list(reversed(progs)), cat).elegidas]
    assert a == b
