"""Módulo 2: de 01_sitio.yaml + normativa a 02_envolvente.yaml (envolvente@1)."""
import copy
import math
import shutil
from pathlib import Path

import pytest

from programa_34.comun.almacen import AlmacenMemoria
from programa_34.comun.envolvente import validar_envolvente
from programa_34.comun.errores import ErrorValidacion
from programa_34.comun.yaml_io import cargar
from programa_34.m1_sitio.sitio import analizar_sitio
from programa_34.m2_envolvente import __main__ as cli
from programa_34.m2_envolvente import aplicacion
from programa_34.m2_envolvente.envolvente import calcular_envolvente
from programa_34.m3_programa import aplicacion as m3

RAIZ = Path(__file__).resolve().parents[2]
GENERADO = "2026-12-21T00:00:00Z"
LOTE = "proyectos/ejemplo/insumos/lote.yaml"
SITIO = "proyectos/ejemplo/01_sitio.yaml"
NORMATIVA = "datos/normativa/california_generico.yaml"
ARCHIVOS = {"sitio": SITIO, "normativa": NORMATIVA}
NORMATIVA_EJEMPLO = "datos/normativa/san_diego_rs_1_7.yaml"   # lote de San Diego (2026-12-23): la que cita el lote

_LOTE = cargar((RAIZ / LOTE).read_bytes())
_NORMATIVA = cargar((RAIZ / NORMATIVA).read_bytes())
_NORMATIVA_EJEMPLO = cargar((RAIZ / NORMATIVA_EJEMPLO).read_bytes())
_02 = cargar((RAIZ / "proyectos/ejemplo/02_envolvente.yaml").read_bytes())
RET = _NORMATIVA["retiros_m"]


def _sitio(**cambios) -> dict:
    lote = copy.deepcopy(_LOTE)
    lote.update(cambios)
    return analizar_sitio(lote, copy.deepcopy(_NORMATIVA), GENERADO, {}, {"lote": LOTE, "normativa": NORMATIVA})


def _env(sitio=None, normativa=None) -> dict:
    return calcular_envolvente(copy.deepcopy(sitio or _sitio()), copy.deepcopy(normativa or _NORMATIVA),
                               GENERADO, {}, ARCHIVOS)


def _norm(**cambios) -> dict:
    n = copy.deepcopy(_NORMATIVA)
    n.update(cambios)
    return n


def _campos_fallidos(sitio=None, normativa=None) -> list[str]:
    with pytest.raises(ErrorValidacion) as e:
        _env(sitio, normativa)
    return [f.campo for f in e.value.fallas]


# --- contrato: el lote del ejemplo reproduce el 02 actual ------------------------------------------------------

def test_reproduce_02_actual():
    e = _env(normativa=_NORMATIVA_EJEMPLO)   # lote de San Diego (2026-12-23)
    claves = [k for k in _02 if k != "meta"]
    assert {k: e[k] for k in claves} == {k: _02[k] for k in claves}
    assert e["advertencias"] == []
    assert validar_envolvente(e, "02_envolvente.yaml") == []


def test_calculo_a_mano_8x20():
    sitio = _sitio(poligono_m=[[0, 0], [8, 0], [8, 20], [0, 20]])
    n = _norm(retiros_m={"frente": 3, "fondo": 5, "lateral": 0}, ocupacion_max_pct=100,
              indice_construccion_max=1.2)
    e = _env(sitio, n)
    assert e["poligono_edificable_m"] == [[0.0, 3.0], [8.0, 3.0], [8.0, 15.0], [0.0, 15.0]]
    assert (e["huella_max_m2"], e["area_construible_m2"], e["ancho_util_m"]) == (96.0, 192.0, 8.0)


def test_topes_de_ocupacion_e_indice():
    e = _env(normativa=_norm(ocupacion_max_pct=20, indice_construccion_max=5))
    assert e["huella_max_m2"] == pytest.approx(0.2 * 464.5, abs=0.05)
    assert e["area_construible_m2"] == pytest.approx(e["huella_max_m2"] * 2, abs=0.1)


def test_un_poligono_por_piso():
    e = _env(normativa=_norm(pisos_max=3))
    assert list(e["poligonos_por_piso_m"]) == [1, 2, 3]
    assert all(p == e["poligono_edificable_m"] for p in e["poligonos_por_piso_m"].values())


def test_lote_rotado_da_el_mismo_ancho_util():
    a = math.radians(25)
    rot = [[x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)]
           for x, y in _LOTE["poligono_m"]]
    e = _env(_sitio(poligono_m=rot))
    assert e["ancho_util_m"] == pytest.approx(12.2, abs=0.01)
    assert e["huella_max_m2"] == 209.0


# --- zonas -----------------------------------------------------------------------------------------------------

def test_arbol_en_el_centro_reduce_la_huella_en_el_area_de_su_zona():
    arbol = {"id": "A1", "centro_m": [7.62, 16.0], "copa_radio_m": 2.0, "conservar": True}
    sitio = _sitio(arboles=[arbol])
    n = _norm(ocupacion_max_pct=100)
    sin, con = _env(normativa=n), _env(sitio, n)
    assert sin["huella_max_m2"] - con["huella_max_m2"] == pytest.approx(sitio["zonas"][0]["area_m2"], abs=0.1)
    assert con["ancho_util_m"] < sin["ancho_util_m"]


def test_servidumbre_al_fondo_da_un_rectangulo_mas_corto():
    serv = {"id": "S1", "poligono_m": [[0, 20], [15.24, 20], [15.24, 30.48], [0, 30.48]]}
    e = _env(_sitio(servidumbres=[serv]))
    assert e["poligono_edificable_m"] == [[1.52, 6.1], [13.72, 6.1], [13.72, 20.0], [1.52, 20.0]]
    assert e["ancho_util_m"] == 12.2


def test_franja_que_parte_el_poligono_usa_la_mayor_pieza():
    serv = {"id": "S1", "poligono_m": [[0, 10], [15.24, 10], [15.24, 11], [0, 11]]}
    e = _env(_sitio(servidumbres=[serv]))
    assert e["poligono_edificable_m"] == [[1.52, 11.0], [13.72, 11.0], [13.72, 25.91], [1.52, 25.91]]
    assert e["advertencias"] == ["el polígono edificable quedó en 2 partes: se usa la mayor"]


def test_costo_extra_se_recorta_y_pasa_adelante():
    sitio = _sitio()
    sitio["zonas"] = [{"id": "Z9", "tipo": "costo_extra", "motivo": "pendiente", "sobrecosto_pct": 12,
                       "poligono_m": [[0, 20], [15.24, 20], [15.24, 30.48], [0, 30.48]]}]
    e = _env(sitio)
    assert e["zonas_costo_extra"] == [{"id": "Z9", "sobrecosto_pct": 12, "area_m2": round(12.2 * 5.91, 1)}]
    assert e["huella_max_m2"] == 209.0          # costo_extra no se resta


# --- no edificable ---------------------------------------------------------------------------------------------

def test_retiros_que_se_comen_el_lote():
    e = _env(_sitio(poligono_m=[[0, 0], [8, 0], [8, 9], [0, 9]]))
    assert e["edificable"] is False and e["motivo"] == "los retiros y las zonas no construibles no dejan área"
    assert e["poligono_edificable_m"] is None and e["huella_max_m2"] == 0.0
    assert validar_envolvente(e, "02_envolvente.yaml") == []


def test_lote_angosto_no_edificable():
    e = _env(_sitio(poligono_m=[[0, 0], [6, 0], [6, 30], [0, 30]]))
    assert e["edificable"] is False and e["ancho_util_m"] == pytest.approx(6 - 2 * RET["lateral"], abs=0.01)
    assert e["motivo"].startswith("ancho útil 2.96 m menor que el mínimo habitable")


# --- validación ------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("cambios, campo", [
    ({"retiros_m": {"frente": 6.1, "fondo": 4.57}}, "retiros_m.lateral"),
    ({"retiros_m": "6.1"}, "retiros_m"),
    ({"ocupacion_max_pct": 0}, "ocupacion_max_pct"),
    ({"indice_construccion_max": -1}, "indice_construccion_max"),
    ({"pisos_max": 1.5}, "pisos_max"),
    ({"ancho_min_habitable_m": None}, "ancho_min_habitable_m"),
    ({"reglas_computo": {"parqueadero_cuenta_ic": "no", "escalera_cuenta_ic": True}}, "reglas_computo"),
    ({"exigencias": {"parqueaderos_min": 2}}, "exigencias"),
    ({"meta": {"esquema": "normativa@2"}}, "meta.esquema"),
])
def test_normativa_invalida(cambios, campo):
    assert campo in _campos_fallidos(normativa=_norm(**cambios))


def test_sitio_invalido():
    s = _sitio()
    s["meta"]["modulo"] = 2
    s["lados"][0]["posicion"] = "arriba"
    s["zonas"] = [{"id": "Z1", "tipo": "costo_extra", "poligono_m": [[0, 0], [1, 0], [1, 1]]}]
    assert _campos_fallidos(sitio=s) == ["meta.modulo", "lados[0]", "lados", "zonas[0]"]   # lados: sin frente


def test_normativa_cambiada_despues_del_01():
    s = _sitio()
    s["meta"]["entradas"] = {"normativa": {"archivo": NORMATIVA, "sha256_12": "000000000000"}}
    with pytest.raises(ErrorValidacion) as e:
        calcular_envolvente(s, copy.deepcopy(_NORMATIVA), GENERADO,
                            {"normativa": {"archivo": NORMATIVA, "sha256_12": "111111111111"}}, ARCHIVOS)
    assert [f.campo for f in e.value.fallas] == ["meta.entradas.normativa.sha256_12"]


# --- caso de uso, CLI y contrato con m3 ------------------------------------------------------------------------

def _almacen() -> AlmacenMemoria:
    # lote de San Diego (2026-12-23)
    return AlmacenMemoria({r: (RAIZ / r).read_bytes() for r in (SITIO, NORMATIVA_EJEMPLO)})


def test_aplicacion_escribe_02_con_entradas():
    almacen = _almacen()
    r = aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO)
    assert r.destino == "proyectos/ejemplo/02_envolvente.yaml"
    assert cargar(almacen.archivos[r.destino]) == r.envolvente
    assert {k: v["archivo"] for k, v in r.envolvente["meta"]["entradas"].items()} == {
        "sitio": SITIO, "normativa": NORMATIVA_EJEMPLO}   # lote de San Diego (2026-12-23)


def test_aplicacion_sin_io(monkeypatch):
    almacen = _almacen()

    def prohibido(*a, **k):
        raise AssertionError("el caso de uso intentó hacer I/O fuera del almacén")

    for nombre in ("read_bytes", "write_bytes", "read_text", "write_text", "open"):
        monkeypatch.setattr(Path, nombre, prohibido)
    aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO)


def test_aplicacion_normativa_editada_despues_del_01():
    almacen = _almacen()
    almacen.archivos[NORMATIVA_EJEMPLO] += b"# cambio\n"   # lote de San Diego (2026-12-23)
    with pytest.raises(ErrorValidacion) as e:
        aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO)
    assert [(f.archivo, f.campo) for f in e.value.fallas] == [(SITIO, "meta.entradas.normativa.sha256_12")]


def _copia_repo(tmp_path: Path) -> Path:
    shutil.copytree(RAIZ / "datos", tmp_path / "datos")
    (tmp_path / "proyectos/ejemplo").mkdir(parents=True)
    shutil.copy(RAIZ / SITIO, tmp_path / SITIO)
    return tmp_path / "proyectos/ejemplo"


def test_cli_igual_que_memoria(tmp_path):
    proyecto = _copia_repo(tmp_path)
    assert cli.main([str(proyecto), "--raiz", str(tmp_path), "--generado", GENERADO]) == 0
    almacen = _almacen()
    r = aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO)
    assert almacen.archivos[r.destino] == (tmp_path / r.destino).read_bytes()


def test_cli_sin_01_sale_con_2(tmp_path, capsys):
    proyecto = _copia_repo(tmp_path)
    (tmp_path / SITIO).unlink()
    assert cli.main([str(proyecto), "--raiz", str(tmp_path), "--generado", GENERADO]) == 2
    assert "01_sitio.yaml" in capsys.readouterr().err


def test_m3_sobre_salida_de_m2_da_el_mismo_03():
    archivos_m3 = ["proyectos/ejemplo/00_brief.yaml", "proyectos/ejemplo/02_envolvente.yaml",
                   "datos/perfiles/california/catalogo_espacios.yaml", "datos/perfiles/california/factores.yaml"]
    actual = AlmacenMemoria({r: (RAIZ / r).read_bytes() for r in archivos_m3})
    nuevo = AlmacenMemoria(dict(actual.archivos))
    salida_m2 = _almacen()
    aplicacion.ejecutar(salida_m2, "proyectos/ejemplo", GENERADO)
    nuevo.archivos[archivos_m3[1]] = salida_m2.archivos[archivos_m3[1]]
    a = m3.ejecutar(actual, "proyectos/ejemplo", GENERADO).programa
    b = m3.ejecutar(nuevo, "proyectos/ejemplo", GENERADO).programa
    for p in (a, b):
        del p["meta"]["entradas"]["envolvente"]
    assert a == b


def test_frente_del_ejemplo():
    assert _env()["frente"] == {"lado": "L1", "normal": [0.0, -1.0], "borde_m": [[1.52, 6.1], [13.72, 6.1]]}


def test_esquina_usa_el_retiro_lateral_via():
    # L1 (y = 0) es frente por ser la vía más corta; L4 (x = 0) es la otra vía: retiro lateral_via (10 ft)
    e = _env(_sitio(tipos_lado={"L1": "via", "L4": "via"}))
    ys = [p[1] for p in e["poligono_edificable_m"]]
    xs = [p[0] for p in e["poligono_edificable_m"]]
    assert min(ys) == pytest.approx(RET["frente"], abs=0.01) and min(xs) == pytest.approx(RET["lateral_via"], abs=0.01)
    assert e["frente"]["lado"] == "L1" and e["frente"]["normal"] == [0.0, -1.0]
    assert e["ancho_util_m"] >= 10.6           # con el frente en la vía larga quedaba una franja de 4,57 m
    # sin retiros_m.lateral_via vale el lateral
    n = _norm(retiros_m={k: v for k, v in RET.items() if k != "lateral_via"})
    e = _env(_sitio(tipos_lado={"L1": "via", "L4": "via"}), n)
    assert min(p[0] for p in e["poligono_edificable_m"]) == pytest.approx(RET["lateral"], abs=0.01)


def test_aviso_r302_con_retiro_lateral_menor_de_5_ft():
    """Sin rociadores, tabla R302.1(1): avisa bajo 5 ft. Con rociadores (R309.2), tabla (2): solo bajo 3 ft."""
    sin = {"rociadores": False}
    assert not [a for a in _env(normativa=_norm(**sin))["advertencias"] if "R302.1" in a]   # 1,52 m = 5 ft
    e = _env(normativa=_norm(retiros_m={**RET, "lateral": 0.92}, **sin))
    avisos = [a for a in e["advertencias"] if "R302.1" in a]
    assert len(avisos) == 2 and all("limitadas" in a for a in avisos)       # L2 y L4
    e = _env(normativa=_norm(retiros_m={**RET, "lateral": 0.5}, **sin))
    assert all("no admite aberturas" in a for a in e["advertencias"] if "R302.1" in a)
    e = _env(normativa=_norm(retiros_m={**RET, "lateral": 0.92}))           # con rociadores
    assert not [a for a in e["advertencias"] if "R302.1" in a]
    e = _env(normativa=_norm(retiros_m={**RET, "lateral": 0.5}))
    assert [a for a in e["advertencias"] if "R302.1(2)" in a]


def test_tramo_de_la_calle_del_frente_lleva_retiro_de_frente():
    """Frente quebrado (8 + 8 m con 7° de quiebre) y una lateral larga: los dos tramos de abajo son la calle más
    corta; el segundo es lateral_via en el 01 pero el m2 le aplica 6,10 m, no 3,05."""
    s = _sitio(poligono_m=[[0, 0], [8, -1], [16, 0], [16, 30], [0, 30]],
               tipos_lado={"L1": "via", "L2": "via", "L3": "via"})
    e = _env(s)
    assert [a for a in e["advertencias"] if "tramo de la calle del frente" in a]
    from shapely.geometry import LineString, Polygon
    for tramo in ([[0, 0], [8, -1]], [[8, -1], [16, 0]]):
        assert Polygon(e["poligono_edificable_m"]).distance(LineString(tramo)) >= 6.10 - 0.02


def test_lote_pasante_lleva_retiro_de_frente_en_las_dos_calles():
    e = _env(_sitio(tipos_lado={"L1": "via", "L3": "via"}))
    assert max(y for x, y in e["poligono_edificable_m"]) == pytest.approx(30.48 - 6.10, abs=0.02)


def test_norma_ref_y_rociadores_mal_formados():
    assert "norma_ref" in _campos_fallidos(normativa=_norm(norma_ref={"codigo": "CRC", "edicion": "2025"}))
    assert "rociadores" in _campos_fallidos(normativa=_norm(rociadores="si"))


def test_aviso_sin_ancho_para_garaje_doble():
    assert not [a for a in _env()["advertencias"] if "garaje" in a]
    angosto = _sitio(poligono_m=[[0, 0], [8.6, 0], [8.6, 30.48], [0, 30.48]])   # 8,6 − 2 × 1,52 = 5,56 m
    e = _env(angosto)
    assert e["edificable"] and [a for a in e["advertencias"] if "garaje de 2 auto(s)" in a]
    e = _env(angosto, _norm(exigencias={"parqueaderos_min": 1, "patio_min_m2": 0}))
    assert not [a for a in e["advertencias"] if "garaje" in a]


@pytest.mark.parametrize("borde", ["xy", 5, {}, [[0, 0]], [[0, 0], [1, "a"]]])
def test_frente_borde_mal_formado_es_error_de_validacion(borde):
    d = copy.deepcopy(_02)
    d["frente"]["borde_m"] = borde
    assert "frente" in [f.campo for f in validar_envolvente(d, "02.yaml")]


def test_02_con_numeros_no_finitos_es_error():
    d = copy.deepcopy(_02)
    d["area_lote_m2"] = float("inf")
    d["huella_max_m2"] = float("nan")
    assert {"area_lote_m2", "huella_max_m2"} <= {f.campo for f in validar_envolvente(d, "02.yaml")}


def _lados_mal(cambio):
    s = _sitio()
    cambio(s)
    return _campos_fallidos(s)


def test_01_con_lados_incoherentes_es_error():
    assert "lados" in _lados_mal(lambda s: s["lados"].pop(1))                         # falta un lado
    assert "lados" in _lados_mal(lambda s: s["lados"].reverse())                      # en otro orden
    assert "lados" in _lados_mal(lambda s: s["lados"][1].update(id="L1"))             # id repetido
    assert "lados[1].posicion" in _lados_mal(lambda s: s["lados"][1].update(posicion="lateral_via"))
    assert "lote.area_m2" in _lados_mal(lambda s: s["lote"].update(area_m2=s["lote"]["area_m2"] * 10))
    assert "lote" in _lados_mal(lambda s: s["lote"].update(area_m2=float("inf")))


def test_01_sin_frente_es_error():
    s = _sitio()
    s["lados"][0]["posicion"] = "lateral_via"
    assert "lados" in _campos_fallidos(s)
