import copy
from collections import Counter
from dataclasses import replace

import pytest

from programa_34.m4_variantes import modelos
from programa_34.m4_variantes.alternativas import aplicar_fusion, estado_inicial
from programa_34.m4_variantes.implantacion import opciones
from programa_34.m4_variantes.motor import generar
from programa_34.m4_variantes.evaluacion import distancia_wl
from programa_34.m4_variantes.grafo import clave_grafo, con_fachadas, grafo_de_programa
from programa_34.m4_variantes.seleccion import distancia, rasgos_distintos

from apoyo_m4 import candidatos_elegidos, programa_por_id


def _cat(catalogo_d, alternativas_d, **alt):
    a = copy.deepcopy(alternativas_d)
    a.update(alt)
    return modelos.catalogo_desde_dict(catalogo_d, a)


def _estar_mayor(p, cat):
    """El espacio que une el eje social_hacia: el mayor del grupo estar en el piso 1."""
    return max((e for e in p.espacios if e.planta == 1 and cat.tipos[e.tipo].grupo == "estar"),
               key=lambda e: (e.area_m2, e.id)).id


def _pares(ops):
    """(implantación, fachadas) de cada opción: lo que fija la forma del grafo."""
    return [(o.implantacion, o.fachadas) for o in ops]


def test_implantacion_segun_pisos(programa, catalogo, alternativas_simples):
    cat = modelos.catalogo_desde_dict(catalogo, alternativas_simples)
    ejes = alternativas_simples["implantacion"]["ejes"]
    (n1, e1), (n2, e2) = ejes.items()
    v1, v2 = e1["valores"], e2["valores"]
    p1 = modelos.programa_desde_dict(programa_por_id(programa, "p1-opt"))
    p2 = modelos.programa_desde_dict(programa_por_id(programa, "p2-opt"))
    # con 1 piso no hay escalera: el eje vale None, no multiplica y no agrega fachada
    estar = _estar_mayor(p1, cat)
    assert _pares(opciones(p1.espacios, cat)) == [({n1: v, n2: None}, ((estar, v),)) for v in v1]
    # con 2 pisos: producto en el orden del catálogo, el primer eje varía más lento; se une la fila del piso 1
    estar = _estar_mayor(p2, cat)
    esc = next(e.id for e in p2.espacios if e.tipo == "escalera" and e.planta == 1)
    assert _pares(opciones(p2.espacios, cat)) == [({n1: a, n2: b}, tuple(sorted(((estar, a), (esc, b)))))
                                               for a in v1 for b in v2]


def test_eje_sin_espacio_que_unir_vale_none(programa, catalogo, alternativas_simples):
    """Un eje cuyo tipo no está en el programa (sin espacio en el piso 1) vale None y no multiplica."""
    alternativas_simples["implantacion"]["ejes"]["vacio"] = {"une": "loft", "valores": ["via", "fondo"]}
    cat = modelos.catalogo_desde_dict(catalogo, alternativas_simples)
    p1 = modelos.programa_desde_dict(programa_por_id(programa, "p1-opt"))
    combos = _pares(opciones(p1.espacios, cat))
    assert len(combos) == 2 and all(imp["vacio"] is None and imp["escalera"] is None for imp, _ in combos)
    assert all(len(fachadas) == 1 for _, fachadas in combos)


def test_mismos_espacios_en_fachada_misma_clave(programa, catalogo, alternativas_simples):
    """Dos implantaciones distintas que dejan los mismos espacios en las mismas fachadas son el mismo grafo:
    misma clave con fachadas y, en la deduplicación global, la segunda es duplicado de la primera."""
    alternativas_simples["fusiones"], alternativas_simples["intercambios"] = [], []
    alternativas_simples["implantacion"]["ejes"] = {
        "social_hacia": {"une": "estar", "valores": ["via", "fondo"]},
        "familia_hacia": {"une": "sala_familiar", "valores": ["via", "fondo"]}}
    cat = modelos.catalogo_desde_dict(catalogo, alternativas_simples)
    p = modelos.programa_desde_dict(programa_por_id(programa, "p1-min"))    # su único estar: la sala familiar
    combos = _pares(opciones(p.espacios, cat))
    por_imp = {tuple(imp.values()): fachadas for imp, fachadas in combos}
    assert por_imp[("via", "fondo")] == por_imp[("fondo", "via")]           # mismos espacios en fachada
    assert por_imp[("via", "via")] != por_imp[("via", "fondo")]
    g = grafo_de_programa(p, cat.alternativas.redondeo_area_hash_m2)
    claves = {imp: clave_grafo(con_fachadas(g, f)) for imp, f in por_imp.items()}
    assert claves[("via", "fondo")] == claves[("fondo", "via")]
    assert len(set(claves.values())) == 3
    res = generar([p], cat)
    assert res.candidatos == 4
    assert [(x["variante_candidata"], x["igual_a"]) for x in res.duplicados] == [(f"{p.id}-c3", f"{p.id}-c2")]


# grafos por programa con las alternativas simples y el cuarto de huéspedes opcional: min y opt 4 (great_room ×
# intercambio; sin sala), max 8 (dos fusiones × intercambio). E2-D7: la sala solo entra en max (opt era 8)
GRAFOS = {"min": 4, "opt": 4, "max": 8}
IMPLANTACIONES = {1: 2, 2: 6}           # social_hacia × escalera (sin escalera con 1 piso)


def test_ejemplo_cuentas_y_diversidad(programa_huespedes_opcional, catalogo, alternativas_simples):
    cat = modelos.catalogo_desde_dict(catalogo, alternativas_simples)
    res = generar(modelos.programas_viables(programa_huespedes_opcional), cat)
    # grafos × implantaciones: (4 + 4 + 8) × 2 con 1 piso + (4 + 4 + 8) × 6 con 2 pisos (E2-D7: era 160)
    assert res.candidatos == 128 and res.duplicados == [] and res.descartadas == []
    assert res.grafos == {p.id: GRAFOS[p.nivel] for p, _ in candidatos_elegidos(res)}
    assert [p.puntaje for p, _ in candidatos_elegidos(res)] == sorted((p.puntaje for p, _ in candidatos_elegidos(res)), reverse=True)
    assert sum(len(e) for _, e in candidatos_elegidos(res)) == 24                           # 6 programas × n_max 4
    for p, elegidos in candidatos_elegidos(res):
        assert len(elegidos) == cat.alternativas.n_max
        # D16: empieza por el programa base (sin cambios) en su implantación de mayor puntaje
        assert elegidos[0].alternativas == ()
        assert elegidos[0].puntaje == pytest.approx(max(c.puntaje for c in elegidos if not c.alternativas))
        assert len({c.alternativas for c in elegidos}) == len(elegidos)          # con umbral 0, grafos distintos
        assert len({c.firma_implantacion() for c in elegidos}) >= 2


def test_n_max_nunca_se_pasa(programa_huespedes_opcional, catalogo, alternativas_simples):
    """Con umbral 0 todo candidato distinto entra: se llena n_max o se agotan los candidatos del programa
    (grafos × implantaciones). Una vez agotados los grafos, MMR repite grafo con otra implantación."""
    progs = modelos.programas_viables(programa_huespedes_opcional)
    for n in (1, 2, 3, 10, 30):
        res = generar(progs, _cat(catalogo, alternativas_simples, n_max=n))
        for p, elegidos in candidatos_elegidos(res):
            assert len(elegidos) == min(n, GRAFOS[p.nivel] * IMPLANTACIONES[p.pisos])
            assert len({(c.alternativas, c.firma_implantacion()) for c in elegidos}) == len(elegidos)
    res = generar(progs, _cat(catalogo, alternativas_simples, n_max=10))
    # E2-D7: p2-max (era p2-opt), el que tiene los 8 grafos
    p2max = next(e for p, e in candidatos_elegidos(res) if p.id.endswith("p2-max"))
    assert len({c.alternativas for c in p2max}) == 8                       # antes de repetir, todos los grafos
    assert len({c.alternativas for c in p2max[:8]}) == 8


def test_umbral_limita_la_seleccion(programa_huespedes_opcional, catalogo, alternativas_simples):
    """Con un umbral alto un programa recibe menos de n_max: solo entran los que superan la distancia."""
    progs = modelos.programas_viables(programa_huespedes_opcional)
    res = generar(progs, _cat(catalogo, alternativas_simples, n_max=30,
                              diversidad={"umbral": 0.3, "peso_rasgos": 0.1, "peso_diversidad": 0.5,
                                          "iteraciones_wl": 2}))
    for p, elegidos in candidatos_elegidos(res):
        assert 1 <= len(elegidos) < GRAFOS[p.nivel] * IMPLANTACIONES[p.pisos]
        assert all(distancia(a, b) >= 0.3 - 1e-9 for i, a in enumerate(elegidos) for b in elegidos[:i])


class _Ev:
    def __init__(self, huella):
        self.huella_wl = Counter(huella)


class _C:
    """Lo que `distancia` lee de un Candidato: alternativas, implantación y la huella WL de su evaluación."""

    def __init__(self, alt, imp, huella):
        self.alternativas, self.implantacion, self.evaluacion = alt, imp, _Ev(huella)


def test_distancia():
    a = _C((), {"x": "u", "y": "s"}, {"h1": 2, "h2": 1})
    b = _C(("f", "g"), {"x": "v", "y": "s"}, {"h1": 1, "h3": 1})
    # rasgos: 2 alternativas + 1 eje distintos; WL: común 1, unión 3 + 2 - 1 = 4 -> 1 - 1/4
    assert rasgos_distintos(a, b) == rasgos_distintos(b, a) == 3
    assert distancia_wl(a.evaluacion.huella_wl, b.evaluacion.huella_wl) == pytest.approx(0.75)
    assert distancia(a, b) == pytest.approx(0.75 + 0.3) and distancia(b, a) == pytest.approx(0.75 + 0.3)
    assert distancia(a, b, peso_rasgos=0) == pytest.approx(0.75)
    assert distancia(a, b, peso_rasgos=1) == pytest.approx(3.75)
    assert distancia(a, a) == 0


def _variante_igual_en_fusion(programa_d, catalogo_d, alternativas_d):
    """Otro programa cuyo base difiere, pero que coincide con el original tras la 2.ª fusión."""
    fusion = alternativas_d["fusiones"][1]
    a_t, b_t = fusion["tipos"]
    d = copy.deepcopy(programa_por_id(programa_d, "p2-max"))   # E2-D7: p2-max (era p2-opt), el que tiene sala
    otro = copy.deepcopy(d)
    otro["id"] = "otro-p2-max"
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
    perdedor = next(e for p, e in candidatos_elegidos(res) if p.id == "otro-p2-max")
    ganador = next(e for p, e in candidatos_elegidos(res) if p.id == d["id"])
    # el perdedor no pierde cupos: llena n_max con sus candidatos no repetidos (2 grafos × 6 implantaciones)
    assert len(ganador) == 4 and len(perdedor) == 4
    f1 = cat.alternativas.fusiones[1].id
    assert all(f1 not in c.alternativas for c in perdedor)
    assert {c.alternativas for c in perdedor} <= {(), (cat.alternativas.fusiones[0].id,)}
    # `igual_a` es siempre el id de candidato; `igual_a_variante`, el id de variante si quedó elegido
    assert all(x["igual_a"].startswith(f"{d['id']}-c") for x in res.duplicados)
    elegidas = {f"{p.id}-v{n}" for p, e in candidatos_elegidos(res) for n in range(1, len(e) + 1)}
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
    sel_a = next(e for p, e in candidatos_elegidos(res) if p is a)
    # su único grafo propio es el base: sus dos implantaciones
    assert len(sel_a) == 2 and all(c.alternativas == () for c in sel_a)


def test_colision_de_hash_en_candidatos(programa_huespedes_opcional, catalogo, alternativas_simples):
    cat = modelos.catalogo_desde_dict(catalogo, alternativas_simples)
    res = generar(modelos.programas_viables(programa_huespedes_opcional), cat, clave=lambda g: "ffffffffffff")
    assert res.candidatos == 128 and res.duplicados == []          # E2-D7: era 160 (opt ya no tiene sala)
    assert sum(len(e) for _, e in candidatos_elegidos(res)) == 24


def test_determinista(programa, catalogo, alternativas_simples):
    cat = modelos.catalogo_desde_dict(catalogo, alternativas_simples)
    progs = modelos.programas_viables(programa)
    a = [(p.id, [(c.orden, c.clave) for c in e]) for p, e in candidatos_elegidos(generar(progs, cat))]
    b = [(p.id, [(c.orden, c.clave) for c in e]) for p, e in candidatos_elegidos(generar(list(reversed(progs)), cat))]
    assert a == b


def test_grafo_sin_implantacion_que_quepa_va_a_descartadas(programa, catalogo, alternativas_simples):
    """Un grafo válido al que no le cabe ninguna implantación en el lote deja una fila en `descartadas`: el great
    room de p1-min (26 m², lado √(26/2) ≈ 3,6 m) no cabe al frente de un lote de 3,5 m donde la sala familiar
    (3,4 m) sí."""
    from dataclasses import replace
    from programa_34.m4_variantes.candidatos import candidatos_de_programa
    alternativas_simples["implantacion"] = {"fachadas": ["via"], "frente": "via", "fijas": {"estar": "via"},
                                            "ejes": {}}
    cat = replace(modelos.catalogo_desde_dict(catalogo, alternativas_simples), ancho_util_m=3.5)
    p = modelos.programa_desde_dict(programa_por_id(programa, "p1-min"))
    cands, descartadas, advertencias = candidatos_de_programa(p, cat, 0.5)
    assert {c.alternativas for c in cands} == {()} and advertencias == []
    assert descartadas == [{"programa": p.id, "alternativa": "great_room",
                            "motivo": "ninguna implantación cabe en el ancho útil del lote"}]
