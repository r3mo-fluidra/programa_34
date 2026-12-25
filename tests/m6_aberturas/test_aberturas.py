"""Módulo 6: puertas, vanos y ventanas (06_aberturas.yaml, aberturas@1)."""
import copy
import math
import shutil
from pathlib import Path

import pytest

from programa_34.comun.almacen import AlmacenMemoria
from programa_34.comun.errores import ErrorValidacion
from programa_34.comun.yaml_io import cargar
from programa_34.m1_sitio.sitio import analizar_sitio
from programa_34.m6_aberturas import __main__ as cli
from programa_34.m6_aberturas import aplicacion
from programa_34.m6_aberturas import geometria as g
from programa_34.m6_aberturas.aberturas import ubicar_aberturas

RAIZ = Path(__file__).resolve().parents[2]
GENERADO = "2026-12-22T00:00:00Z"
P = "proyectos/ejemplo/"
DATOS = "datos/perfiles/california/aberturas.yaml"
RUTAS = [P + "05_plantas.yaml", P + "02_envolvente.yaml", P + "01_sitio.yaml", DATOS]
ARCHIVOS = {"plantas": RUTAS[0], "envolvente": RUTAS[1], "sitio": RUTAS[2], "aberturas": DATOS}

_CFG = cargar((RAIZ / DATOS).read_bytes())
_05 = cargar((RAIZ / RUTAS[0]).read_bytes())
_01 = cargar((RAIZ / RUTAS[2]).read_bytes())
_NORM = cargar((RAIZ / "datos/normativa/california_generico.yaml").read_bytes())
_ENV = cargar((RAIZ / RUTAS[1]).read_bytes())


def _almacen() -> AlmacenMemoria:
    return AlmacenMemoria({r: (RAIZ / r).read_bytes() for r in RUTAS})


@pytest.fixture(scope="module")
def ejemplo():
    return aplicacion.ejecutar(_almacen(), "proyectos/ejemplo", GENERADO).aberturas


# --- el ejemplo ------------------------------------------------------------------------------------------------

def test_ejemplo_resumen(ejemplo):
    assert ejemplo["meta"]["esquema"] == "aberturas@1" and ejemplo["meta"]["modulo"] == 6
    # E2-D7: 12 plantas (antes 14); sin lavandería arriba (usuario, 2026-12-23, noche): 15
    # vestier 4,0/5,5/7,5 (V2, usuario 2026-12-24): el generador del 05 deja 12 (en tres variantes más no encuentra
    #   planta en sus 300 intentos)
    assert ejemplo["resumen"]["plantas"] == 12 and ejemplo["resumen"]["sin_fallas"] == 12
    # todas con puerta al patio (de lo social, de servicio o, en último caso, desde la circulación del piso 1)
    assert not [x for x in ejemplo["advertencias"] if "sin puerta al patio" in x]
    # una sola cortafuego por garaje, salvo que el garaje sirva a un satélite (cuarto de máquinas)
    for p in ejemplo["plantas"]:
        cf = [a["entre"] for a in p["aberturas"] if a["clase"] == "cortafuego"]
        assert len([e for e in cf if "cuarto_maquinas_1" not in e]) == 1, (p["id"], cf)


def test_ejemplo_una_principal_y_un_porton_por_planta(ejemplo):
    for p in ejemplo["plantas"]:
        clases = [a["clase"] for a in p["aberturas"]]
        assert clases.count("principal") == 1 and clases.count("porton") == 1, p["id"]


def test_ejemplo_dormitorios_con_egreso_y_habitables_con_luz(ejemplo):
    for p in ejemplo["plantas"]:
        for c in p["cumplimiento"]:
            assert c["ok"], (p["id"], c)
            assert c["luz_m2"] >= c["luz_req_m2"] - 0.005 and c["vent_m2"] >= c["vent_req_m2"] - 0.005
        recintos = {x["id"]: x["tipo"] for q in _planta05(p["id"])["pisos"].values() for x in q["recintos"]}
        dorms = {r for r, t in recintos.items() if t.startswith("dorm")}
        assert dorms == {c["recinto"] for c in p["cumplimiento"] if c["egreso"]}


def _planta05(pid):
    return next(p for p in _05["plantas"] if p["id"] == pid)


def _piezas(pid, piso):
    q = _planta05(pid)["pisos"][piso]
    salida = {x["id"]: [x["rect_m"]] for x in q["recintos"]}
    salida[q["circulacion"]["id"]] = q["circulacion"]["rects_m"]
    return salida


def _sobre_muro(a, rects_a, rects_b) -> bool:
    """El segmento de la abertura cae dentro de un muro compartido entre las dos piezas."""
    (x1, y1), (x2, y2) = a["de_m"], a["a_m"]
    for ra in rects_a:
        for rb in rects_b:
            for _, (eje, f, d, h) in g.compartido(ra, rb):
                if eje == "x" and abs(y1 - f) < 0.006 and abs(y2 - f) < 0.006 and d - 0.006 <= min(x1, x2) \
                        and max(x1, x2) <= h + 0.006:
                    return True
                if eje == "y" and abs(x1 - f) < 0.006 and abs(x2 - f) < 0.006 and d - 0.006 <= min(y1, y2) \
                        and max(y1, y2) <= h + 0.006:
                    return True
    return False


def test_ejemplo_aberturas_interiores_sobre_su_muro_y_barridos_sin_choques(ejemplo):
    for p in ejemplo["plantas"]:
        barridos = {}
        for a in p["aberturas"]:
            piezas = _piezas(p["id"], a["piso"])
            x, y = a["entre"]
            if y != "exterior":
                assert _sobre_muro(a, piezas[x], piezas[y]), (p["id"], a)
            if a["operacion"] == "batiente":
                destinos = piezas[a["abre_hacia"]]      # la circulación (cortafuego hacia la casa) tiene varios
                (x1, y1), (x2, y2) = a["de_m"], a["a_m"]
                w = a["ancho_m"]
                if y1 == y2:
                    cuadros = [[min(x1, x2), y1, w, w], [min(x1, x2), y1 - w, w, w]]
                else:
                    cuadros = [[x1, min(y1, y2), w, w], [x1 - w, min(y1, y2), w, w]]
                cuadro = next(c for c in cuadros for destino in destinos
                              if g.dentro(c, [v + d for v, d in zip(destino, (-.006, -.006, .012, .012))]))
                assert not any(g.solapan(cuadro, b) for b in barridos.get(a["piso"], [])), (p["id"], a)
                barridos.setdefault(a["piso"], []).append(cuadro)


def test_ejemplo_todo_recinto_comunicado_salvo_la_falla(ejemplo):
    for p in ejemplo["plantas"]:
        tocados = {x for a in p["aberturas"] for x in a["entre"]}
        sin = {f["recinto"] for f in p["fallas"] if f["regla"] == "sin_acceso"}
        for q in _planta05(p["id"])["pisos"].values():
            for x in q["recintos"]:
                assert x["id"] in tocados or x["id"] in sin, (p["id"], x["id"])


def test_ejemplo_sin_fallas(ejemplo):
    """Desde que el m5 usa los criterios del m6 (comun.acceso), ninguna planta del ejemplo cae en el 06."""
    assert not [f for p in ejemplo["plantas"] for f in p["fallas"]]


def test_fallas_de_acceso_y_bano_conocidas():
    """Las plantas que el m5 aprobaba antes y el 06 rechazaba (fijación del m5): p2-opt-v4, el baño compartido solo
    abre a un closet sin otra puerta; p1-max-v2, el baño solo abre a dorm_1; las demás, circulación en piezas."""
    fij = cargar((RAIZ / "tests/m5_distribucion/datos/plantas_caen_06.yaml").read_bytes())
    plantas = dict(copy.deepcopy(_05), plantas=fij["plantas"])
    ab = ubicar_aberturas(plantas, _01, _ENV, copy.deepcopy(_CFG), GENERADO, {}, ARCHIVOS)
    fallas = {(p["id"], f["regla"], f["recinto"]) for p in ab["plantas"] for f in p["fallas"]}
    assert fallas == {
        ("familia_tipo-p2-opt-v4-d1", "sin_acceso", "bano_1"),
        ("familia_tipo-p2-opt-v4-d1", "sin_acceso", "closet_blancos_1"),
        ("familia_tipo-p2-opt-v4-d1", "sin_bano", "dorm_1"),
        ("familia_tipo-p2-opt-v4-d1", "sin_bano", "dorm_2"),
        ("familia_tipo-p2-opt-v4-d1", "habitable_sin_bano", "estudio_1"),
        ("familia_tipo-p1-max-v2-d1", "sin_bano", "dorm_2"),
        # circulación en piezas que solo se tocan por una esquina: no se llega caminando desde la entrada
        ("familia_tipo-p2-max-v3-d1", "sin_recorrido", "sala_familiar_1"),
        ("familia_tipo-p2-max-v3-d1", "sin_recorrido", "planta_abierta_1"),
        ("familia_tipo-p2-opt-v3-d1", "sin_recorrido", "sala_familiar_1"),
        ("familia_tipo-p2-opt-v3-d1", "sin_recorrido", "planta_abierta_1"),
        ("familia_tipo-p2-opt-v3-d1", "sin_recorrido", "medio_bano_1"),
        ("familia_tipo-p2-min-v2-d1", "sin_recorrido", "comedor_1"),
        ("familia_tipo-p2-min-v2-d1", "sin_recorrido", "sala_familiar_1"),
        ("familia_tipo-p2-min-v2-d1", "sin_recorrido", "medio_bano_1"),
        ("familia_tipo-p2-min-v2-d1", "sin_recorrido", "cocina_1"),
    }


def _ab(*pares):
    return [{"entre": list(e)} for e in pares]


def test_alcanzables_desde_el_exterior_y_por_la_escalera():
    from programa_34.m6_aberturas.recorridos import alcanzables
    tipos = {"e1": "escalera", "e2": "escalera", "bano": "bano", "closet": "closet_blancos", "dorm": "dorm"}
    piso = {"c1": 1, "e1": 1, "e2": 2, "c2": 2, "bano": 2, "closet": 2, "dorm": 2}
    ab = _ab(("c1", "exterior"), ("e1", "c1"), ("e2", "c2"), ("dorm", "c2"), ("bano", "closet"))
    llega = alcanzables(ab, tipos, piso)
    assert {"c1", "e1", "e2", "c2", "dorm"} <= llega and not {"bano", "closet"} & llega


def test_dormitorios_sin_bano_jack_and_jill_cumple_y_bano_ajeno_no():
    from programa_34.m6_aberturas.recorridos import dormitorios_sin_bano
    regla = _CFG["bano_de_dormitorio"]
    tipos = {"d1": "dorm", "d2": "dorm", "b": "bano", "dp": "dorm_principal", "bp": "bano_principal"}
    piso = {k: 1 for k in ("c", "d1", "d2", "b", "dp", "bp")}
    jack = _ab(("c", "exterior"), ("d1", "c"), ("d2", "c"), ("b", "d1"), ("b", "d2"))
    assert dormitorios_sin_bano(jack, tipos, piso, regla) == []
    pasillo = _ab(("c", "exterior"), ("d1", "c"), ("d2", "c"), ("b", "c"))
    assert dormitorios_sin_bano(pasillo, tipos, piso, regla) == []
    ajeno = _ab(("c", "exterior"), ("d1", "c"), ("d2", "c"), ("b", "d1"))
    assert dormitorios_sin_bano(ajeno, tipos, piso, regla) == ["d2"]
    suite = _ab(("c", "exterior"), ("d1", "c"), ("dp", "c"), ("bp", "dp"))  # el de la suite no le sirve a d1
    assert dormitorios_sin_bano(suite, {**tipos, "b": None}, piso, regla) == ["d1"]


def test_ejemplo_garaje_con_cortafuego_batiente(ejemplo):
    for p in ejemplo["plantas"]:
        hacia_casa = [a for a in p["aberturas"] if "garaje_1" in a["entre"] and a["entre"][1] != "exterior"]
        assert hacia_casa and all(a["clase"] == "cortafuego" and a["operacion"] == "batiente" for a in hacia_casa)


def test_salida_del_ejemplo_esta_al_dia(ejemplo):
    actual = cargar((RAIZ / P / "06_aberturas.yaml").read_bytes())
    assert actual == ejemplo


# --- planta sintética ------------------------------------------------------------------------------------------
#   y=12 ┌──────┬──┬────────┬──────┐     S sala (2,8.4 2.4×3.6)   C circulación (4.4,6 1.2×6)
#        │  S   │  │   M    │  K   │     M mudroom (5.6,9.6 2.4×2.4)   K closet de abrigos (8,9.6 2×2.4)
#  y=8.4 ├──────┤C ├────────┴──────┤     E entrada (2,6 2.4×2.4)   G garaje (5.6,6 4.4×3.6)
#        │  E   │  │       G       │     la vía es el lado y = 0 del lote (12 × 20)
#  y=6   └──────┴──┴───────────────┘

def _sitio(poligono=None):
    lote = {"meta": {"esquema": "entrada_sitio@1"}, "normativa": "california_generico",
            "poligono_m": poligono or [[0, 0], [12, 0], [12, 20], [0, 20]], "tipos_lado": {"L1": "via"}}
    return analizar_sitio(lote, _NORM, GENERADO, {}, {"lote": "x", "normativa": "y"})


def _plantas(cambios=None, sobrante=(), ady_extra=()):
    recintos = {"entrada_1": ("entrada", [2, 6, 2.4, 2.4]), "sala_1": ("sala", [2, 8.4, 2.4, 3.6]),
                "garaje_1": ("garaje", [5.6, 6, 4.4, 3.6]), "mudroom_1": ("mudroom", [5.6, 9.6, 2.4, 2.4]),
                "closet_abrigos_1": ("closet_abrigos", [8, 9.6, 2, 2.4])}
    recintos.update(cambios or {})
    ady = [["entrada_1", "circulacion_p1", 2.4, "puerta"], ["entrada_1", "sala_1", 2.4, "vano"],
           ["sala_1", "circulacion_p1", 3.6, "puerta"], ["garaje_1", "circulacion_p1", 3.6, "puerta"],
           ["garaje_1", "mudroom_1", 2.4, "puerta"], ["mudroom_1", "circulacion_p1", 2.4, "puerta"],
           ["mudroom_1", "closet_abrigos_1", 2.4, "puerta"], ["closet_abrigos_1", "garaje_1", 2.0, None],
           *ady_extra]
    piso = {"huella_m": [2, 6, 8, 6],
            "recintos": [{"id": k, "tipo": t, "rect_m": r} for k, (t, r) in recintos.items()],
            "circulacion": {"id": "circulacion_p1", "rects_m": [[4.4, 6, 1.2, 6]]},
            "sobrante": {"rects_m": list(sobrante)}}
    return {"meta": {"esquema": "plantas@2", "modulo": 5}, "perfil": "california",
            "plantas": [{"id": "x-d1", "pisos": {1: piso}, "adyacencias": ady}]}


def _ubicar(plantas=None, sitio=None, cfg=None, autos=1):
    env = {**_ENV, "exigencias": {"parqueaderos_min": autos}, "poligono_edificable_m": None}
    d = ubicar_aberturas(plantas or _plantas(), sitio or _sitio(), env,
                         copy.deepcopy(cfg or _CFG), GENERADO, {}, ARCHIVOS)
    return d["plantas"][0], d


def test_sintetica_exteriores():
    p, _ = _ubicar()
    ext = {a["clase"]: a for a in p["aberturas"] if a["entre"][1] == "exterior"}
    assert ext["principal"]["entre"][0] == "entrada_1" and ext["principal"]["de_m"][1] == 6.0
    assert ext["porton"]["entre"][0] == "garaje_1" and ext["porton"]["ancho_m"] == 2.44
    # al patio (fondo): la sala de 2,4 m no admite la corrediza de 1,83 m con 0,30 m de marco exterior a cada lado
    # (2,43 m), así que la lleva el mudroom (puerta_patio_servicio)
    assert ext["exterior"]["entre"][0] == "mudroom_1" and ext["exterior"]["de_m"][1] == 12.0
    assert p["fallas"] == []


def test_sintetica_porton_de_dos_autos_no_cabe():
    p, d = _ubicar(autos=2)
    assert [f["regla"] for f in p["fallas"]] == ["porton_no_cabe"]
    assert d["resumen"]["fallas_por_regla"] == {"porton_no_cabe": 1}


def test_sintetica_satelite_abre_solo_a_su_anfitrion():
    p, _ = _ubicar()
    closet = [a for a in p["aberturas"] if "closet_abrigos_1" in a["entre"]]
    assert len(closet) == 1 and set(closet[0]["entre"]) == {"closet_abrigos_1", "mudroom_1"}
    assert closet[0]["operacion"] == "corrediza"


def test_sintetica_cortafuego_hacia_la_casa():
    p, _ = _ubicar()
    gm = next(a for a in p["aberturas"] if set(a["entre"]) == {"garaje_1", "mudroom_1"})
    assert (gm["clase"], gm["abre_hacia"], gm["ancho_m"]) == ("cortafuego", "mudroom_1", 0.81)


def test_sintetica_vano_y_puertas_lejos_de_las_esquinas():
    p, _ = _ubicar()
    vano = next(a for a in p["aberturas"] if a["clase"] == "vano")
    assert set(vano["entre"]) == {"entrada_1", "sala_1"} and vano["ancho_m"] == 1.2
    for a in p["aberturas"]:
        if a["clase"] in ("puerta", "cortafuego", "principal"):
            assert a["de_m"] != [2.0, 6.0] and a["a_m"] != [10.0, 6.0]


def test_dormitorio_sin_fachada():
    cambios = {"sala_1": ("dorm", [2, 8.4, 2.4, 3.6])}
    sobrante = [[1.4, 8.4, 0.6, 3.6], [2, 12, 2.4, 0.6]]          # tapan sus dos muros exteriores
    p, _ = _ubicar(_plantas(cambios, sobrante))
    reglas = {(f["regla"], f["recinto"]) for f in p["fallas"]}
    assert {("sin_fachada", "sala_1"), ("egreso", "sala_1")} <= reglas
    assert next(c for c in p["cumplimiento"] if c["recinto"] == "sala_1")["ok"] is False


def test_dormitorio_con_ventana_de_escape():
    p, _ = _ubicar(_plantas({"sala_1": ("dorm", [2, 8.4, 2.4, 3.6])}))
    v = [x for x in p["ventanas"] if x["recinto"] == "sala_1"]
    assert any(x["egreso"] for x in v) and all(x["operacion"] == "abatible" for x in v)
    eg = _CFG["ventanas"]["egreso"]
    x = next(x for x in v if x["egreso"])
    fa, fh = _CFG["ventanas"]["neto"]["abatible"]
    assert x["ancho_m"] * fa >= eg["ancho_neto_min_m"] and x["ancho_m"] * fa * x["alto_m"] * fh >= eg["area_neta_min_suelo_m2"]


def test_lindero_a_menos_de_3_ft_sin_ventanas():
    # la sala tiene muro exterior al oeste (x = 2) y al norte (y = 12, con la puerta al patio, aquí sin vidrio para
    # que la sala pida ventanas)
    cfg = copy.deepcopy(_CFG)
    cfg["puertas"]["patio"]["vidriada"] = False
    cerca = _ubicar(sitio=_sitio([[1.3, 0], [12, 0], [12, 20], [1.3, 20]]), cfg=cfg)[0]
    lejos = _ubicar(sitio=_sitio([[0, 0], [12, 0], [12, 20], [0, 20]]), cfg=cfg)[0]
    oeste = lambda p: [v for v in p["ventanas"] if v["recinto"] == "sala_1" and v["de_m"][0] == 2.0 == v["a_m"][0]]
    assert oeste(lejos) and not oeste(cerca)


def test_lindero_entre_3_y_5_ft_limita_al_25_pct():
    """Tabla R302.1(1) (sin rociadores): de 3 a 5 ft, aberturas <= 25 % del muro."""
    cfg = copy.deepcopy(_CFG)
    cfg["general"]["separacion_lindero"]["limitado_m"] = 1.524
    cfg["ventanas"]["ancho_min_m"] = 2.0
    cfg["espacios"]["sala"]["luz"] = "opcional"
    p = _ubicar(sitio=_sitio([[0.9, 0], [12, 0], [12, 20], [0.9, 20]]), cfg=cfg)[0]
    oeste = [v for v in p["ventanas"] if v["recinto"] == "sala_1" and v["de_m"][0] == 2.0 == v["a_m"][0]]
    tope = 0.25 * 3.6 * _CFG["general"]["altura_muro_m"]
    assert sum(v["ancho_m"] * v["alto_m"] for v in oeste) <= tope + 1e-6


def test_varias_ventanas_en_un_muro_largo():
    # una sala de 4,8 × 12: necesita 4,6 m² de vidrio y solo tiene el muro oeste de 12 m
    plantas = _plantas({"sala_1": ("sala", [2, 8.4, 2.4, 3.6])})
    piso = plantas["plantas"][0]["pisos"][1]
    piso["huella_m"] = [2, 6, 8, 18]
    piso["recintos"].append({"id": "comedor_1", "tipo": "comedor", "rect_m": [2, 12, 4.8, 12]})
    piso["sobrante"]["rects_m"] = [[2, 24, 4.8, 0.6], [6.8, 12, 0.6, 12]]
    plantas["plantas"][0]["adyacencias"].append(["comedor_1", "sala_1", 2.4, "abierto"])
    p, _ = _ubicar(plantas, sitio=_sitio([[0, 0], [12, 0], [12, 30], [0, 30]]))
    v = [x for x in p["ventanas"] if x["recinto"] == "comedor_1"]
    assert len(v) >= 2
    c = next(c for c in p["cumplimiento"] if c["recinto"] == "comedor_1")
    assert c["ok"] and c["luz_m2"] >= 0.08 * 4.8 * 12 - 0.005


def test_hoja_que_choca_pasa_a_corrediza_si_hay_muro_para_el_bolsillo():
    # baño de 2,4 × 1,2 (sala_1) con puertas a la entrada (sur), a un dormitorio (norte) y a la circulación (este):
    # las hojas del sur y del norte ocupan los dos extremos y la del este choca con la del norte en cualquier posición;
    # la corrediza tampoco entra: el muro este (1,2 m) no deja 0,76 + 0,81 m para hoja y bolsillo
    cambios = {"sala_1": ("bano", [2, 8.4, 2.4, 1.2]), "closet_abrigos_1": ("dorm", [2, 9.6, 2.4, 2.4])}
    plantas = _plantas(cambios)
    plantas["plantas"][0]["adyacencias"] = [
        ["entrada_1", "circulacion_p1", 2.4, "puerta"], ["garaje_1", "circulacion_p1", 3.6, "puerta"],
        ["garaje_1", "mudroom_1", 2.4, "puerta"], ["mudroom_1", "circulacion_p1", 2.4, "puerta"],
        ["sala_1", "entrada_1", 2.4, "puerta"], ["sala_1", "closet_abrigos_1", 2.4, "puerta"],
        ["sala_1", "circulacion_p1", 1.2, "puerta"], ["closet_abrigos_1", "circulacion_p1", 2.4, "puerta"]]
    p, _ = _ubicar(plantas)
    puertas = {frozenset(a["entre"]): a for a in p["aberturas"]}
    assert puertas[frozenset({"sala_1", "entrada_1"})]["operacion"] == "batiente"
    assert puertas[frozenset({"sala_1", "closet_abrigos_1"})]["operacion"] == "batiente"
    assert frozenset({"sala_1", "circulacion_p1"}) not in puertas
    falla = [f for f in p["fallas"] if f["regla"] == "puerta_no_cabe"]
    assert len(falla) == 1 and "bolsillo" in falla[0]["detalle"]


def test_corrediza_de_bolsillo_pide_muro_libre():
    # mudroom con corrediza de bolsillo hacia la circulación por un muro de 2,4 m: entra la de 0,81 (0,81 + 0,86 de
    # bolsillo) y no la de 1,2 (1,2 + 1,25 > 2,4 - marco)
    for ancho, cabe in ((0.81, True), (1.2, False)):
        cfg = copy.deepcopy(_CFG)
        cfg["espacios"]["mudroom"].update(operacion="corrediza", puerta_m=ancho)
        p, _ = _ubicar(cfg=cfg)
        hacia_circ = [a for a in p["aberturas"] if set(a["entre"]) == {"mudroom_1", "circulacion_p1"}]
        assert bool(hacia_circ) == cabe
        if cabe:
            assert hacia_circ[0]["operacion"] == "corrediza" and hacia_circ[0]["abre_hacia"] is None


def test_closet_largo_lleva_puerta_de_medio_frente():
    # el closet de abrigos comparte 2,4 m con el mudroom: corrediza de dos hojas de 1,2 m (50 %), no la de 0,61
    p, _ = _ubicar()
    puerta = next(a for a in p["aberturas"] if "closet_abrigos_1" in a["entre"])
    assert puerta["ancho_m"] == 1.2 and puerta["operacion"] == "corrediza"
    cfg = copy.deepcopy(_CFG)
    cfg["espacios"]["closet_abrigos"]["puerta_max_m"] = 0.9
    p, _ = _ubicar(cfg=cfg)
    assert next(a for a in p["aberturas"] if "closet_abrigos_1" in a["entre"])["ancho_m"] == 0.9


def test_garaje_abre_una_sola_cortafuego_y_al_mudroom():
    p, _ = _ubicar()
    cortafuegos = [a["entre"] for a in p["aberturas"] if a["clase"] == "cortafuego"]
    assert cortafuegos == [["garaje_1", "mudroom_1"]]


def test_garaje_no_abre_a_un_dormitorio():
    plantas = _plantas({"mudroom_1": ("dorm", [5.6, 9.6, 2.4, 2.4])})
    p, d = _ubicar(plantas)
    assert not [a for a in p["aberturas"] if set(a["entre"]) == {"garaje_1", "mudroom_1"}]
    assert any("R302.5.1" in x for x in d["advertencias"])
    assert [a["entre"] for a in p["aberturas"] if a["clase"] == "cortafuego"] == [["garaje_1", "circulacion_p1"]]


def test_porton_centrado():
    p, _ = _ubicar()
    porton = next(a for a in p["aberturas"] if a["clase"] == "porton")
    assert porton["de_m"][0] + porton["a_m"][0] == pytest.approx(2 * (5.6 + 4.4 / 2))


# --- validación y vigencia -------------------------------------------------------------------------------------

@pytest.mark.parametrize("ruta, valor, campo", [
    (("espacios", "sala", "luz"), False, "espacios.sala.luz"),                   # `luz: no` en YAML es false
    (("espacios", "sala", "ventana"), "guillotina", "espacios.sala.ventana"),
    (("espacios", "dorm", "puerta_m"), 3, "espacios.dorm.puerta_m"),
    (("ventanas", "neto", "abatible"), [0.9], "ventanas.neto.abatible"),
    (("general", "luz_pct"), 0, "general.luz_pct"),
    (("puertas", "principal", "operacion"), "giratoria", "puertas.principal.operacion"),
    (("meta", "esquema"), "aberturas@1", "meta.esquema"),
])
def test_datos_invalidos(ruta, valor, campo):
    cfg = copy.deepcopy(_CFG)
    d = cfg
    for k in ruta[:-1]:
        d = d[k]
    d[ruta[-1]] = valor
    with pytest.raises(ErrorValidacion) as e:
        _ubicar(cfg=cfg)
    assert campo in [f.campo for f in e.value.fallas]


def test_05_invalido():
    plantas = _plantas()
    plantas["meta"]["modulo"] = 4
    plantas["plantas"][0]["adyacencias"].append(["a", "b", 1, "ventana"])
    with pytest.raises(ErrorValidacion) as e:
        _ubicar(plantas)
    assert [f.campo for f in e.value.fallas] == ["meta.modulo", "plantas[0].adyacencias[8]"]


def test_tipo_sin_datos_usa_por_defecto():
    p, d = _ubicar(_plantas({"closet_abrigos_1": ("bodega", [8, 9.6, 2, 2.4])}))
    assert "tipo bodega sin fila en aberturas.yaml: usa por_defecto" in d["advertencias"]


def test_con_rociadores_no_hay_franja_limitada():
    """Tabla R302.1(2) (con rociadores): el muro oeste de la sala, a 1,1 m del lindero, no tiene tope del 25 %."""
    cfg = copy.deepcopy(_CFG)
    cfg["ventanas"]["ancho_min_m"] = 2.0
    cfg["espacios"]["sala"]["luz"] = "opcional"
    p = _ubicar(sitio=_sitio([[0.9, 0], [12, 0], [12, 20], [0.9, 20]]), cfg=cfg)[0]
    oeste = [v for v in p["ventanas"] if v["recinto"] == "sala_1" and v["de_m"][0] == 2.0 == v["a_m"][0]]
    assert sum(v["ancho_m"] * v["alto_m"] for v in oeste) > 0.25 * 3.6 * _CFG["general"]["altura_muro_m"]


def test_avisos_del_garaje_separan_r302_6_y_r302_5_1(ejemplo):
    from programa_34.m6_aberturas import aplicacion as app
    r = app.ejecutar(_almacen(), "proyectos/ejemplo", GENERADO)
    muros = [a for a in r.advertencias if "comparte muro con garaje" in a]
    assert muros and all("R302.6" in a and "R302.5.1" not in a for a in muros)
    assert all("R302.6" not in a for a in r.advertencias if "R302.5.1" in a)


def test_paso_libre_cavidad_y_herrajes(ejemplo):
    desc = _CFG["puertas"]["descuento_paso_libre_m"]
    for p in ejemplo["plantas"]:
        for a in p["aberturas"]:
            assert a["paso_libre_m"] == pytest.approx(a["ancho_m"] - desc.get(a["operacion"], 0), abs=0.006)
            assert ("cavidad_m" in a) == (a["montaje"] == "bolsillo")
            if a["clase"] == "cortafuego":
                assert a["operacion"] == "batiente" and a["herrajes"]["autocierre"] and a["herrajes"]["autotrabado"]


def test_cortafuego_corrediza_es_error():
    from programa_34.m6_aberturas.datos import validar_aberturas
    cfg = copy.deepcopy(_CFG)
    cfg["puertas"]["cortafuego"]["operacion"] = "corrediza"
    assert "puertas.cortafuego.operacion" in [f.campo for f in validar_aberturas(cfg, DATOS, "california")]


def test_vigencia_02_cambiado():
    almacen = _almacen()
    almacen.archivos[RUTAS[1]] += b"# cambio\n"
    with pytest.raises(ErrorValidacion) as e:
        aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO)
    assert [(f.archivo, f.campo) for f in e.value.fallas] == [(RUTAS[0], "meta.entradas.envolvente.sha256_12")]
    r = aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO, aceptar_desactualizado=True)
    assert r.advertencias[0].startswith("desactualizado: ")


def test_vigencia_01_cambiado():
    almacen = _almacen()
    almacen.archivos[RUTAS[2]] += b"# cambio\n"
    with pytest.raises(ErrorValidacion) as e:
        aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO)
    assert [(f.archivo, f.campo) for f in e.value.fallas] == [(RUTAS[1], "meta.entradas.sitio.sha256_12")]


# --- caso de uso y CLI -----------------------------------------------------------------------------------------

def test_aplicacion_sin_io(monkeypatch):
    almacen = _almacen()

    def prohibido(*a, **k):
        raise AssertionError("el caso de uso intentó hacer I/O fuera del almacén")

    for nombre in ("read_bytes", "write_bytes", "read_text", "write_text", "open"):
        monkeypatch.setattr(Path, nombre, prohibido)
    aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO)


def _copia_repo(tmp_path: Path) -> Path:
    for r in RUTAS:
        (tmp_path / r).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(RAIZ / r, tmp_path / r)
    return tmp_path / "proyectos/ejemplo"


def test_cli_igual_que_memoria(tmp_path):
    proyecto = _copia_repo(tmp_path)
    assert cli.main([str(proyecto), "--raiz", str(tmp_path), "--generado", GENERADO]) == 0
    almacen = _almacen()
    r = aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO)
    assert almacen.archivos[r.destino] == (tmp_path / r.destino).read_bytes()


def test_cli_sin_datos_sale_con_2(tmp_path, capsys):
    proyecto = _copia_repo(tmp_path)
    (tmp_path / DATOS).unlink()
    assert cli.main([str(proyecto), "--raiz", str(tmp_path), "--generado", GENERADO]) == 2
    assert "aberturas.yaml" in capsys.readouterr().err


def test_luz_cuenta_solo_el_vidrio(ejemplo):
    # dormitorios (sin puertas al exterior): luz = ancho × alto de sus ventanas × vidrio_fraccion
    vf = _CFG["ventanas"]["vidrio_fraccion"]
    for p in ejemplo["plantas"]:
        for c in (c for c in p["cumplimiento"] if c["recinto"].startswith("dorm")):
            bruto = sum(v["ancho_m"] * v["alto_m"] for v in p["ventanas"] if v["recinto"] == c["recinto"])
            assert c["luz_m2"] == pytest.approx(bruto * vf, abs=0.006)


def test_bisagra_y_montaje(ejemplo):
    for p in ejemplo["plantas"]:
        for a in p["aberturas"]:
            assert (a["bisagra"] in ("de", "a")) == (a["operacion"] == "batiente")
            assert (a["montaje"] is not None) == (a["operacion"] == "corrediza")
            if a["montaje"] == "panel_fijo":
                assert a["entre"][1] == "exterior"
            if a["montaje"] == "dos_hojas":
                assert any(x.startswith(("closet", "despensa")) for x in a["entre"])


def test_ventilacion_mecanica_en_cocinas_y_banos(ejemplo):
    assert "150.0(o)" in ejemplo["ventilacion_mecanica_norma"]
    for p in ejemplo["plantas"]:
        filas = {v["recinto"]: v for v in p["ventilacion_mecanica"]}
        assert any(v["equipo"] == "campana" for v in filas.values())
        for rid, v in filas.items():
            assert v["equipo"] == ("campana" if rid.startswith(("cocina", "great_room", "planta_abierta"))
                                   else "extractor")
            assert v["con_ventana"] == any(w["recinto"] == rid for w in p["ventanas"])


def test_recorridos_sinteticos():
    p, _ = _ubicar()
    filas = {(f["recorrido"], f["hacia"]): f for f in p["recorridos"]}
    sala = filas[("visitas", "sala_1")]
    assert sala["pasa_por"] == ["entrada_1", "sala_1"] and sala["cruza"] == [] and sala["largo_m"] > 0
    # lo que está en `evitar` y se atraviesa cuenta como cruce (aquí, la entrada misma)
    cfg = copy.deepcopy(_CFG)
    cfg["recorridos"]["visitas"]["evitar"].append("entrada")
    p, d = _ubicar(cfg=cfg)
    sala = next(f for f in p["recorridos"] if f["hacia"] == "sala_1")
    assert sala["cruza"] == ["entrada_1"] and p["cruces"] >= 1 and d["resumen"]["plantas_con_cruces"] == 1


def test_recorridos_del_ejemplo(ejemplo):
    for p in ejemplo["plantas"]:
        assert p["cruces"] == sum(len(f["cruza"]) for f in p["recorridos"])
        familia = [f for f in p["recorridos"] if f["recorrido"] == "familia"]
        assert familia and all(f["largo_m"] is not None for f in familia)
        dos_pisos = any(x.endswith("_p2") for f in familia for x in f["pasa_por"])
        assert dos_pisos == p["id"].split("-")[1].startswith("p2")
    assert ejemplo["resumen"]["plantas_con_cruces"] == sum(1 for p in ejemplo["plantas"] if p["cruces"])


# --- ronda 3 (críticos de carpintería y normativa) -------------------------------------------------------------

def _tipos(pid):
    return {x["id"]: x["tipo"] for q in _planta05(pid)["pisos"].values() for x in q["recintos"]}


def test_ejemplo_cortafuego_abre_hacia_la_casa(ejemplo):
    for p in ejemplo["plantas"]:
        tipos = _tipos(p["id"])
        for a in p["aberturas"]:
            if a["clase"] == "cortafuego":
                assert tipos.get(a["abre_hacia"]) != "garaje", (p["id"], a)


def test_ejemplo_dos_hojas_desde_1_m_y_puertas_de_bano_desde_076(ejemplo):
    minimo = _CFG["puertas"]["dos_hojas_min_m"]
    for p in ejemplo["plantas"]:
        tipos = _tipos(p["id"])
        for a in p["aberturas"]:
            assert a["montaje"] != "dos_hojas" or a["ancho_m"] >= minimo, (p["id"], a)
            extremos = [tipos.get(e, "") for e in a["entre"]]
            if a["clase"] == "puerta" and not any("closet" in t or t == "despensa" for t in extremos) \
                    and any(t.startswith("bano") for t in extremos):
                assert a["ancho_m"] >= 0.76, (p["id"], a)


def test_ejemplo_puertas_exteriores_lejos_de_las_esquinas(ejemplo):
    marco = _CFG["general"]["marco_exterior_m"]
    for p in ejemplo["plantas"]:
        planta = _planta05(p["id"])
        rects = {x["id"]: x["rect_m"] for q in planta["pisos"].values() for x in q["recintos"]}
        for a in p["aberturas"]:
            if "exterior" not in a["entre"] or a["clase"] == "porton" or a["entre"][0] not in rects:
                continue
            x, y, w, h = rects[a["entre"][0]]
            (x1, y1), (x2, y2) = a["de_m"], a["a_m"]
            if y1 == y2:
                assert min(x1, x2) - x >= marco - 0.011 and x + w - max(x1, x2) >= marco - 0.011, (p["id"], a)
            else:
                assert min(y1, y2) - y >= marco - 0.011 and y + h - max(y1, y2) >= marco - 0.011, (p["id"], a)


def test_ejemplo_egreso_medido_en_una_hoja(ejemplo):
    hoja = _CFG["ventanas"]["hoja_max_m"]["abatible"]
    for p in ejemplo["plantas"]:
        for v in p["ventanas"]:
            if v["egreso"] and v["operacion"] == "abatible":
                n = math.ceil(v["ancho_m"] / hoja - 1e-9)
                assert v["ancho_m"] / n * _CFG["ventanas"]["neto"]["abatible"][0] >= 0.51 - 0.005, (p["id"], v)
                assert v["ancho_m"] / n >= _CFG["ventanas"]["hoja_egreso_min_m"] - 0.005, (p["id"], v)


@pytest.mark.parametrize("cambio, campo", [
    (lambda c: c["general"].update(paso_m=1e-9), "general.paso_m"),
    (lambda c: c["recorridos"]["visitas"].update(desde=["principla"]), "recorridos.visitas.desde"),
    (lambda c: c["bano_de_dormitorio"].update(dormitorios=["dormitorioo"]), "bano_de_dormitorio.dormitorios"),
    (lambda c: c["bano_de_dormitorio"].update(banos=["banoo"]), "bano_de_dormitorio.banos"),
    (lambda c: c["recorridos"]["visitas"].update(hacia=["salaa"]), "recorridos.visitas.hacia"),
    (lambda c: c["recorridos"]["familia"].update(evitar=["dormm"]), "recorridos.familia.evitar"),
    (lambda c: c.update(puerta_patio=["salaa"]), "puerta_patio"),
    (lambda c: c["bano_de_habitable"].update(dormitorios=["estudo"]), "bano_de_habitable.dormitorios"),
    (lambda c: c["recorridos"]["evacuacion"].update(hacia_salidas=["porton_x"]), "recorridos.evacuacion.hacia_salidas"),
    (lambda c: c["recorridos"]["visitas"].update(desde_tipos=["sala"]), "recorridos.visitas"),
])
def test_datos_mal_formados_de_aberturas(cambio, campo):
    from programa_34.m6_aberturas.datos import validar_aberturas
    cfg = copy.deepcopy(_CFG)
    cambio(cfg)
    assert campo in [f.campo for f in validar_aberturas(cfg, DATOS, "california")]


def test_05_con_ids_repetidos_o_adyacencias_desconocidas_es_error():
    from programa_34.comun.plantas import validar_plantas
    d = copy.deepcopy(_05)
    p = d["plantas"][0]
    p["adyacencias"].append(["no_existe_1", p["adyacencias"][0][1], 1.0, "puerta"])
    q = next(iter(p["pisos"].values()))
    q["recintos"].append(copy.deepcopy(q["recintos"][0]))
    campos = [f.campo for f in validar_plantas(d, "05.yaml")]
    assert any(c.endswith(".pisos") for c in campos) and any(".adyacencias[" in c for c in campos)


def test_recorrido_por_dentro_de_una_circulacion_en_u():
    """Dos puertas en las puntas de una U: el largo es el de la U, no la línea recta que cruza el muro del medio;
    dos piezas que solo se tocan por una esquina no se comunican."""
    from programa_34.m6_aberturas.recorridos import _distancias, piezas
    u = [[0, 0, 1, 4], [0, 4, 4, 1], [3, 0, 1, 4]]          # brazo izquierdo, fondo, brazo derecho
    d = _distancias({"A": (0.5, 0.0), "B": (3.5, 0.0)}, u, 0.6)
    assert d[("A", "B")] == pytest.approx(4 + 3 + 4) and d[("A", "B")] > 3.0   # por los medios de los bordes
    esquina = [[0, 0, 2, 2], [2, 2, 2, 2]]
    assert piezas(esquina, 0.6) == 2 and piezas(u, 0.6) == 1
    assert ("A", "B") not in _distancias({"A": (1.0, 0.0), "B": (3.0, 4.0)}, esquina, 0.6)


def test_el_paso_entre_piezas_cruza_por_donde_acorta():
    """Dos franjas largas una sobre otra con puertas en x = 0,5 a cada lado: el camino cruza el borde junto a las
    puertas (no por su punto medio, que lo alargaría unos 9 m)."""
    from programa_34.m6_aberturas.recorridos import _distancias
    d = _distancias({"A": (0.5, 0.0), "B": (0.5, 2.0)}, [[0, 0, 10, 1], [0, 1, 10, 1]], 0.914)
    assert d[("A", "B")] <= 2.1


def test_paso_min_fuera_de_rango_es_error():
    from programa_34.m6_aberturas.datos import validar_aberturas
    cfg = copy.deepcopy(_CFG)
    cfg["general"]["paso_min_m"] = 50
    assert "general.paso_min_m" in [f.campo for f in validar_aberturas(cfg, DATOS, "california")]


def _cfg_recorrido(**recorridos):
    return {"general": {"tramo_escalera_m": 4.0, "paso_min_m": 0.914}, "recorridos": recorridos}


def _ab_rec(i, a, b, x, y, clase="puerta"):
    return {"id": i, "entre": [a, b], "clase": clase, "piso": 1, "de_m": [x, y], "a_m": [x + 0.9, y]}


def test_el_recorrido_rodea_lo_que_debe_evitar_si_puede():
    """Del dormitorio a la salida: por su baño es más corto, pero tiene puerta propia al pasillo."""
    from programa_34.m6_aberturas.recorridos import medir
    tipos = {"d": "dorm", "b": "bano", "c": "circ"}
    ab = [_ab_rec("A1", "d", "b", 0, 0), _ab_rec("A2", "b", "c", 0, 1), _ab_rec("A3", "d", "c", 8, 0),
          _ab_rec("A4", "c", "exterior", 0, 2, "principal")]
    cfg = _cfg_recorrido(evacuacion={"desde_tipos": ["dorm"], "hacia_salidas": ["principal"], "evitar": ["bano"]})
    (fila,) = medir(ab, tipos, {k: 1 for k in tipos}, cfg)
    assert fila["desde"] == "d" and fila["hacia"] == "exterior" and fila["salida"] == "A4"
    assert fila["pasa_por"] == ["d", "c", "exterior"] and fila["cruza"] == []
    assert fila["largo_m"] == pytest.approx(10.0)                    # largo real, sin el castigo del rodeo
    sin_puerta = [a for a in ab if a["id"] != "A3"]
    (fila,) = medir(sin_puerta, tipos, {k: 1 for k in tipos}, cfg)
    assert fila["cruza"] == ["b"]                                      # sin otro camino, lo cruza


def test_familia_desde_cada_dormitorio_al_destino_mas_cercano(ejemplo):
    for p in ejemplo["plantas"]:
        filas = [r for r in p["recorridos"] if r["recorrido"] == "familia_dormitorios"]
        dorms = {r["id"] for q in _planta05(p["id"])["pisos"].values() for r in q["recintos"]
                 if r["tipo"] in ("dorm_principal", "dorm", "dorm_huespedes")}
        assert {r["desde"] for r in filas} == dorms, p["id"]
        evac = [r for r in p["recorridos"] if r["recorrido"] == "evacuacion"]
        assert all("garaje_1" not in r["pasa_por"] for r in evac), p["id"]


def test_r328_puerta_accesible_en_el_nivel_de_entrada(ejemplo):
    """En el ejemplo cada planta tiene un dormitorio y un baño del nivel de entrada con 0,813 m libres; con un
    mínimo imposible (1,4 m), todas fallan accesibilidad_puerta."""
    minimo = _CFG["puerta_accesible"]["paso_libre_min_m"]
    for p in ejemplo["plantas"]:
        assert not [f for f in p["fallas"] if f["regla"] == "accesibilidad_puerta"], p["id"]
        assert any(a["paso_libre_m"] >= minimo - 0.005 for a in p["aberturas"] if a["clase"] == "puerta")
    cfg = copy.deepcopy(_CFG)
    cfg["puerta_accesible"].update(paso_libre_min_m=1.4, hoja_m=1.5)
    d = ubicar_aberturas(copy.deepcopy(_05), _01, _ENV, cfg, GENERADO, {}, ARCHIVOS)
    assert all(any(f["regla"] == "accesibilidad_puerta" for f in p["fallas"]) for p in d["plantas"])


def test_anexos_del_05_no_reciben_aberturas_exteriores(ejemplo):
    """D1: un anexo (guardado) es parte de su recinto; el muro entre los dos no es exterior: ninguna ventana ni
    puerta exterior cae sobre él."""
    from programa_34.comun.yaml_io import cargar
    p5 = cargar((Path(__file__).resolve().parents[2] / "proyectos/ejemplo/05_plantas.yaml").read_bytes())
    anexos = {(p["id"], r["id"]): [a["rect_m"] for a in r["anexos"]]
              for p in p5["plantas"] for q in p["pisos"].values() for r in q["recintos"] if r.get("anexos")}
    assert anexos
    for p in ejemplo["plantas"]:
        for a in p["aberturas"]:
            if "exterior" not in a["entre"]:
                continue
            for x, y, w, h in anexos.get((p["id"], a["entre"][0]), []):
                (x1, y1), (x2, y2) = a["de_m"], a["a_m"]
                dentro = all(x - 1e-3 <= u <= x + w + 1e-3 and y - 1e-3 <= v <= y + h + 1e-3
                             for u, v in ((x1, y1), (x2, y2)))
                assert not dentro, (p["id"], a["id"])
