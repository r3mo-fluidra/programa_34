"""Módulo 1: de insumos/lote.yaml a 01_sitio.yaml (sitio@1)."""
import copy
import math
import shutil
from pathlib import Path

import pytest

from programa_34.comun.almacen import AlmacenMemoria
from programa_34.comun.errores import ErrorValidacion
from programa_34.comun.yaml_io import cargar
from programa_34.m1_sitio import __main__ as cli
from programa_34.m1_sitio import aplicacion
from programa_34.m1_sitio.sitio import analizar_sitio

RAIZ = Path(__file__).resolve().parents[2]
GENERADO = "2026-12-21T00:00:00Z"
LOTE = "proyectos/ejemplo/insumos/lote.yaml"
NORMATIVA = "datos/normativa/california_generico.yaml"
ARCHIVOS = {"lote": LOTE, "normativa": NORMATIVA}
NORMATIVA_EJEMPLO = "datos/normativa/san_diego_rs_1_7.yaml"   # lote de San Diego (2026-12-23): la que cita el lote

_LOTE = cargar((RAIZ / LOTE).read_bytes())
_NORMATIVA = cargar((RAIZ / NORMATIVA).read_bytes())
MARGEN = _NORMATIVA["arboles"]["margen_raiz_m"]


def _lote(**cambios) -> dict:
    d = copy.deepcopy(_LOTE)
    d.update(cambios)
    return d


def _analizar(entrada=None, normativa=None) -> dict:
    return analizar_sitio(copy.deepcopy(entrada or _LOTE), copy.deepcopy(normativa or _NORMATIVA),
                          GENERADO, {}, ARCHIVOS)


def _campos_fallidos(entrada=None, normativa=None) -> list[str]:
    with pytest.raises(ErrorValidacion) as e:
        _analizar(entrada, normativa)
    return [f.campo for f in e.value.fallas]


# --- medidas del lote ------------------------------------------------------------------------------------------

def test_lote_del_ejemplo():
    s = _analizar()
    assert s["lote"] == {"poligono_m": [[0.0, 0.0], [15.24, 0.0], [15.24, 30.48], [0.0, 30.48]], "area_m2": 464.5,
                         "frente_m": 15.24, "fondo_m": 30.48, "ancho_min_m": 15.24}
    assert [(x["id"], x["tipo"], x["posicion"]) for x in s["lados"]] == [
        ("L1", "via", "frente"), ("L2", "vecino", "lateral"), ("L3", "vecino", "fondo"), ("L4", "vecino", "lateral")]
    assert s["normativa"] == "san_diego_rs_1_7"   # lote de San Diego (2026-12-23)
    assert s["pendiente"] is None and s["zonas"] == [] and s["advertencias"] == []


def test_lote_8x20_de_la_spec():
    s = _analizar(_lote(poligono_m=[[0, 0], [8, 0], [8, 20], [0, 20]]))
    assert (s["lote"]["area_m2"], s["lote"]["ancho_min_m"], s["lote"]["fondo_m"]) == (160.0, 8.0, 20.0)
    assert [x["tipo"] for x in s["lados"]].count("via") == 1 and s["zonas"] == []


def test_sentido_horario_da_las_mismas_posiciones():
    s = _analizar(_lote(poligono_m=[[0, 0], [0, 30.48], [15.24, 30.48], [15.24, 0]], tipos_lado={"L4": "via"}))
    assert {x["id"]: x["posicion"] for x in s["lados"]} == {"L1": "lateral", "L2": "fondo", "L3": "lateral",
                                                            "L4": "frente"}
    assert s["lote"]["fondo_m"] == 30.48


def test_cierre_repetido_se_acepta():
    s = _analizar(_lote(poligono_m=[[0, 0], [8, 0], [8, 20], [0, 20], [0, 0]]))
    assert len(s["lados"]) == 4


def test_lote_rotado():
    a = math.radians(30)
    rot = [[round(x * math.cos(a) - y * math.sin(a), 4), round(x * math.sin(a) + y * math.cos(a), 4)]
           for x, y in [[0, 0], [8, 0], [8, 20], [0, 20]]]
    s = _analizar(_lote(poligono_m=rot))
    assert s["lote"]["area_m2"] == 160.0
    assert s["lote"]["ancho_min_m"] == pytest.approx(8.0, abs=0.01)
    assert s["lote"]["fondo_m"] == pytest.approx(20.0, abs=0.01)


def test_lote_de_esquina_y_trapecio():
    # trapecio: fondo más angosto; dos vías (esquina): la más corta es el frente (regla común en las ordenanzas de
    # California), la otra es lateral_via
    s = _analizar(_lote(poligono_m=[[0, 0], [12, 0], [10, 20], [0, 20]], tipos_lado={"L1": "via", "L4": "via"}))
    pos = {x["id"]: (x["tipo"], x["posicion"]) for x in s["lados"]}
    assert pos == {"L1": ("via", "frente"), "L2": ("vecino", "lateral"), "L3": ("vecino", "fondo"),
                   "L4": ("via", "lateral_via")}
    assert s["lote"]["frente_m"] == 12.0      # solo el lado frente (antes sumaba las dos vías: 32)
    assert s["lote"]["area_m2"] == 220.0


def test_esquina_del_ejemplo_frente_en_la_via_corta():
    s = _analizar(_lote(tipos_lado={"L1": "via", "L4": "via"}))
    assert {x["id"]: x["posicion"] for x in s["lados"]} == {"L1": "frente", "L2": "lateral", "L3": "fondo",
                                                            "L4": "lateral_via"}
    # al revés (las vías en L2 y L3): el frente sigue siendo la corta, L3
    s = _analizar(_lote(tipos_lado={"L2": "via", "L3": "via"}))
    assert next(x["id"] for x in s["lados"] if x["posicion"] == "frente") == "L3"


def test_frente_partido_cuenta_la_calle_entera():
    # la calle de abajo en dos tramos (con quiebre real): 8 + 8 m; la lateral, 14 m: el frente es la lateral
    s = _analizar(_lote(poligono_m=[[0, 0], [8, -0.5], [16, 0], [16, 14], [0, 14]],
                        tipos_lado={"L1": "via", "L2": "via", "L3": "via"}))
    assert next(x["id"] for x in s["lados"] if x["posicion"] == "frente") == "L3"


def test_lote_pasante_via_opuesta_es_fondo_con_aviso():
    s = _analizar(_lote(tipos_lado={"L1": "via", "L3": "via"}))
    pos = {x["id"]: x["posicion"] for x in s["lados"]}
    assert pos["L1"] == "frente" and pos["L3"] == "fondo"
    assert any("lote pasante" in a for a in s["advertencias"])


def test_vecino_que_mira_a_la_calle_avisa():
    # lote bandera simplificado: el cuerpo detrás del vecino de adelante tiene un lado vecino que mira a la calle
    s = _analizar(_lote(poligono_m=[[6, 0], [10, 0], [10, 10], [20, 10], [20, 30], [0, 30], [0, 10], [6, 10]],
                        tipos_lado={"L1": "via"}))
    assert any("vecino orientado hacia la calle" in a for a in s["advertencias"])


def test_vertice_colineal_es_error():
    assert "poligono_m" in _campos_fallidos(_lote(poligono_m=[[0, 0], [10, 0], [15.24, 0], [15.24, 30.48],
                                                              [0, 30.48]]))


def test_patio_se_respeta():
    s = _analizar(_lote(tipos_lado={"L1": "via", "L3": "patio"}))
    assert s["lados"][2]["tipo"] == "patio" and s["lados"][2]["posicion"] == "fondo"


# --- zonas -----------------------------------------------------------------------------------------------------

def test_arbol_conservado_da_una_zona():
    arbol = {"id": "A1", "centro_m": [7.62, 15.0], "copa_radio_m": 3.0, "conservar": True}
    s = _analizar(_lote(arboles=[arbol]))
    assert len(s["zonas"]) == 1
    z = s["zonas"][0]
    assert (z["id"], z["tipo"], z["motivo"], z["origen"]) == ("Z1", "no_construible", "arbol_conservado", "A1")
    radio = 3.0 + MARGEN
    assert z["area_m2"] == pytest.approx(math.pi * radio ** 2, rel=0.04)    # 16 lados: ~2,5 % menos que el círculo
    assert all(math.dist(p, [7.62, 15.0]) == pytest.approx(radio, abs=0.01) for p in z["poligono_m"])


def test_arbol_no_conservado_no_da_zona():
    arbol = {"id": "A1", "centro_m": [7.62, 15.0], "copa_radio_m": 3.0, "conservar": False}
    assert _analizar(_lote(arboles=[arbol]))["zonas"] == []


def test_arbol_en_el_borde_se_recorta_al_lote():
    arbol = {"id": "A1", "centro_m": [0.0, 15.0], "copa_radio_m": 2.0, "conservar": True}
    z = _analizar(_lote(arboles=[arbol]))["zonas"][0]
    assert all(p[0] >= 0 for p in z["poligono_m"])
    assert z["area_m2"] == pytest.approx(math.pi * (2.0 + MARGEN) ** 2 / 2, rel=0.04)


def test_arbol_del_vecino_fuera_del_lote_es_advertencia():
    arbol = {"id": "A9", "centro_m": [-20.0, 15.0], "copa_radio_m": 2.0, "conservar": True}
    s = _analizar(_lote(arboles=[arbol]))
    assert s["zonas"] == [] and s["advertencias"] == ["árbol A9: su zona queda fuera del lote (no se resta nada)"]


def test_servidumbre_es_zona_y_numeracion_sigue():
    arbol = {"id": "A1", "centro_m": [7.62, 15.0], "copa_radio_m": 1.0, "conservar": True}
    serv = {"id": "S1", "poligono_m": [[0, 28.48], [15.24, 28.48], [15.24, 30.48], [0, 30.48]]}
    s = _analizar(_lote(arboles=[arbol], servidumbres=[serv]))
    assert [(z["id"], z["motivo"], z["origen"]) for z in s["zonas"]] == [
        ("Z1", "arbol_conservado", "A1"), ("Z2", "servidumbre", "S1")]
    assert s["zonas"][1]["area_m2"] == 30.5


def test_recorte_en_dos_piezas_da_dos_zonas():
    # una U invertida que sale del lote por el fondo: dentro quedan dos patas separadas, no su envolvente convexa
    serv = {"id": "S1", "poligono_m": [[1, 28], [4, 28], [4, 32], [11, 32], [11, 28], [14, 28], [14, 33], [1, 33]]}
    s = _analizar(_lote(servidumbres=[serv]))
    assert [(z["id"], z["origen"], z["area_m2"]) for z in s["zonas"]] == [("Z1", "S1", 7.4), ("Z2", "S1", 7.4)]


def test_accesos_y_servicios_se_copian():
    s = _analizar(_lote(accesos=[{"lado": "L1", "punto_m": [7.62, 0]}],
                        servicios=[{"tipo": "agua", "punto_m": [1, 0]}]))
    assert s["accesos"] == [{"lado": "L1", "punto_m": [7.62, 0.0]}]
    assert s["servicios"] == [{"tipo": "agua", "punto_m": [1.0, 0.0]}]


def test_claves_desconocidas_son_advertencia():
    s = _analizar(_lote(cotas=[[0, 0, 100]]))
    assert s["advertencias"] == ["clave desconocida ignorada: cotas"]


# --- validación ------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("cambios, campo", [
    ({"poligono_m": [[0, 0], [1, 0]]}, "poligono_m"),
    ({"poligono_m": [[0, 0], [10, 10], [10, 0], [0, 10]]}, "poligono_m"),                 # moño: se autointersecta
    ({"poligono_m": [[0, 0], [1, 0], [2, 0]]}, "poligono_m"),                              # área 0
    ({"poligono_m": [[0, 0], [8, 0], [8, 0], [0, 20]]}, "poligono_m"),                     # vértice repetido
    ({"poligono_m": "rectangulo"}, "poligono_m"),
    ({"tipos_lado": {"L1": "calle"}}, "tipos_lado.L1"),
    ({"tipos_lado": {"L1": "via", "L9": "patio"}}, "tipos_lado.L9"),
    ({"tipos_lado": {}}, "tipos_lado"),
    ({"normativa": "../secreto"}, "normativa"),
    ({"arboles": [{"id": "A1", "centro_m": [1, 1], "copa_radio_m": 0, "conservar": True}]}, "arboles[0].copa_radio_m"),
    ({"arboles": [{"id": "A1", "centro_m": [1, 1], "copa_radio_m": 2, "conservar": "si"}]}, "arboles[0].conservar"),
    ({"arboles": [{"id": "A1", "centro_m": [1], "copa_radio_m": 2, "conservar": True}]}, "arboles[0].centro_m"),
    ({"arboles": [{"id": "X", "centro_m": [1, 1], "copa_radio_m": 2, "conservar": True}],
      "servidumbres": [{"id": "X", "poligono_m": [[0, 0], [1, 0], [1, 1]]}]}, "servidumbres[0].id"),
    ({"servidumbres": [{"id": "S1", "poligono_m": [[0, 0], [1, 0]]}]}, "servidumbres[0].poligono_m"),
    ({"accesos": [{"lado": "L2", "punto_m": [15.24, 3]}]}, "accesos[0].lado"),
    ({"accesos": [{"lado": "L1", "punto_m": [7, 5]}]}, "accesos[0].punto_m"),
    ({"accesos": [{"lado": ["L1"], "punto_m": [7, 0]}]}, "accesos[0].lado"),
    ({"servicios": [{"tipo": "acueducto", "punto_m": [1, 0]}]}, "servicios[0].tipo"),
    ({"servicios": [{"tipo": "gas", "punto_m": [-5, 0]}]}, "servicios[0].punto_m"),
    ({"meta": {"esquema": "entrada_sitio@9"}}, "meta.esquema"),
])
def test_entrada_invalida(cambios, campo):
    assert campo in _campos_fallidos(_lote(**cambios))


def test_normativa_sin_margen_de_raiz():
    norm = copy.deepcopy(_NORMATIVA)
    del norm["arboles"]
    assert _campos_fallidos(normativa=norm) == ["arboles.margen_raiz_m"]


def test_junta_todas_las_fallas():
    campos = _campos_fallidos(_lote(tipos_lado={"L1": "calle"}, servicios="agua"))
    assert {"tipos_lado.L1", "tipos_lado", "servicios"} <= set(campos)


# --- caso de uso y CLI -----------------------------------------------------------------------------------------

def _almacen() -> AlmacenMemoria:
    # lote de San Diego (2026-12-23)
    return AlmacenMemoria({r: (RAIZ / r).read_bytes() for r in (LOTE, NORMATIVA_EJEMPLO)})


def test_aplicacion_escribe_01_con_entradas():
    almacen = _almacen()
    r = aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO)
    assert r.destino == "proyectos/ejemplo/01_sitio.yaml"
    assert cargar(almacen.archivos[r.destino]) == r.sitio
    assert r.sitio["meta"]["esquema"] == "sitio@1" and r.sitio["meta"]["modulo"] == 1
    assert {k: v["archivo"] for k, v in r.sitio["meta"]["entradas"].items()} == {
        "lote": LOTE, "normativa": NORMATIVA_EJEMPLO}   # lote de San Diego (2026-12-23)


def test_salida_del_ejemplo_esta_al_dia():
    almacen = _almacen()
    r = aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO)
    actual = cargar((RAIZ / r.destino).read_bytes())
    del actual["meta"]["generado"], r.sitio["meta"]["generado"]
    assert actual == r.sitio


def test_aplicacion_sin_io(monkeypatch):
    almacen = _almacen()

    def prohibido(*a, **k):
        raise AssertionError("el caso de uso intentó hacer I/O fuera del almacén")

    for nombre in ("read_bytes", "write_bytes", "read_text", "write_text", "open"):
        monkeypatch.setattr(Path, nombre, prohibido)
    aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO)


def test_aplicacion_normativa_inexistente():
    almacen = _almacen()
    # lote de San Diego (2026-12-23)
    almacen.archivos[LOTE] = almacen.archivos[LOTE].replace(b"normativa: san_diego_rs_1_7", b"normativa: marte", 1)
    with pytest.raises(ErrorValidacion) as e:
        aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO)
    assert [f.archivo for f in e.value.fallas] == ["datos/normativa/marte.yaml"]
    assert "proyectos/ejemplo/01_sitio.yaml" not in almacen.archivos


def _copia_repo(tmp_path: Path) -> Path:
    shutil.copytree(RAIZ / "datos", tmp_path / "datos")
    (tmp_path / "proyectos/ejemplo/insumos").mkdir(parents=True)
    shutil.copy(RAIZ / LOTE, tmp_path / LOTE)
    return tmp_path / "proyectos/ejemplo"


def test_cli_igual_que_memoria(tmp_path):
    proyecto = _copia_repo(tmp_path)
    assert cli.main([str(proyecto), "--raiz", str(tmp_path), "--generado", GENERADO]) == 0
    almacen = _almacen()
    r = aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO)
    assert almacen.archivos[r.destino] == (tmp_path / r.destino).read_bytes()


def test_cli_entrada_invalida_sale_con_2(tmp_path, capsys):
    proyecto = _copia_repo(tmp_path)
    (tmp_path / LOTE).write_text((RAIZ / LOTE).read_text().replace("{L1: via}", "{L1: calle}"))
    assert cli.main([str(proyecto), "--raiz", str(tmp_path), "--generado", GENERADO]) == 2
    assert "tipos_lado" in capsys.readouterr().err
    assert not (proyecto / "01_sitio.yaml").exists()


# --- ronda 4: calles por tramos seguidos y frente fijo (decisión 24) --------------------------------------------

def _pos(s) -> dict:
    return {x["id"]: x["posicion"] for x in s["lados"]}


def test_calle_curva_da_el_frente_en_su_tramo_principal():
    """L1, L2 y L3 son una sola calle que gira 30° por tramo (60° en total): frente L1, fondo L5."""
    s = _analizar(_lote(poligono_m=[[0, 0], [10, 0], [11.73, 1], [12.73, 2.73], [12.73, 30], [0, 30]],
                        tipos_lado={"L1": "via", "L2": "via", "L3": "via"}))
    assert _pos(s)["L1"] == "frente" and _pos(s)["L5"] == "fondo"
    assert s["lote"]["frente_m"] == pytest.approx(14.0, abs=0.02)


def test_rotonda_se_parte_en_dos_calles():
    import math
    pts, ang = [[0.0, 0.0]], 0
    for _ in range(4):
        x, y = pts[-1]
        pts.append([round(x + 5 * math.cos(math.radians(ang)), 3), round(y + 5 * math.sin(math.radians(ang)), 3)])
        ang += 30
    pts.append([pts[-1][0] - 20, pts[-1][1] + 5])
    s = _analizar(_lote(poligono_m=pts, tipos_lado={f"L{i}": "via" for i in range(1, 5)}))
    assert s["lote"]["frente_m"] == pytest.approx(10.0, abs=0.02)            # media rotonda: dos tramos de 5 m
    assert sum(1 for v in _pos(s).values() if v == "lateral_via") == 3


def test_frente_partido_mide_la_calle_entera():
    s = _analizar(_lote(poligono_m=[[0, 0], [8, -0.5], [16, 0], [16, 30], [0, 30]],
                        tipos_lado={"L1": "via", "L2": "via"}))
    assert s["lote"]["frente_m"] == pytest.approx(16.03, abs=0.01)
    assert any("tramo de la calle del frente" in a for a in s["advertencias"])


def test_frente_fijo_en_la_entrada():
    s = _analizar(_lote(tipos_lado={"L1": "via", "L2": "via"}, frente="L2"))
    assert _pos(s)["L2"] == "frente" and _pos(s)["L1"] == "lateral_via"
    assert "frente" in _campos_fallidos(_lote(tipos_lado={"L1": "via"}, frente="L3"))
