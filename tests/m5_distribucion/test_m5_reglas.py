"""Una prueba por regla dura (diseño §5): se rompe a propósito una planta válida del ejemplo."""
import copy

import pytest

from programa_34.m5_distribucion.modelos import Contexto, Espacio
from programa_34.m5_distribucion.reglas import _reglas_recinto, circulacion_sin_puerta, grafo_comunicacion, validar_planta


@pytest.fixture
def base(corrida, ejemplo):
    p = next(x for x in corrida[1].plantas["plantas"] if len(x["pisos"]) == 2)
    ctx = ejemplo["contexto"](p["variante"])
    assert validar_planta(p, ctx, ejemplo["poligonos"], ejemplo["envolvente"]) == []
    return copy.deepcopy(p), ctx, ejemplo


def _claves(p, ctx, ej, limites=None):
    return {k for k, _ in validar_planta(p, ctx, ej["poligonos"], limites if limites is not None else ej["envolvente"])}


def _recinto(p, tipo):
    return next(r for q in p["pisos"].values() for r in q["recintos"] if r["tipo"] == tipo)


def test_dentro(base):
    p, ctx, ej = base
    _recinto(p, "garaje")["rect_m"][0] += 100
    assert "dentro" in _claves(p, ctx, ej)


def test_solape(base):
    p, ctx, ej = base
    recintos = p["pisos"][1]["recintos"]
    recintos[1]["rect_m"] = list(recintos[0]["rect_m"])
    assert "solape" in _claves(p, ctx, ej)


def test_conexion_sin_pasillo(base):
    p, ctx, ej = base
    for q in p["pisos"].values():
        q["circulacion"]["rects_m"] = []
    assert "conexion" in _claves(p, ctx, ej)


def test_area(base):
    p, ctx, ej = base
    _recinto(p, "garaje")["rect_m"][2] /= 2
    assert "area" in _claves(p, ctx, ej)


def test_completa(base):
    p, ctx, ej = base
    p["pisos"][1]["recintos"].pop()
    assert "completa" in _claves(p, ctx, ej)


def test_escalera_misma_posicion(base):
    p, ctx, ej = base
    _recinto_id = next(r for r in p["pisos"][2]["recintos"] if r["tipo"] == "escalera")
    _recinto_id["rect_m"][1] += 0.6
    assert "escalera" in _claves(p, ctx, ej)


def test_envolvente(base):
    p, ctx, ej = base
    assert "envolvente" in _claves(p, ctx, ej, {"huella_max_m2": 10.0, "area_construible_m2": 10.0, "pisos_max": 1})


def _ctx_simple(config, **espacios) -> Contexto:
    return Contexto("prueba", espacios, {}, [], {}, [], config)


def test_lado_min_proporcion_y_fachada(ejemplo):
    e = Espacio("dorm_1", "dorm", "privado", 12.0, 1, None, 3.0, "propio", ("dorm",))
    ctx = _ctx_simple(ejemplo["config"], dorm_1=e)
    huella = (0.0, 0.0, 12.0, 12.0)
    assert {k for k, _ in _reglas_recinto(ctx, e, (0.0, 0.0, 2.4, 5.0), huella)} == {"lado_min", "proporcion"}
    assert {k for k, _ in _reglas_recinto(ctx, e, (3.0, 3.0, 3.0, 4.0), huella)} == {"fachada"}
    assert _reglas_recinto(ctx, e, (0.0, 0.0, 3.0, 4.0), huella) == []


def _planta_pasillo(dorm2_toca_pasillo: bool) -> dict:
    """Pasillo vertical en x=0; entrada, dorm_1, bano_1 y dorm_2 a su derecha."""
    dorm2 = [1.2, 9.0, 3.0, 3.0] if dorm2_toca_pasillo else [4.2, 3.0, 3.0, 3.0]
    recintos = [
        {"id": "entrada_1", "tipo": "entrada", "rect_m": [1.2, 0.0, 3.0, 3.0]},
        {"id": "dorm_1", "tipo": "dorm", "rect_m": [1.2, 3.0, 3.0, 3.0]},
        {"id": "bano_1", "tipo": "bano", "rect_m": [1.2, 6.0, 3.0, 3.0]},
        {"id": "dorm_2", "tipo": "dorm", "rect_m": dorm2},
    ]
    return {"pisos": {1: {"huella_m": [0.0, 0.0, 7.2, 12.0], "recintos": recintos,
                          "circulacion": {"id": "circulacion_p1", "area_m2": 14.4, "rects_m": [[0.0, 0.0, 1.2, 12.0]]}}}}


def test_conexion_dormitorio_nunca_es_de_paso(ejemplo):
    """D-M5-5: dorm_2 solo alcanzable por dorm_1 -> bano_1 (jack and jill) es una falla; junto al pasillo, no."""
    E = Espacio
    esp = {"entrada_1": E("entrada_1", "entrada", "social", 9.0, 1, None, 1.5, "atravesable", ("entrada",)),
           "dorm_1": E("dorm_1", "dorm", "privado", 9.0, 1, None, 3.0, "propio", ("dorm",)),
           "bano_1": E("bano_1", "bano", "privado", 9.0, 1, None, 1.5, "propio", ("bano",)),
           "dorm_2": E("dorm_2", "dorm", "privado", 9.0, 1, None, 3.0, "propio", ("dorm",))}
    rel = {frozenset(("dorm_1", "bano_1")): "directa", frozenset(("dorm_2", "bano_1")): "directa"}
    ctx = Contexto("prueba", esp, rel, [], {}, [], ejemplo["config"])
    pol = {1: (0.0, 0.0, 20.0, 20.0)}
    mal = [t for k, t in validar_planta(_planta_pasillo(False), ctx, pol) if k == "conexion"]
    assert mal and "dorm_2" in mal[0]
    assert not [k for k, _ in validar_planta(_planta_pasillo(True), ctx, pol) if k == "conexion"]


# --- casos de la crítica de código (M5-12 completo) ---

def test_escalera_forma_no_admitida(base):
    p, ctx, ej = base
    for q in p["pisos"].values():
        for r in q["recintos"]:
            if r["tipo"] == "escalera":
                r["rect_m"][2:] = [1.2, 4.8]          # recta: no está en espacios.escalera.formas
    assert "escalera" in _claves(p, ctx, ej)


def test_huella_fuera_de_la_de_abajo(base):
    p, ctx, ej = base
    p["pisos"][2]["huella_m"][3] = p["pisos"][1]["huella_m"][3] + 0.6
    assert any("de abajo" in t for k, t in validar_planta(p, ctx, ej["poligonos"], ej["envolvente"]) if k == "dentro")


@pytest.mark.parametrize("limites", [{"huella_max_m2": 10.0}, {"area_construible_m2": 10.0}, {"pisos_max": 1}])
def test_envolvente_cada_tope(base, limites):
    p, ctx, ej = base
    assert "envolvente" in _claves(p, ctx, ej, limites)


def test_construida(base):
    p, ctx, ej = base
    ctx.construida_m2 = 50.0
    assert "construida" in _claves(p, ctx, ej)


def test_completa_id_repetido(base):
    p, ctx, ej = base
    p["pisos"][1]["recintos"].append(copy.deepcopy(p["pisos"][1]["recintos"][0]))
    assert "completa" in _claves(p, ctx, ej)


E = Espacio


def _ctx(config, espacios, rel=None):
    return Contexto("prueba", {e.id: e for e in espacios}, rel or {}, [], {}, [], config)


def _planta(recintos, circulacion, ancho=12.0):
    return {"pisos": {1: {"huella_m": [0.0, 0.0, ancho, 12.0],
                          "recintos": [{"id": i, "tipo": t, "rect_m": r} for i, t, r in recintos],
                          "circulacion": {"id": "circulacion_p1", "area_m2": 0.0, "rects_m": circulacion}}}}


def _conexion(planta, ctx):
    return [t for k, t in validar_planta(planta, ctx, {1: (0.0, 0.0, 20.0, 20.0)}) if k == "conexion"]


ENTRADA = E("entrada_1", "entrada", "social", 9.0, 1, None, 1.5, "atravesable", ("entrada",))


def test_isla_de_circulacion_no_conecta(ejemplo):
    """Un rectángulo de circulación que solo toca dorm_2 no lo conecta con el pasillo (crítica de código 1.2)."""
    dorm = E("dorm_2", "dorm", "privado", 9.0, 1, None, 3.0, "propio", ("dorm",))
    ctx = _ctx(ejemplo["config"], [ENTRADA, dorm])
    planta = _planta([("entrada_1", "entrada", [1.2, 0.0, 3.0, 3.0]), ("dorm_2", "dorm", [4.2, 3.0, 3.0, 3.0])],
                     [[0.0, 0.0, 1.2, 12.0], [7.2, 3.0, 1.2, 1.5]])
    assert _conexion(planta, ctx)


def test_garaje_nunca_es_de_paso(ejemplo):
    garaje = E("garaje_1", "garaje", "servicio", 36.0, 1, None, 6.0, "atravesable", ("garaje",))
    mud = E("mudroom_1", "mudroom", "servicio", 4.0, 1, None, 1.5, "atravesable", ("mudroom",))
    ctx = _ctx(ejemplo["config"], [ENTRADA, garaje, mud], {frozenset(("garaje_1", "mudroom_1")): "directa"})
    planta = _planta([("entrada_1", "entrada", [1.2, 0.0, 3.0, 3.0]), ("garaje_1", "garaje", [1.2, 3.0, 6.0, 6.0]),
                      ("mudroom_1", "mudroom", [7.2, 3.0, 2.4, 2.4])], [[0.0, 0.0, 1.2, 12.0]])
    assert "mudroom_1" in _conexion(planta, ctx)[0]


def test_suite_solo_por_el_dormitorio(ejemplo):
    dp = E("dorm_principal_1", "dorm_principal", "privado", 18.0, 1, None, 3.4, "propio", ("dorm_principal",))
    bp = E("bano_principal_1", "bano_principal", "privado", 9.0, 1, None, 1.8, "atravesable", ("bano_principal",))
    ctx = _ctx(ejemplo["config"], [ENTRADA, dp, bp], {frozenset((dp.id, bp.id)): "directa"})
    pol = {1: (0.0, 0.0, 20.0, 20.0)}
    bien = _planta([("entrada_1", "entrada", [1.2, 0.0, 3.0, 3.0]), (dp.id, dp.tipo, [1.2, 3.0, 4.2, 4.2]),
                    (bp.id, bp.tipo, [1.2, 7.2, 3.0, 3.0])], [[0.0, 0.0, 1.2, 12.0]])
    assert not [k for k, _ in validar_planta(bien, ctx, pol) if k in ("suite", "conexion")]
    mal = _planta([("entrada_1", "entrada", [1.2, 0.0, 3.0, 3.0]), (dp.id, dp.tipo, [1.2, 3.0, 4.2, 4.2]),
                   (bp.id, bp.tipo, [1.2, 8.4, 3.0, 3.0])], [[0.0, 0.0, 1.2, 12.0]])   # el baño solo toca el pasillo
    assert "suite" in {k for k, _ in validar_planta(mal, ctx, pol)}


@pytest.mark.parametrize("rect, falla", [([1.2, 3.0, 3.6, 2.4], False), ([1.2, 3.0, 2.4, 3.6], True)])
def test_escalera_descanso_en_el_lado_corto(ejemplo, rect, falla):
    """La U arranca y llega por un lado corto: tocar el pasillo por el lado largo no es un descanso."""
    esc = E("escalera_1_p1", "escalera", "circulacion", 5.5, 1, "escalera_1", 0.91, "atravesable", ("escalera",))
    ctx = _ctx(ejemplo["config"], [ENTRADA, esc])
    planta = _planta([("entrada_1", "entrada", [1.2, 8.4, 3.0, 3.0]), (esc.id, "escalera", rect)],
                     [[0.0, 0.0, 1.2, 12.0]])
    claves = {k for k, _ in validar_planta(planta, ctx, {1: (0.0, 0.0, 20.0, 20.0)})}
    assert ("escalera" in claves) == falla


def test_fachada_04_entrada_a_la_via(ejemplo):
    """`fachada_04`: la entrada da a la fachada que le asignó el 04 (la vía), no a cualquier borde."""
    ctx = Contexto("prueba", {"entrada_1": ENTRADA}, {}, [("entrada_1", "via")], {}, [], ejemplo["config"])
    huella = (0.0, 0.0, 12.0, 12.0)
    assert _reglas_recinto(ctx, ENTRADA, (0.0, 0.0, 3.0, 3.0), huella) == []
    assert {k for k, _ in _reglas_recinto(ctx, ENTRADA, (0.0, 4.0, 3.0, 3.0), huella)} == {"fachada"}


def test_escalera_descanso_de_todo_el_ancho(ejemplo):
    """IRC R311.7.6: un closet que tapa parte del lado corto deja el descanso más angosto que la escalera."""
    esc = E("escalera_1_p1", "escalera", "circulacion", 5.5, 1, "escalera_1", 0.91, "atravesable", ("escalera",))
    clo = E("closet_blancos_1", "closet_blancos", "servicio", 0.8, 1, None, 0.6, "propio", ("closet_blancos",))
    ctx = _ctx(ejemplo["config"], [ENTRADA, esc, clo])
    pol = {1: (0.0, 0.0, 20.0, 20.0)}
    base = [("entrada_1", "entrada", [1.2, 8.4, 3.0, 3.0]), (esc.id, "escalera", [2.4, 3.0, 3.6, 2.4])]
    bien = _planta(base + [("closet_blancos_1", "closet_blancos", [1.2, 0.0, 1.2, 0.6])],
                   [[0.0, 0.0, 1.2, 12.0], [1.2, 3.0, 1.2, 2.4]])
    assert "escalera" not in {k for k, _ in validar_planta(bien, ctx, pol)}
    tapado = _planta(base + [("closet_blancos_1", "closet_blancos", [1.2, 3.0, 1.2, 0.6])],
                     [[0.0, 0.0, 1.2, 12.0], [1.2, 3.6, 1.2, 1.8]])
    assert "escalera" in {k for k, _ in validar_planta(tapado, ctx, pol)}


def test_circulacion_sin_puerta(ejemplo):
    """Criterio 2 del usuario: un fondo de saco, una isla y el hueco junto a un dormitorio que ya abre al pasillo son
    circulación sin puerta; el pasillo y un tramo sin puertas que es el único paso a dorm_3 no lo son."""
    dorm = E("dorm_2", "dorm", "privado", 9.0, 1, None, 3.0, "propio", ("dorm",))
    dorm3 = E("dorm_3", "dorm", "privado", 9.0, 1, None, 3.0, "propio", ("dorm",))
    ctx = _ctx(ejemplo["config"], [ENTRADA, dorm, dorm3])
    planta = _planta([("entrada_1", "entrada", [1.2, 0.0, 3.0, 3.0]), ("dorm_2", "dorm", [1.2, 3.0, 3.0, 3.0]),
                      ("dorm_3", "dorm", [6.0, 9.0, 3.0, 3.0])],
                     [[0.0, 0.0, 1.2, 9.0],            # #0 pasillo: da a la entrada y a dorm_2
                      [1.2, 7.8, 4.8, 1.2],            # #1 paso sin puertas entre #0 y #2
                      [6.0, 7.8, 3.0, 1.2],            # #2 da a dorm_3
                      [9.0, 7.8, 2.4, 1.2],            # #3 fondo de saco sin puertas (sigue de #2)
                      [10.8, 0.0, 1.2, 1.2],           # #4 isla
                      [4.2, 3.0, 1.2, 3.0]])           # #5 hueco junto a dorm_2, que ya abre al pasillo
    g = grafo_comunicacion(planta, ctx)
    assert set(g["circulacion_p1#1"]) == {"circulacion_p1#0", "circulacion_p1#2"}    # puente, sin recintos
    assert circulacion_sin_puerta(g, ctx) == ["circulacion_p1#3", "circulacion_p1#4", "circulacion_p1#5"]


def _plantas_caen_06() -> list:
    from pathlib import Path

    from programa_34.comun.yaml_io import cargar
    return cargar((Path(__file__).parent / "datos/plantas_caen_06.yaml").read_bytes())["plantas"]


def _marcados(corrida, ejemplo, pid):
    # las dos plantas de estas pruebas ya no salen (el m5 las rechaza desde que usa los criterios del m6): se toman
    # de la fijación con las plantas que caían en el 06
    p = next(x for x in corrida[1].plantas["plantas"] + _plantas_caen_06() if x["id"] == f"familia_tipo-{pid}-d1")
    ctx = ejemplo["contexto"](p["variante"])
    return p, ctx, circulacion_sin_puerta(grafo_comunicacion(p, ctx), ctx)


@pytest.mark.parametrize("pid, tramo", [
    ("p2-max-v3", "circulacion_p2#4"),     # hub del baño compartido entre dorm_1 y dorm_2 (criterio 1)
    # ("p2-min-v2", "circulacion_p1#3") salió (2026-12-23, noche): la planta fijada tenía la lavandería arriba y esa
    # variante ya no existe en el 04 (el usuario la puso detrás del garaje); el contexto actual no le corresponde
])
def test_circulacion_sin_puerta_no_marca_recorridos_necesarios(corrida, ejemplo, pid, tramo):
    """Crítica de circulaciones (commit 1 de la 3.1): sin el tramo, un recinto queda más lejos en recintos atravesados."""
    assert tramo not in _marcados(corrida, ejemplo, pid)[2]


@pytest.mark.parametrize("area, sobra", [(1.44, True), (4.0, False)])
def test_circulacion_sin_puerta_satelite_por_su_anfitrion(ejemplo, area, sobra):
    """Un satélite (< 3 m², aquí la despensa) se alcanza por su anfitrión (la cocina): el tramo que solo le sirve a él
    sobra. Si no es satélite, llegar por la cocina es atravesarla y el tramo se queda."""
    cocina = E("cocina_1", "cocina", "social", 9.0, 1, None, 2.4, "atravesable", ("cocina",))
    despensa = E("despensa_1", "despensa", "servicio", area, 1, None, 0.9, "propio", ("despensa",))
    ctx = _ctx(ejemplo["config"], [ENTRADA, cocina, despensa], {frozenset(("cocina_1", "despensa_1")): "directa"})
    planta = _planta([("entrada_1", "entrada", [1.2, 0.0, 3.0, 3.0]), ("cocina_1", "cocina", [1.2, 3.0, 3.0, 3.0]),
                      ("despensa_1", "despensa", [3.0, 6.0, 1.2, 1.2])],
                     [[0.0, 0.0, 1.2, 12.0],           # #0 pasillo
                      [1.2, 7.2, 3.0, 1.2]])           # #1 solo da a la despensa (y al pasillo)
    g = grafo_comunicacion(planta, ctx)
    assert [v for v in g["circulacion_p1#1"] if "#" not in v] == ["despensa_1"]
    assert ("circulacion_p1#1" in circulacion_sin_puerta(g, ctx)) == sobra


def test_circulacion_sin_puerta_no_depende_del_orden_y_respeta_el_descanso(corrida, ejemplo):
    """Mínimo exacto por piso: el área marcada no cambia al invertir el orden de los rectángulos; ningún tramo marcado
    toca la escalera (su descanso, IRC R311.7.6)."""
    for p in corrida[1].plantas["plantas"]:
        ctx = ejemplo["contexto"](p["variante"])
        g = grafo_comunicacion(p, ctx)
        marcados = circulacion_sin_puerta(g, ctx)
        area = sum(g.nodes[n]["rect"][2] * g.nodes[n]["rect"][3] for n in marcados)
        q = copy.deepcopy(p)
        for piso in q["pisos"].values():
            piso["circulacion"]["rects_m"].reverse()
        h = grafo_comunicacion(q, ctx)
        assert abs(area - sum(h.nodes[n]["rect"][2] * h.nodes[n]["rect"][3]
                              for n in circulacion_sin_puerta(h, ctx))) < 1e-6, p["id"]
        escaleras = {i for i, e in ctx.espacios.items() if e.vertical}
        assert not any(v in escaleras for n in marcados for v in g[n]), p["id"]


# --- casa en L (vacios_m, plantas@2) ---

def test_nada_en_un_vacio(base):
    """Un recinto sobre un vacío de su piso o sobre el del piso de abajo es una falla `dentro`."""
    p, ctx, ej = base
    r = _recinto(p, "garaje")
    p["pisos"][1]["vacios_m"] = [list(r["rect_m"])]
    assert any("vacío" in t for k, t in validar_planta(p, ctx, ej["poligonos"], ej["envolvente"]) if k == "dentro")


def test_el_vacio_no_es_huella(base):
    """La construida y el exceso se miden sin los vacíos."""
    from programa_34.m5_distribucion.geometria import area_neta
    p, ctx, ej = base
    q = p["pisos"][2]
    h = q["huella_m"]
    q["vacios_m"] = [[h[0], h[1], 1.8, 2.4]]
    assert abs(area_neta(q) - (h[2] * h[3] - 1.8 * 2.4)) < 1e-9


# --- lado mínimo por mobiliario (dato del perfil, aviso) ---

# mínimos de las referencias (G15, usuario 2026-12-23, noche): dorm 3,0 × 3,4 y principal 3,5 × 4,0 (eran 3,6 y 4,2);
# el lado de 3,5 del principal sube a 3,6 por la grilla
@pytest.mark.parametrize("tipo, area, esperado", [("dorm", 9.0, None), ("dorm", 10.0, (3.0, 3.4)),
                                                  ("dorm", 12.0, (3.0, 3.4)), ("dorm_principal", 12.0, None),
                                                  ("dorm_principal", 14.0, (3.6, 4.0)),
                                                  ("dorm_principal", 16.8, (3.6, 4.0))])
def test_lado_min_mobiliario_tope_por_area(ejemplo, tipo, area, esperado):
    """Lado corto y largo por mobiliario con tope por área: no se pide más de lo que el área con su tolerancia
    permite (dorm de 9 m²: 9,9 / 3,0 = 3,3 → largo 3,0, nada que avisar; principal de 12: 13,2 / 3,6 → 3,6)."""
    from programa_34.m5_distribucion.modelos import minimos_mobiliario
    e = E(f"{tipo}_1", tipo, "privado", area, 1, None, 3.4 if tipo == "dorm_principal" else 3.0, "propio", (tipo,))
    assert minimos_mobiliario(ejemplo["config"], e) == esperado


def test_aviso_de_mobiliario_por_el_lado_largo(ejemplo):
    """Un dormitorio de 10 m² en 3,0 × 3,0 cumple el lado corto pero no el largo (3,6): aviso; en 3,0 × 3,6, no."""
    from programa_34.m5_distribucion.modelos import minimos_mobiliario
    e = E("dorm_1", "dorm", "privado", 10.0, 1, None, 3.0, "propio", ("dorm",))
    corto, largo = minimos_mobiliario(ejemplo["config"], e)
    def bajo(w, h):
        return min(w, h) < corto - 1e-9 or max(w, h) < largo - 1e-9
    assert bajo(3.0, 3.0) and not bajo(3.0, 3.6) and not bajo(3.6, 3.0)


def test_fachada_contra_un_vacio(ejemplo):
    """Casa en L: el muro de un dormitorio contra el vacío es exterior (cumple `exige_fachada`)."""
    dorm = E("dorm_1", "dorm", "privado", 9.0, 1, None, 3.0, "propio", ("dorm",))
    ctx = _ctx(ejemplo["config"], [dorm])
    huella = (0.0, 0.0, 12.0, 12.0)
    r = (3.0, 3.0, 3.0, 3.0)
    assert {k for k, _ in _reglas_recinto(ctx, dorm, r, huella)} == {"fachada"}
    assert _reglas_recinto(ctx, dorm, r, huella, [(3.0, 6.0, 3.0, 6.0)]) == []


def test_arriostramiento_no_borra_cadenas_de_lineas(ejemplo):
    """Crítica estructural de cierre: líneas a 0, 0,6, 1,2 y 5,4 m dan 4,2 m de separación máxima (antes, al comparar
    cada línea con la anterior, la cadena 0–0,6–1,2 desaparecía y daba 5,4)."""
    from programa_34.m5_distribucion import metricas_estructura
    ctx = _ctx(ejemplo["config"], [])
    planta = {"pisos": {1: {"huella_m": [0.0, 0.0, 5.4, 3.0],
                            "recintos": [{"id": "a", "rect_m": [0.0, 0.0, 0.6, 3.0]},
                                         {"id": "b", "rect_m": [0.6, 0.0, 0.6, 3.0]},
                                         {"id": "c", "rect_m": [1.2, 0.0, 4.2, 3.0]}],
                            "circulacion": {"rects_m": []}, "sobrante": {"rects_m": []}}}}
    assert metricas_estructura.medir(planta, ctx, [])["arriostramiento_max_m"] == 4.2


def test_vacios_que_se_solapan(base):
    """Crítica de normativa de cierre: dos vacíos solapados restarían su área dos veces de la huella."""
    p, ctx, ej = base
    h = p["pisos"][2]["huella_m"]
    p["pisos"][2]["vacios_m"] = [[h[0], h[1], 0.6, 0.6], [h[0], h[1], 0.6, 0.6]]
    assert any("solapan" in t for k, t in validar_planta(p, ctx, ej["poligonos"], ej["envolvente"]) if k == "dentro")


# --- criterios de acceso del m6 (comun.acceso): lo que el 06 rechaza, el 05 no lo aprueba ------------------------

def _claves_simple(planta, ctx):
    return {k for k, _ in validar_planta(planta, ctx, {1: (0.0, 0.0, 20.0, 20.0)})}


def test_circulacion_en_dos_piezas(ejemplo):
    """Dos rectángulos de circulación que se tocan por una esquina son dos piezas, aunque un recinto los una."""
    sala = E("sala_1", "sala", "social", 18.0, 1, None, 3.4, "atravesable", ("sala",))
    ctx = _ctx(ejemplo["config"], [ENTRADA, sala])
    planta = _planta([("entrada_1", "entrada", [1.2, 0.0, 3.0, 3.0]), ("sala_1", "sala", [1.2, 3.0, 4.2, 4.2])],
                     [[0.0, 0.0, 1.2, 7.2], [5.4, 7.2, 1.2, 3.0]])
    assert "circulacion" in _claves_simple(planta, ctx)
    planta["pisos"][1]["circulacion"]["rects_m"][1] = [0.0, 7.2, 1.2, 3.0]     # ahora comparten 1,2 m
    assert "circulacion" not in _claves_simple(planta, ctx)


def test_closet_nunca_es_de_paso_y_dormitorio_sin_bano(ejemplo):
    """El baño que solo se alcanza por un closet (una abertura en el m6) queda suelto y sus dormitorios sin baño."""
    dorm = E("dorm_1", "dorm", "privado", 10.8, 1, None, 3.0, "propio", ("dorm",))
    clo = E("closet_blancos_1", "closet_blancos", "privado", 1.4, 1, None, 0.6, "propio", ("closet_blancos",))
    bano = E("bano_1", "bano", "privado", 4.3, 1, None, 1.5, "propio", ("bano",))
    ctx = _ctx(ejemplo["config"], [ENTRADA, dorm, clo, bano])
    recintos = [("entrada_1", "entrada", [1.2, 0.0, 3.0, 3.0]), ("dorm_1", "dorm", [1.2, 3.0, 3.0, 3.6]),
                ("closet_blancos_1", "closet_blancos", [1.2, 6.6, 1.2, 1.2]), ("bano_1", "bano", [1.2, 7.8, 2.4, 1.8])]
    planta = _planta(recintos, [[0.0, 0.0, 1.2, 7.8]])     # el pasillo toca el closet; el baño, solo por una esquina
    claves = _claves_simple(planta, ctx)
    assert {"conexion", "bano"} <= claves
    planta["pisos"][1]["circulacion"]["rects_m"] = [[0.0, 0.0, 1.2, 9.6]]   # el baño da al pasillo
    assert not {"conexion", "bano"} & _claves_simple(planta, ctx)


def test_plantas_que_caian_en_el_06_ahora_no_pasan(ejemplo):
    """Las 5 plantas del 05 anterior que el 06 rechazaba (sin_recorrido, sin_acceso, sin_bano) fallan en el m5."""
    plantas = _plantas_caen_06()
    assert len(plantas) == 5
    for p in plantas:
        ctx = ejemplo["contexto"](p["variante"])
        claves = {k for k, _ in validar_planta(p, ctx, ejemplo["poligonos"], ejemplo["envolvente"])}
        assert claves & {"circulacion", "bano", "conexion"}, p["id"]


def test_cruces_con_los_recorridos_del_06(ejemplo):
    """Servicio garaje -> cocina por la sala: el m5 lo cuenta como el m6 (lista `evitar` de aberturas.yaml)."""
    from programa_34.m5_distribucion.recorridos import Recorridos
    garaje = E("garaje_1", "garaje", "servicio", 36.0, 1, None, 6.0, "atravesable", ("garaje",))
    sala = E("sala_1", "sala", "social", 18.0, 1, None, 3.4, "atravesable", ("sala",))
    cocina = E("cocina_1", "cocina", "social", 10.0, 1, None, 2.7, "atravesable", ("cocina",))
    rel = {frozenset(("garaje_1", "sala_1")): "directa", frozenset(("sala_1", "cocina_1")): "directa"}
    ctx = _ctx(ejemplo["config"], [ENTRADA, garaje, sala, cocina], rel)
    recintos = [("entrada_1", "entrada", [1.2, 0.0, 3.0, 3.0]), ("garaje_1", "garaje", [4.2, 0.0, 6.0, 6.0]),
                ("sala_1", "sala", [4.2, 6.0, 4.2, 4.2]), ("cocina_1", "cocina", [8.4, 6.0, 3.0, 4.2])]
    planta = _planta(recintos, [[0.0, 0.0, 1.2, 12.0]])       # el pasillo no toca la cocina
    rec = Recorridos(planta, ctx, grafo_comunicacion(planta, ctx))
    assert any(d.startswith("servicio (garaje_1 -> cocina_1): cruza sala_1") for d in rec.cruces_06())


def test_principal_con_lado_de_mobiliario_como_regla(ejemplo):
    """`mobiliario_regla` (dorm_principal): el lado corto por mobiliario (3,6 m, cama king) es `lado_min`."""
    dp = E("dorm_principal_1", "dorm_principal", "privado", 15.0, 1, None, 3.4, "propio", ("dorm_principal",))
    ctx = _ctx(ejemplo["config"], [dp])
    huella = (0.0, 0.0, 12.0, 12.0)
    assert ("lado_min" in {k for k, _ in _reglas_recinto(ctx, dp, (0.0, 0.0, 3.4, 4.4), huella)})
    assert ("lado_min" not in {k for k, _ in _reglas_recinto(ctx, dp, (0.0, 0.0, 3.6, 4.2), huella)})


# --- D1: bolsillos como guardado (anexos) y bano_de_habitable -----------------------------------------------------

def _q_bolsillos():
    """Pasillo en x=0 de la vía al fondo; escalera con su descanso; un bolsillo entre dorm_1 y el pasillo y otro al
    fondo."""
    return {"huella_m": [0.0, 0.0, 6.0, 12.0],
            "recintos": [{"id": "escalera_1_p1", "tipo": "escalera", "rect_m": [2.4, 0.0, 3.6, 2.4]},
                         {"id": "dorm_1", "tipo": "dorm", "rect_m": [2.4, 3.6, 3.6, 3.6]},
                         {"id": "garaje_1", "tipo": "garaje", "rect_m": [1.2, 7.2, 4.8, 3.6]}],
            "circulacion": {"id": "circulacion_p1", "area_m2": 0.0,
                            "rects_m": [[0.0, 0.0, 1.2, 12.0], [1.2, 0.0, 1.2, 3.6], [1.2, 3.6, 1.2, 3.6],
                                        [1.2, 10.8, 4.8, 1.2]]}}


def test_candidatos_a_guardado():
    from programa_34.m5_distribucion import bolsillos
    q = _q_bolsillos()
    # ni el pasillo ni el descanso de la escalera; el del fondo de la planta baja tampoco (salida al patio)
    assert bolsillos.candidatos(q, 1.2) == [[1.2, 10.8, 4.8, 1.2], [1.2, 3.6, 1.2, 3.6]]
    assert bolsillos.candidatos(q, 1.2, bajo=True) == [[1.2, 3.6, 1.2, 3.6]]
    # el receptor es el que comparte más muro, nunca el garaje ni la escalera
    assert bolsillos.receptor(q, [1.2, 3.6, 1.2, 3.6])["id"] == "dorm_1"
    assert bolsillos.receptor(q, [1.2, 10.8, 4.8, 1.2]) is None


def test_guardar_solo_lo_que_deja_la_planta_valida():
    from programa_34.m5_distribucion import bolsillos
    planta = {"pisos": {1: _q_bolsillos()}}
    nueva = bolsillos.guardar(planta, 1.2, 0.9, lambda p: True)
    q = nueva["pisos"][1]
    assert q["recintos"][1]["anexos"] == [{"rect_m": [1.2, 3.6, 1.2, 3.6], "area_m2": 4.32, "uso": "guardado"}]
    assert [1.2, 3.6, 1.2, 3.6] not in q["circulacion"]["rects_m"]
    assert "anexos" not in planta["pisos"][1]["recintos"][1]           # no muta la que recibe
    assert bolsillos.guardar(planta, 1.2, 0.9, lambda p: False) is planta


def test_anexo_que_pisa_otro_recinto_falla(ejemplo):
    dorm = E("dorm_1", "dorm", "privado", 9.0, 1, None, 3.0, "propio", ("dorm",))
    ctx = _ctx(ejemplo["config"], [ENTRADA, dorm])
    recintos = [("entrada_1", "entrada", [1.2, 0.0, 3.0, 3.0]), ("dorm_1", "dorm", [1.2, 3.0, 3.0, 3.0])]
    planta = _planta(recintos, [[0.0, 0.0, 1.2, 6.0]])
    planta["pisos"][1]["recintos"][1]["anexos"] = [{"rect_m": [1.2, 2.4, 1.2, 1.2], "area_m2": 1.44,
                                                    "uso": "guardado"}]
    assert "solape" in _claves_simple(planta, ctx)


def test_estudio_sin_bano_completo_falla(ejemplo):
    """bano_de_habitable (aberturas.yaml): el estudio llega a un baño completo sin cruzar un dormitorio."""
    dorm = E("dorm_1", "dorm", "privado", 9.0, 1, None, 3.0, "propio", ("dorm",))
    est = E("estudio_1", "estudio", "privado", 9.0, 1, None, 3.0, "propio", ("estudio",))
    bano = E("bano_1", "bano", "privado", 4.3, 1, None, 1.5, "propio", ("bano",))
    rel = {frozenset(("dorm_1", "bano_1")): "puerta"}
    ctx = _ctx(ejemplo["config"], [ENTRADA, dorm, est, bano], rel)
    recintos = [("entrada_1", "entrada", [1.2, 0.0, 3.0, 3.0]), ("dorm_1", "dorm", [1.2, 3.0, 3.0, 3.0]),
                ("bano_1", "bano", [4.2, 3.0, 2.4, 3.0]), ("estudio_1", "estudio", [1.2, 6.0, 3.0, 3.0])]
    planta = _planta(recintos, [[0.0, 0.0, 1.2, 9.0]])     # el baño solo se alcanza por el dormitorio
    assert "bano" in _claves_simple(planta, ctx)
    planta["pisos"][1]["circulacion"]["rects_m"] = [[0.0, 0.0, 1.2, 9.0], [4.2, 6.0, 1.2, 3.0]]
    assert "bano" not in _claves_simple(planta, ctx)


def test_closet_que_abre_por_la_punta(ejemplo):
    """abre_lado_largo (carpintería): un closet de 0,6 m de fondo abre por su lado largo."""
    from programa_34.m5_distribucion.reglas import closets_por_la_punta
    clo = E("closet_blancos_1", "closet_blancos", "privado", 1.1, 1, None, 0.6, "propio", ("closet_blancos",))
    ctx = _ctx(ejemplo["config"], [ENTRADA, clo])
    # el closet de 0,6 × 1,8 toca el pasillo solo por su punta de 0,6
    planta = _planta([("entrada_1", "entrada", [1.2, 0.0, 3.0, 3.0]),
                      ("closet_blancos_1", "closet_blancos", [0.0, 6.0, 1.8, 0.6])], [[0.0, 0.0, 1.2, 6.0]])
    assert closets_por_la_punta(ctx, grafo_comunicacion(planta, ctx)) == ["closet_blancos_1"]
    planta["pisos"][1]["recintos"][1]["rect_m"] = [1.2, 3.0, 0.6, 1.8]      # ahora da al pasillo por su lado largo
    assert closets_por_la_punta(ctx, grafo_comunicacion(planta, ctx)) == []


def test_cola_del_pasillo_como_guardado():
    """M2 como guardado: el tramo final del pasillo, de la más larga que cabe en 6 m² a dos celdas; en la planta
    baja, si el pasillo llega al fondo, no (salida al patio)."""
    from programa_34.m5_distribucion import bolsillos
    q = _q_bolsillos()
    colas = bolsillos.colas(q, 1.2, 0.6)
    assert [c[2] for c in colas] == [[0.0, 7.2, 1.2, 4.8], [0.0, 8.4, 1.2, 3.6], [0.0, 9.6, 1.2, 2.4],
                                     [0.0, 10.8, 1.2, 1.2]]
    assert colas[0][1] == [0.0, 0.0, 1.2, 7.2]
    assert bolsillos.colas(q, 1.2, 0.6, bajo=True) == []
