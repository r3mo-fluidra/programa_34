"""Evaluación de grafos candidatos (reglas duras, puntaje), reubicaciones, contigüidad de fusiones y MMR."""
from collections import Counter
from itertools import combinations

import networkx as nx
import pytest

from programa_34.m4_variantes import modelos
from programa_34.m4_variantes.alternativas import (Aplicada, Descarte, aplicar_fusion, aplicar_reubicacion,
                                                   estado_inicial)
from programa_34.m4_variantes.evaluacion import (afinidad, fallas_de_recorridos, fallas_estructurales,
                                                 grafo_puertas)
from programa_34.m4_variantes.modelos import Espacio, Recorrido, Reubicacion
from programa_34.m4_variantes.seleccion import distancia, seleccionar_diversos

from apoyo_m4 import programa_por_id


def _espacio(i, planta=1, tipo=None):
    return Espacio(id=i, tipo=tipo or i, zona="social", area_m2=10.0, planta=planta, lado_min_m=3.0,
                   paso="atravesable", computa_util=True)


def _fusion(alternativas_d, fid):
    f = next(x for x in alternativas_d["fusiones"] if x["id"] == fid)
    return modelos.Fusion(id=f["id"], tipos=tuple(f["tipos"]), en=f["en"], zona=f["zona"],
                          lado_min_m=f["lado_min_m"], paso=f["paso"])


# --- Reglas duras ------------------------------------------------------------------------

def test_k5_en_directa_no_es_planar():
    espacios = [_espacio(x) for x in "abcde"]
    k5 = [(a.id, b.id, "directa") for a, b in combinations(espacios, 2)]
    assert "planaridad piso 1" in fallas_estructurales(espacios, k5)
    # sin una arista ya es planar; y en `indirecta` no cuenta para la planaridad (no es una puerta)
    assert fallas_estructurales(espacios, k5[1:]) == {}
    assert fallas_estructurales(espacios, [(a, b, "indirecta") for a, b, _ in k5]) == {}


def test_piso_partido_no_es_conexo():
    espacios = [_espacio("a"), _espacio("b"), _espacio("c"), _espacio("d", planta=2), _espacio("e", planta=2)]
    rel = [("a", "b", "directa"), ("d", "e", "indirecta")]
    fallas = fallas_estructurales(espacios, rel)
    assert set(fallas) == {"conexidad piso 1"} and "c" in fallas["conexidad piso 1"]
    # `indirecta` sí cuenta para la conexidad; una negativa no
    assert fallas_estructurales(espacios, rel + [("b", "c", "indirecta")]) == {}
    assert "conexidad piso 1" in fallas_estructurales(espacios, rel + [("b", "c", "negativa")])


def test_recorrido_garaje_cocina_en_2_pasos(programa):
    p = modelos.programa_desde_dict(programa_por_id(programa, "p1-min"))
    ids = {e.tipo: e.id for e in p.espacios}
    assert nx.shortest_path_length(grafo_puertas(p.espacios, p.relaciones), ids["garaje"], ids["cocina"]) == 2
    assert fallas_de_recorridos(p.espacios, p.relaciones, [Recorrido("garaje", "cocina", 2)]) == {}
    fallas = fallas_de_recorridos(p.espacios, p.relaciones, [Recorrido("garaje", "cocina", 1)])
    assert list(fallas) == ["recorrido garaje->cocina"] and "en 2 paso(s)" in fallas["recorrido garaje->cocina"]
    # sin la puerta mudroom-cocina ya no hay camino por puertas
    sin = tuple(r for r in p.relaciones if {r[0], r[1]} != {ids["mudroom"], ids["cocina"]})
    fallas = fallas_de_recorridos(p.espacios, sin, [Recorrido("garaje", "cocina", 2)])
    assert "ningún paso" in fallas["recorrido garaje->cocina"]
    # un recorrido con un tipo ausente no aplica
    assert fallas_de_recorridos(p.espacios, p.relaciones, [Recorrido("garaje", "loft", 1)]) == {}


# --- Puntaje -----------------------------------------------------------------------------

@pytest.mark.parametrize("fid", ["cocina_comedor", "great_room"])
def test_afinidad_sube_al_fusionar(programa, catalogo, alternativas, fid):
    """Sin la puerta comedor-sala familiar (el catálogo la pide directa) quedan a 2 pasos y la afinidad baja;
    la fusión deja el comedor a 1 paso (cocina_comedor) o a 0 (great_room) de la sala familiar."""
    cat = modelos.catalogo_desde_dict(catalogo, alternativas)
    d = programa_por_id(programa, "p1-min")
    tipo = {e["id"]: e["tipo"] for e in d["espacios"]}
    d["relaciones"] = [r for r in d["relaciones"] if {tipo[r[0]], tipo[r[1]]} != {"comedor", "sala_familiar"}]
    p = modelos.programa_desde_dict(d)
    inicial = estado_inicial(p)
    r = aplicar_fusion(inicial, _fusion(alternativas, fid))
    assert isinstance(r, Aplicada)
    antes = afinidad(inicial.espacios, inicial.relaciones, cat)
    despues = afinidad(r.estado.espacios, r.estado.relaciones, cat)
    assert 0 < antes < despues == 1.0


# --- Reubicaciones -----------------------------------------------------------------------

def test_reubicacion_arrastra_lo_que_va_en_su_misma_planta(programa, catalogo, alternativas):
    cat = modelos.catalogo_desde_dict(catalogo, alternativas)
    p = modelos.programa_desde_dict(programa_por_id(programa, "p2-opt"))
    r = aplicar_reubicacion(estado_inicial(p), Reubicacion("dorm_principal", 1), p, cat)
    assert isinstance(r, Aplicada)
    arrastrados = {t for t, x in cat.tipos.items() if x.misma_planta_que == "dorm_principal"}
    assert arrastrados == {"bano_principal", "vestier"}
    movidos = {e.id for e in p.espacios if e.tipo in arrastrados | {"dorm_principal"}}
    assert set(r.cambio["reubicar"]) == movidos and r.cambio["a_planta"] == 1
    assert all(e.planta == 1 for e in r.estado.espacios if e.id in movidos)
    area = sum(e.area_m2 for e in p.espacios if e.id in movidos)
    assert r.estado.util_por_piso[1] == pytest.approx(p.plantas[1].util_m2 + area)
    assert r.estado.util_por_piso[2] == pytest.approx(p.plantas[2].util_m2 - area)
    assert r.estado.util_m2 == pytest.approx(p.util_m2)
    # las relaciones de los movidos se rehacen con los vecinos de su piso nuevo
    planta = {e.id: e.planta for e in r.estado.espacios}
    for a, b, _ in r.estado.relaciones:
        if a in movidos or b in movidos:
            assert planta[a] == planta[b] == 1


def test_reubicacion_que_excede_la_capacidad_se_descarta(programa, catalogo, alternativas):
    cat = modelos.catalogo_desde_dict(catalogo, alternativas)
    d = programa_por_id(programa, "p2-opt")
    d["plantas"][1]["capacidad_util_m2"] = d["plantas"][1]["util_m2"] + 1.0
    p = modelos.programa_desde_dict(d)
    r = aplicar_reubicacion(estado_inicial(p), Reubicacion("dorm_principal", 1), p, cat)
    assert isinstance(r, Descarte) and "capacidad útil del piso 1" in r.motivo


def test_reubicacion_no_aplica_con_un_piso_ni_si_ya_esta(programa, catalogo, alternativas):
    cat = modelos.catalogo_desde_dict(catalogo, alternativas)
    p1 = modelos.programa_desde_dict(programa_por_id(programa, "p1-opt"))
    assert aplicar_reubicacion(estado_inicial(p1), Reubicacion("dorm_principal", 1), p1, cat) is None
    p2 = modelos.programa_desde_dict(programa_por_id(programa, "p2-opt"))
    assert aplicar_reubicacion(estado_inicial(p2), Reubicacion("garaje", 1), p2, cat) is None


# --- Fusiones contiguas ------------------------------------------------------------------

def test_fusion_no_contigua_se_descarta(programa, alternativas):
    d = programa_por_id(programa, "p1-min")
    tipo = {e["id"]: e["tipo"] for e in d["espacios"]}
    for r in d["relaciones"]:
        if {tipo[r[0]], tipo[r[1]]} == {"cocina", "comedor"}:
            r[2] = "indirecta"                  # cerca, pero con un recinto de paso de por medio
    p = modelos.programa_desde_dict(d)
    r = aplicar_fusion(estado_inicial(p), _fusion(alternativas, "cocina_comedor"))
    assert isinstance(r, Descarte) and "no contiguas" in r.motivo
    # great_room sigue siendo contigua: cocina y comedor se unen a través de la sala familiar
    assert isinstance(aplicar_fusion(estado_inicial(p), _fusion(alternativas, "great_room")), Aplicada)


# --- Selección MMR -----------------------------------------------------------------------

class _Ev:
    def __init__(self, huella, puntaje):
        self.huella_wl, self.puntaje = Counter(huella), puntaje


class _P:
    id = "p"


class _C:
    """Lo que lee la selección de un Candidato: id, orden, alternativas, implantación, programa y evaluación."""

    def __init__(self, orden, alternativas, huella, puntaje):
        self.orden, self.alternativas, self.implantacion = orden, alternativas, {}
        self.id, self.programa = f"p-c{orden + 1}", _P()
        self.evaluacion = _Ev(huella, puntaje)

    @property
    def puntaje(self):
        return self.evaluacion.puntaje


def _candidatos(base=False):
    # a y b casi iguales (distancia 1/3, o 1/3 + 0.1 si a es el base); c y d muy distintos de a.
    # Sin base, la selección empieza por el de mayor puntaje; con base, por el base (D16).
    return [_C(0, () if base else ("f",), {"x": 2, "y": 1}, 80.0),
            _C(1, ("f",), {"x": 2, "y": 1, "z": 1}, 95.0),
            _C(2, ("g",), {"p": 1, "q": 1}, 70.0),
            _C(3, ("h",), {"r": 3}, 60.0)]


def test_mmr_empieza_por_el_base():
    """D16: la v1 es el programa sin cambios aunque otro puntúe más; el resto sigue por MMR."""
    cands = _candidatos(base=True)
    elegidos = seleccionar_diversos(cands, n_max=10, umbral=0.5)
    # b puntúa más que el base, pero queda a 1/3 + 0.1 < 0.5 de él: no entra
    assert elegidos[0] is cands[0] and cands[1] not in elegidos and len(elegidos) == 3
    assert all(distancia(x, y) >= 0.5 for x, y in combinations(elegidos, 2))
    assert seleccionar_diversos(cands, n_max=1) == [cands[0]]


def test_mmr_respeta_el_umbral():
    cands = _candidatos()
    todos = seleccionar_diversos(cands, n_max=10, umbral=0.0)
    assert len(todos) == 4 and todos[0] is cands[1]                  # empieza por el de mayor puntaje
    elegidos = seleccionar_diversos(cands, n_max=10, umbral=0.5)
    assert elegidos[0] is cands[1] and cands[0] not in elegidos       # a queda a < 0.5 de b
    assert len(elegidos) == 3
    assert all(distancia(x, y) >= 0.5 for x, y in combinations(elegidos, 2))
    # n_max corta antes; un umbral imposible deja solo el primero
    assert len(seleccionar_diversos(cands, n_max=2, umbral=0.5)) == 2
    assert seleccionar_diversos(cands, n_max=10, umbral=5.0) == [cands[1]]
    assert seleccionar_diversos([], n_max=4) == [] and seleccionar_diversos(cands, n_max=0) == []


def test_mmr_peso_diversidad():
    """Con peso_diversidad 0 manda el puntaje; con 1, la distancia a lo ya elegido."""
    cands = _candidatos()
    por_puntaje = seleccionar_diversos(cands, n_max=4, peso_diversidad=0.0)
    assert [c.orden for c in por_puntaje] == [1, 0, 2, 3]
    por_distancia = seleccionar_diversos(cands, n_max=2, peso_diversidad=1.0)
    assert por_distancia[1] in (cands[2], cands[3])


# --- v2.1: implantación en el lote, privacidad, puntaje, piso habitable --------------------

def test_implantacion_respeta_holgura_y_frente(programa, catalogo, alternativas):
    """H2: sin ancho útil todo vale; con 12,2 m el garaje lateral (lado + 7,3 m de maniobra) no cabe; con un
    ancho menor que lo que da al frente no queda ninguna opción."""
    from dataclasses import replace
    from programa_34.m4_variantes.implantacion import opciones
    cat = modelos.catalogo_desde_dict(catalogo, alternativas)
    p = modelos.programa_desde_dict(programa_por_id(programa, "p1-min"))
    libres = opciones(p.espacios, cat)
    assert {o.implantacion["garaje"] for o in libres} == {"via", "lateral"}
    en_lote = opciones(p.espacios, replace(cat, ancho_util_m=12.2))
    assert en_lote and {o.implantacion["garaje"] for o in en_lote} == {"via"}
    assert all(0 <= o.preferencia <= 1 for o in en_lote)
    assert opciones(p.espacios, replace(cat, ancho_util_m=2.0)) == []


def _zona(e, zona, area=None):
    return Espacio(**{**e.__dict__, "zona": zona, "area_m2": area or e.area_m2})


def test_privacidad_es_gradiente_de_profundidad():
    """D13: lo privado más profundo que lo social, en pasos desde el acceso (directa 1, indirecta 2), con los pares
    ponderados por área; empate = medio; sin acceso, privados o sociales, None."""
    from programa_34.m4_variantes.evaluacion import privacidad
    sala, ent, dorm = _espacio("sala"), _espacio("entrada"), _zona(_espacio("dorm"), "privado")
    acceso = ("entrada",)
    assert privacidad([sala, ent], [("sala", "entrada", "directa")], acceso) is None        # sin privados
    assert privacidad([sala, dorm, ent], [("sala", "dorm", "directa")], ()) is None          # sin acceso
    en_fila = [("entrada", "sala", "directa"), ("sala", "dorm", "directa")]
    assert privacidad([sala, dorm, ent], en_fila, acceso) == 1.0
    assert privacidad([sala, dorm, ent], [("entrada", "dorm", "directa"), ("entrada", "sala", "indirecta")],
                      acceso) == 0.0
    assert privacidad([sala, dorm, ent], [("entrada", "dorm", "directa"), ("entrada", "sala", "directa")],
                      acceso) == 0.5
    # por área: sala (1 paso) antes que el dormitorio (2) y una cocina de 30 m² (3) después: la cocina pesa 3 veces más
    cocina = _zona(_espacio("cocina"), "social", 30.0)
    rel = [("entrada", "sala", "directa"), ("entrada", "dorm", "indirecta"), ("sala", "cocina", "indirecta")]
    assert privacidad([sala, cocina, dorm, ent], rel, acceso) == pytest.approx((10 * 1.0 + 30 * 0.0) / 40)


def test_zonificacion_por_area():
    """D13: fracción del área de cada zona (por piso) en su mayor grupo conexo; la circulación no se agrupa."""
    from programa_34.m4_variantes.evaluacion import zonificacion
    a, b = _zona(_espacio("a"), "servicio", 6.0), _zona(_espacio("b"), "servicio", 2.0)
    s, esc = _espacio("s"), _zona(_espacio("esc"), "circulacion")
    assert zonificacion([a, s, esc], [("a", "s", "directa")]) is None                  # ninguna zona con 2
    assert zonificacion([a, b, s], [("a", "b", "indirecta"), ("b", "s", "directa")]) == 1.0
    assert zonificacion([a, b, s], [("a", "s", "directa"), ("b", "s", "directa")]) == pytest.approx(6 / 8)
    # en otro piso, b ya no es de la misma zona-piso que a
    b2 = Espacio(**{**b.__dict__, "planta": 2})
    assert zonificacion([a, b2, s], [("a", "s", "directa")]) is None


def test_equilibrio_y_regla_de_pisos():
    """D14: huella de cada piso (con el garaje); arriba no pasa abajo ni baja de proporcion_min; equilibrio mide
    la cercanía a la proporción objetivo."""
    from programa_34.m4_variantes.evaluacion import equilibrio, fallas_de_pisos, proporciones
    abajo = [_zona(_espacio("g"), "servicio", 40.0), _zona(_espacio("s"), "social", 60.0)]
    arriba = lambda m2: [Espacio(**{**_espacio("d").__dict__, "planta": 2, "area_m2": m2})]
    assert proporciones(abajo) == {} and equilibrio(abajo, 0.75) is None
    assert proporciones(abajo + arriba(75.0)) == {2: pytest.approx(0.75)}
    assert equilibrio(abajo + arriba(75.0), 0.75) == pytest.approx(1.0)
    assert equilibrio(abajo + arriba(37.5), 0.75) == pytest.approx(0.5)
    assert equilibrio(abajo + arriba(200.0), 0.75) == 0.0
    assert fallas_de_pisos(abajo + arriba(75.0), 0.35) == {}
    assert "mayor que el piso 1" in fallas_de_pisos(abajo + arriba(101.0), 0.35)["proporcion max piso 2"]
    assert "mínimo es 0.35" in fallas_de_pisos(abajo + arriba(30.0), 0.35)["proporcion min piso 2"]


def test_banda_es_regla_dura(catalogo, alternativas):
    """D13: un espacio fuera del rango del catálogo (lo fusionado, contra la suma de sus partes) es una falla;
    el garaje agrupado y la escalera no se miden."""
    from programa_34.m4_variantes.evaluacion import fallas_de_banda
    cat = modelos.catalogo_desde_dict(catalogo, alternativas)
    comedor = _espacio("comedor_1", tipo="comedor")                       # 10 m², rango [9, 15]
    assert fallas_de_banda([comedor], cat) == {}
    chico = Espacio(**{**comedor.__dict__, "area_m2": 5.0})
    assert "fuera del rango" in fallas_de_banda([chico], cat)["banda min comedor_1"]
    gr = Espacio(id="gr", tipo="great_room", zona="social", area_m2=30.0, planta=1, lado_min_m=5.0,
                 paso="atravesable", computa_util=True, cubre=("cocina", "comedor"))   # [19, 35]
    assert fallas_de_banda([gr], cat) == {}
    garaje = Espacio(id="garaje_1", tipo="garaje", zona="servicio", area_m2=80.0, planta=1, lado_min_m=6.0,
                     paso="atravesable", computa_util=False, unidades=2)
    assert fallas_de_banda([garaje], cat) == {}


def test_puntaje_renormalizado():
    from programa_34.m4_variantes.evaluacion import puntaje
    pesos = (("afinidad", 0.5), ("privacidad", 0.5))
    assert puntaje({"afinidad": 0.8, "privacidad": None}, pesos) == pytest.approx(80.0)   # no cuenta como 1
    assert puntaje({"afinidad": 0.8, "privacidad": 0.4}, pesos) == pytest.approx(60.0)


def test_afinidad_ignora_los_pares_internos_de_una_fusion(programa, catalogo, alternativas):
    """H3: fusionar no se premia por sí mismo; sin relaciones medibles fuera de la fusión, None."""
    cat = modelos.catalogo_desde_dict(catalogo, alternativas)
    unico = Espacio(id="gr", tipo="great_room", zona="social", area_m2=40.0, planta=1, lado_min_m=5.0,
                    paso="atravesable", computa_util=True, cubre=("sala_familiar", "comedor", "cocina"))
    assert afinidad([unico], (), cat) is None


def test_reubicacion_que_vacia_un_piso_falla_por_habitable(programa, catalogo, alternativas):
    """H1: con catálogo, un piso solo con escalera y baños es una falla estructural."""
    cat = modelos.catalogo_desde_dict(catalogo, alternativas)
    esc1, esc2 = _espacio("esc_1", tipo="escalera"), _espacio("esc_2", planta=2, tipo="escalera")
    bano = _espacio("bano_2", planta=2, tipo="bano_completo")
    sala = _espacio("sala_1", tipo="sala")
    rel = [("esc_1", "sala_1", "directa"), ("esc_2", "bano_2", "directa"), ("esc_1", "esc_2", "directa")]
    fallas = fallas_estructurales([esc1, sala, esc2, bano], rel, cat)
    assert "piso habitable 2" in fallas
    assert "piso habitable 2" not in fallas_estructurales([esc1, sala, esc2, bano], rel)     # sin catálogo


def test_requiere_en_planta_es_condicion_no_descarte(programa, catalogo, alternativas):
    """Una reubicación que exige dorm_principal en el piso 2: sin él, no aplica (no es ruido). Era la lavandería
    arriba; el usuario la quitó (2026-12-23, noche: va detrás del garaje), así que se prueba con el cuarto de
    máquinas, que sigue con planta `cualquiera`."""
    cat = modelos.catalogo_desde_dict(catalogo, alternativas)
    d = programa_por_id(programa, "p2-opt")
    p = modelos.programa_desde_dict(d)
    lav = Reubicacion("cuarto_maquinas", 2, ("dorm_principal",))
    bajado = aplicar_reubicacion(estado_inicial(p), Reubicacion("dorm_principal", 1), p, cat)
    assert isinstance(bajado, Aplicada)
    assert aplicar_reubicacion(bajado.estado, lav, p, cat) is None
    assert isinstance(aplicar_reubicacion(estado_inicial(p), lav, p, cat), (Aplicada, Descarte))


@pytest.mark.parametrize("ancho, ok", [(12.2, True), (0, True), (-1, False), ("12", False), (True, False)])
def test_validar_envolvente(ancho, ok):
    from programa_34.comun.envolvente import validar_envolvente
    env = {"meta": {"esquema": "envolvente@1"}, "edificable": True, "huella_max_m2": 100,
           "area_construible_m2": 200, "ancho_util_m": ancho, "pisos_max": 2}
    assert (not any(f.campo == "ancho_util_m" for f in validar_envolvente(env, "02.yaml"))) == ok


def test_falla_de_un_piso_no_tapa_la_de_otro():
    """N2: el 03 ya no es planar en el piso 1; una variante que además rompe el piso 2 es una falla nueva."""
    from programa_34.m4_variantes.evaluacion import Evaluacion, fallas_nuevas
    p1 = [_espacio(f"a{i}") for i in range(5)]
    p2 = [_espacio(f"b{i}", planta=2) for i in range(5)]
    k5 = lambda x: [(f"{x}{i}", f"{x}{j}", "directa") for i, j in combinations(range(5), 2)]
    cadena = [(f"b{i}", f"b{i + 1}", "directa") for i in range(4)]
    base = Evaluacion(tuple(fallas_estructurales(p1 + p2, k5("a") + cadena).items()), (), Counter())
    var = Evaluacion(tuple(fallas_estructurales(p1 + p2, k5("a") + k5("b")).items()), (), Counter())
    assert set(fallas_nuevas(var, base)) == {"planaridad piso 2"}


def test_lote_no_edificable_no_rompe_el_modulo_4():
    """N1: la envolvente se valida igual que en el módulo 3 (ancho útil >= 0): un lote no edificable da un
    03 sin viables y el 04 sale con su advertencia, sin error de validación."""
    from programa_34.comun.envolvente import validar_envolvente
    env = {"meta": {"esquema": "envolvente@1"}, "edificable": False, "huella_max_m2": 0,
           "area_construible_m2": 0, "ancho_util_m": 0, "pisos_max": 1}
    assert [f.campo for f in validar_envolvente(env, "02.yaml")] == []


def test_una_falla_en_el_otro_sentido_es_nueva(programa, catalogo, alternativas):
    """Si el 03 ya tiene el piso 2 mayor que el 1, una variante que lo deja por debajo del mínimo se descarta igual:
    las claves llevan el sentido (`proporcion max` / `proporcion min`), así que una no tapa la otra."""
    from dataclasses import replace
    from programa_34.m4_variantes.alternativas import grafos_de_programa
    from programa_34.m4_variantes.evaluacion import evaluar, fallas_nuevas
    alternativas["pisos"]["proporcion_min"] = 0.6
    cat = modelos.catalogo_desde_dict(catalogo, alternativas)
    p = modelos.programa_desde_dict(programa_por_id(programa, "p2-min"))
    achicar = {"garaje": 1.0, "comedor": None}                        # el piso 1 queda menor que el 2
    esp = tuple(replace(e, area_m2=achicar[e.tipo] or e.area_m2 - 3) if e.tipo in achicar else e
                for e in p.espacios)
    grafos, _ = grafos_de_programa(replace(p, espacios=esp), cat)
    base = evaluar(grafos[0].estado, cat)
    assert "proporcion max piso 2" in base.fallas_dict
    bajada = next(g for g in grafos if g.alternativas == ("dorm_principal@planta1",))
    assert "proporcion min piso 2" in fallas_nuevas(evaluar(bajada.estado, cat), base)


def test_empeorar_una_falla_del_base_es_nueva(programa, catalogo, alternativas):
    """Si el 03 ya tiene el piso 2 mayor que el 1, subir algo lo agranda más: la falla ya estaba, pero empeora, así
    que se descarta. Bajar el dormitorio principal la achica: no es nueva. (Era la lavandería arriba del perfil; el
    usuario la quitó el 2026-12-23, noche: la prueba agrega la subida del cuarto de máquinas solo aquí.)"""
    import copy
    from dataclasses import replace
    from programa_34.m4_variantes.alternativas import grafos_de_programa
    from programa_34.m4_variantes.evaluacion import evaluar, fallas_nuevas
    alternativas = copy.deepcopy(alternativas)
    alternativas["reubicaciones"].append({"tipo": "cuarto_maquinas", "a_planta": 2})
    cat = modelos.catalogo_desde_dict(catalogo, alternativas)
    p = modelos.programa_desde_dict(programa_por_id(programa, "p2-min"))
    achicar = {"garaje": 1.0, "comedor": None}                        # el piso 1 queda menor que el 2
    esp = tuple(replace(e, area_m2=achicar[e.tipo] or e.area_m2 - 3) if e.tipo in achicar else e
                for e in p.espacios)
    grafos, _ = grafos_de_programa(replace(p, espacios=esp), cat)
    base = evaluar(grafos[0].estado, cat)
    assert "proporcion max piso 2" in base.fallas_dict
    por_alt = {g.alternativas: evaluar(g.estado, cat) for g in grafos}
    subida = fallas_nuevas(por_alt[("cuarto_maquinas@planta2",)], base)
    assert "empeora" in subida["proporcion max piso 2"]
    assert "proporcion max piso 2" not in fallas_nuevas(por_alt[("dorm_principal@planta1",)], base)


def test_privacidad_con_lo_social_del_03(programa, catalogo, alternativas):
    """D17: con la referencia social del 03, una fusión social no mueve la privacidad; bajar el dormitorio
    principal sí (queda más cerca del acceso)."""
    from programa_34.m4_variantes.alternativas import grafos_de_programa
    from programa_34.m4_variantes.evaluacion import privacidad, referencia_social
    cat = modelos.catalogo_desde_dict(catalogo, alternativas)
    for sufijo in ("p1-max", "p2-min"):
        p = modelos.programa_desde_dict(programa_por_id(programa, sufijo))
        grafos, _ = grafos_de_programa(p, cat)
        acceso = ("entrada",)
        base = grafos[0].estado
        ref = referencia_social(base.espacios, base.relaciones, acceso)
        v0 = privacidad(base.espacios, base.relaciones, acceso, ref)
        for g in grafos:
            v = privacidad(g.estado.espacios, g.estado.relaciones, acceso, ref)
            if "dorm_principal@planta1" in g.alternativas:
                assert v < v0, (sufijo, g.alternativas)
            elif all(a in {"great_room", "cocina_comedor", "sala_comedor", "planta_abierta"} for a in g.alternativas):
                assert v == pytest.approx(v0), (sufijo, g.alternativas)
