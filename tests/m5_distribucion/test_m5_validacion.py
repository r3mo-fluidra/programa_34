"""Validación de distribucion.yaml, de los polígonos y de la vigencia (M5-8, M5-9)."""
import copy

import pytest

from programa_34.comun.errores import ErrorValidacion
from programa_34.m5_distribucion import aplicacion
from programa_34.m5_distribucion.validacion import poligono_rectangulo, validar_distribucion

from conftest import ARCHIVOS, GENERADO, PROYECTO, almacen_ejemplo, leer


def test_distribucion_del_repo_valida():
    assert validar_distribucion(leer("distribucion"), "d", leer("catalogo")) == []


def test_m5_9_todas_las_fallas_juntas():
    d = copy.deepcopy(leer("distribucion"))
    d["espacios"]["no_existe"] = {"exige_fachada": True}
    d["vinculos"].append(["garaje", "dorm", "puerta"])          # negativa en el catálogo
    d["algoritmo"]["pesos"].pop("directas")
    d["espacios"]["escalera"]["formas"] = ["caracol"]
    d["algoritmo"]["ancho_pasillo_m"] = 0.7
    campos = {f.campo for f in validar_distribucion(d, "d", leer("catalogo"))}
    assert {"espacios.no_existe", "algoritmo.pesos", "espacios.escalera.formas",
            "algoritmo.ancho_pasillo_m"} <= campos
    assert any(c.startswith("vinculos[") for c in campos)


def test_largo_min_m_opcional_y_no_menor_que_el_lado():
    d = copy.deepcopy(leer("distribucion"))
    d["espacios"]["dorm"]["largo_min_m"] = 2.4                   # menor que lado_min_m 3,0
    d["espacios"]["sala"]["largo_min_m"] = "x"
    campos = {f.campo for f in validar_distribucion(d, "d", leer("catalogo"))}
    assert {"espacios.dorm.largo_min_m", "espacios.sala.largo_min_m"} <= campos
    del d["espacios"]["dorm"]["largo_min_m"], d["espacios"]["sala"]["largo_min_m"]
    assert validar_distribucion(d, "d", leer("catalogo")) == []


def test_semilla_opcional_y_de_texto():
    d = copy.deepcopy(leer("distribucion"))
    d["algoritmo"]["semilla"] = 3
    assert "algoritmo.semilla" in {f.campo for f in validar_distribucion(d, "d", leer("catalogo"))}
    d["algoritmo"]["semilla"] = "a"
    assert validar_distribucion(d, "d", leer("catalogo")) == []


def test_poligono_rectangulo():
    assert poligono_rectangulo([[0, 0], [4, 0], [4, 3], [0, 3]]) == (0, 0, 4, 3)
    assert poligono_rectangulo([[0, 0], [4, 0], [5, 3], [0, 3]]) is None


def test_poligono_no_rectangular_es_error():
    almacen = almacen_ejemplo()
    texto = almacen.archivos[ARCHIVOS["envolvente"]].decode()
    texto = texto.replace("1: [[1.22, 4.57], [14.02, 4.57], [14.02, 26.52], [1.22, 26.52]]",
                          "1: [[1.22, 4.57], [14.02, 4.57], [12.0, 26.52], [1.22, 26.52]]")   # lote de San Diego
    almacen.archivos[ARCHIVOS["envolvente"]] = texto.encode()
    with pytest.raises(ErrorValidacion) as e:
        aplicacion.ejecutar(almacen, PROYECTO, GENERADO, aceptar_desactualizado=True)
    assert any(f.campo == "poligonos_por_piso_m.1" for f in e.value.fallas)


def test_m5_8_vigencia_del_04():
    almacen = almacen_ejemplo()
    almacen.archivos[ARCHIVOS["programa"]] += b"\n# cambio\n"
    with pytest.raises(ErrorValidacion) as e:
        aplicacion.ejecutar(almacen, PROYECTO, GENERADO)
    assert [f.campo for f in e.value.fallas] == ["meta.entradas.programa.sha256_12"]
    assert f"{PROYECTO}/05_plantas.yaml" not in almacen.archivos


def test_falta_un_archivo():
    almacen = almacen_ejemplo()
    del almacen.archivos[ARCHIVOS["distribucion"]]
    with pytest.raises(ErrorValidacion) as e:
        aplicacion.ejecutar(almacen, PROYECTO, GENERADO)
    assert e.value.fallas[0].archivo == ARCHIVOS["distribucion"]


def test_aberturas_malformado_junta_fallas():
    """El m5 lee de aberturas.yaml los criterios de acceso del m6: una errata es error de validación, junto con las
    demás fallas de las entradas."""
    almacen = almacen_ejemplo()
    texto = almacen.archivos[ARCHIVOS["aberturas"]].decode()
    almacen.archivos[ARCHIVOS["aberturas"]] = texto.replace("banos: [bano]", "banos: [banio]", 1).encode()
    almacen.archivos[ARCHIVOS["distribucion"]] = almacen.archivos[ARCHIVOS["distribucion"]].replace(
        b"intentos: 300", b"intentos: 0", 1)
    with pytest.raises(ErrorValidacion) as e:
        aplicacion.ejecutar(almacen, PROYECTO, GENERADO)
    assert {(f.archivo, f.campo) for f in e.value.fallas} >= {(ARCHIVOS["aberturas"], "bano_de_dormitorio.banos"),
                                                               (ARCHIVOS["distribucion"], "algoritmo.intentos")}


def test_pesos_opcionales_de_la_etapa_3():
    """`cruces`, `puertas_privadas`, `mobiliario` y `apoyo` son opcionales: sin ellos el yaml sigue siendo válido."""
    d = copy.deepcopy(leer("distribucion"))
    for k in ("cruces", "puertas_privadas", "mobiliario", "apoyo"):
        d["algoritmo"]["pesos"].pop(k, None)
    assert validar_distribucion(d, "d", leer("catalogo")) == []
    d["algoritmo"]["pesos"]["otro"] = 0.1
    assert "algoritmo.pesos" in {f.campo for f in validar_distribucion(d, "d", leer("catalogo"))}


def test_estructura_opcional_y_dintel_menor_que_viga():
    from programa_34.m5_distribucion.modelos import config_desde_dict
    d = copy.deepcopy(leer("distribucion"))
    d["estructura"] = {"viga_max_m": 2.0, "dintel_max_m": 2.4}
    assert "estructura.dintel_max_m" in {f.campo for f in validar_distribucion(d, "d", leer("catalogo"))}
    d["estructura"] = {"viga_max_m": -1}
    assert "estructura.viga_max_m" in {f.campo for f in validar_distribucion(d, "d", leer("catalogo"))}
    del d["estructura"]
    assert validar_distribucion(d, "d", leer("catalogo")) == []
    cfg = config_desde_dict(d)
    assert (cfg.viga_max_m, cfg.dintel_max_m) == (6.6, 2.4)
