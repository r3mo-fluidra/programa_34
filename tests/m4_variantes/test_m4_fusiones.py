import pytest

from programa_34.m4_variantes import modelos
from programa_34.m4_variantes.alternativas import Aplicada, Descarte, aplicar_fusion, estado_inicial, grafos_de_programa

from apoyo_m4 import marcar_opcionales, programa_por_id


def _modelos(programa_d, catalogo_d, alternativas_d, sufijo):
    return modelos.programa_desde_dict(programa_por_id(programa_d, sufijo)), modelos.catalogo_desde_dict(catalogo_d, alternativas_d)


def _fusion(cat, i):
    return cat.alternativas.fusiones[i]


def _rels(estado, nodo):
    return {(b if a == nodo else a): r for a, b, r in estado.relaciones if nodo in (a, b)}


# E2-D7: la sala (prioridad 4) solo entra en max; opt ya no la tiene (era 4 y 8 grafos en opt)
@pytest.mark.parametrize("sufijo, n", [("p1-min", 2), ("p1-opt", 2), ("p1-max", 4),
                                       ("p2-min", 2), ("p2-opt", 2), ("p2-max", 4)])
def test_grafos_del_ejemplo(programa_visitas, catalogo, alternativas_simples, sufijo, n):
    """min y opt: sin sala (con hijos es opcional, entra solo en max) solo aplica great_room; max: también sala_comedor.

    Con visitas, el cuarto de huéspedes lo pide el brief: su intercambio se descarta por núcleo."""
    p, cat = _modelos(programa_visitas, catalogo, alternativas_simples, sufijo)
    grafos, descartadas = grafos_de_programa(p, cat)
    i1 = cat.alternativas.intercambios[1]
    assert len(grafos) == n
    assert descartadas == [{"programa": p.id, "alternativa": i1.id,
                            "motivo": f"{i1.de} lo pide el brief (está en el núcleo del programa)"}]
    assert grafos[0].alternativas == () and grafos[0].cambios == ()
    f0, f1 = (f.id for f in cat.alternativas.fusiones)
    if n == 4:
        assert [g.alternativas for g in grafos] == [(), (f0,), (f1,), (f0, f1)]


@pytest.mark.parametrize("sufijo, n", [("p1-min", 4), ("p1-opt", 4), ("p1-max", 8),
                                       ("p2-min", 4), ("p2-opt", 4), ("p2-max", 8)])
def test_grafos_del_ejemplo_con_huespedes_opcional(programa_huespedes_opcional, catalogo, alternativas_simples,
                                                    sufijo, n):
    """Con el cuarto de huéspedes opcional, su intercambio se combina con las fusiones."""
    p, cat = _modelos(programa_huespedes_opcional, catalogo, alternativas_simples, sufijo)
    grafos, descartadas = grafos_de_programa(p, cat)
    assert len(grafos) == n and descartadas == []
    f0, f1 = (f.id for f in cat.alternativas.fusiones)
    i1 = cat.alternativas.intercambios[1].id
    if n == 4:
        assert [g.alternativas for g in grafos] == [(), (f0,), (i1,), (f0, i1)]
    else:
        assert [g.alternativas for g in grafos] == [(), (f0,), (f1,), (i1,), (f0, f1), (f0, i1), (f1, i1),
                                                    (f0, f1, i1)]


def test_fusion_conserva_area_y_relaciones_externas(programa, catalogo, alternativas_simples):
    p, cat = _modelos(programa, catalogo, alternativas_simples, "p2-opt")
    f = _fusion(cat, 0)
    ini = estado_inicial(p)
    r = aplicar_fusion(ini, f)
    assert isinstance(r, Aplicada)
    est = r.estado
    partes = [next(e for e in ini.espacios if e.tipo == t) for t in f.tipos]
    nuevo = next(e for e in est.espacios if e.tipo == f.en)
    assert nuevo.id == f"{f.en}_1"
    assert nuevo.area_m2 == pytest.approx(sum(x.area_m2 for x in partes))
    assert sum(e.area_m2 for e in est.espacios) == pytest.approx(sum(e.area_m2 for e in ini.espacios))
    assert (nuevo.zona, nuevo.lado_min_m, nuevo.paso) == (f.zona, f.lado_min_m, f.paso)
    assert nuevo.planta == partes[0].planta and nuevo.computa_util
    assert est.util_m2 == pytest.approx(ini.util_m2)
    assert len(est.espacios) == len(ini.espacios) - 1
    # las externas pasan al fusionado (una por vecino, con la precedencia D3); la interna desaparece
    por_vecino = {}
    for x in partes:
        for v, rel in _rels(ini, x.id).items():
            if v not in {y.id for y in partes}:
                por_vecino.setdefault(v, set()).add(rel)
    esperadas = {v: next(r for r in ("directa", "negativa", "indirecta") if r in rels) for v, rels in por_vecino.items()}
    assert _rels(est, nuevo.id) == esperadas
    ids = {e.id for e in est.espacios}
    assert all(a in ids and b in ids for a, b, _ in est.relaciones)
    assert r.cambio == {"alternativa": f.id, "fusionar": [x.id for x in partes], "en": nuevo.id, "area_m2": nuevo.area_m2,
                        "planta": nuevo.planta, "cubre": list(f.tipos)}
    assert nuevo.cubre == tuple(f.tipos)


def test_dos_fusiones_juntas(programa, catalogo, alternativas_simples):
    p, cat = _modelos(programa, catalogo, alternativas_simples, "p2-max")
    grafos, _ = grafos_de_programa(p, cat)
    f0, f1 = (f.id for f in cat.alternativas.fusiones)
    ambas = next(g for g in grafos if g.alternativas == (f0, f1))
    assert len(ambas.cambios) == 2
    ini = estado_inicial(p)
    assert sum(e.area_m2 for e in ambas.estado.espacios) == pytest.approx(sum(e.area_m2 for e in ini.espacios))
    nuevos = [c["en"] for c in ambas.cambios]
    assert _rels(ambas.estado, nuevos[0]).get(nuevos[1]) == "directa"


def test_d1_pisos_distintos(programa_visitas, catalogo, alternativas_simples):
    # E2-D7: p2-max (era p2-opt), que es el que tiene sala y deja aplicar sala_comedor
    d = marcar_opcionales(programa_por_id(programa_visitas, "p2-max"), "dorm_huespedes")   # solo se descarta la fusión
    cat = modelos.catalogo_desde_dict(catalogo, alternativas_simples)
    f = _fusion(cat, 0)
    next(e for e in d["espacios"] if e["tipo"] == f.tipos[1])["planta"] = 2
    p = modelos.programa_desde_dict(d)
    r = aplicar_fusion(estado_inicial(p), f)
    assert isinstance(r, Descarte) and "pisos distintos" in r.motivo
    grafos, descartadas = grafos_de_programa(p, cat)
    assert len(grafos) == 4                    # base, sala_comedor, intercambio y ambos; nada con great_room
    assert all(f.id not in g.alternativas for g in grafos)
    assert descartadas == [{"programa": p.id, "alternativa": f.id, "motivo": r.motivo}]


def test_d2_varias_unidades(programa, catalogo, alternativas_simples):
    d = programa_por_id(programa, "p2-opt")
    cat = modelos.catalogo_desde_dict(catalogo, alternativas_simples)
    f = _fusion(cat, 0)
    original = next(e for e in d["espacios"] if e["tipo"] == f.tipos[1])
    d["espacios"].append(dict(original, id=f"{f.tipos[1]}_2"))
    p = modelos.programa_desde_dict(d)
    r = aplicar_fusion(estado_inicial(p), f)
    assert isinstance(r, Descarte) and "exactamente una unidad" in r.motivo


def test_falta_un_tipo_no_aplica_ni_se_descarta(programa, catalogo, alternativas_simples):
    p, cat = _modelos(programa, catalogo, alternativas_simples, "p1-min")     # sin sala: sala_comedor no aplica
    assert aplicar_fusion(estado_inicial(p), _fusion(cat, 1)) is None


def test_d3_directa_contra_negativa(programa, catalogo, alternativas_simples):
    d = programa_por_id(programa, "p2-opt")
    cat = modelos.catalogo_desde_dict(catalogo, alternativas_simples)
    f = _fusion(cat, 0)
    a_id = next(e["id"] for e in d["espacios"] if e["tipo"] == f.tipos[0])
    b_id = next(e["id"] for e in d["espacios"] if e["tipo"] == f.tipos[1])
    # un vecino que tiene negativa con una parte; se le da directa con la otra
    vecino = next((b if a == a_id else a) for a, b, r in d["relaciones"] if a_id in (a, b) and r == "negativa")
    assert vecino != b_id
    d["relaciones"].append([b_id, vecino, "directa"])
    r = aplicar_fusion(estado_inicial(modelos.programa_desde_dict(d)), f)
    assert isinstance(r, Descarte) and r.motivo.startswith("relaciones en conflicto")


def test_d3_precedencias(programa, catalogo, alternativas_simples):
    d = programa_por_id(programa, "p2-opt")
    cat = modelos.catalogo_desde_dict(catalogo, alternativas_simples)
    f = _fusion(cat, 0)
    a_id, b_id = (next(e["id"] for e in d["espacios"] if e["tipo"] == t) for t in f.tipos[:2])
    # dos vecinos nuevos en el mismo piso, indirectos con una parte
    base = next(e for e in d["espacios"] if e["id"] == a_id)
    v1, v2 = "vecino_1", "vecino_2"
    d["espacios"] += [dict(base, id=v1, tipo="closet_abrigos"), dict(base, id=v2, tipo="closet_abrigos")]
    d["relaciones"] += [[a_id, v1, "indirecta"], [a_id, v2, "indirecta"]]
    d["relaciones"] += [[b_id, v1, "directa"], [b_id, v2, "negativa"]]
    r = aplicar_fusion(estado_inicial(modelos.programa_desde_dict(d)), f)
    assert isinstance(r, Aplicada)
    rels = _rels(r.estado, f"{f.en}_1")
    # D3/D15: directa > negativa > indirecta (negativa es una restricción; indirecta, una preferencia)
    assert rels[v1] == "directa" and rels[v2] == "negativa"
