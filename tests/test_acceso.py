"""comun.acceso: los criterios de acceso que comparten el m5 y el m6."""
import networkx as nx
import pytest

from programa_34.comun import acceso
from programa_34.comun.yaml_io import cargar
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
ABERTURAS = cargar((RAIZ / "datos/perfiles/california/aberturas.yaml").read_bytes())


@pytest.mark.parametrize("b, largo", [((1, 0, 1, 1), 1.0), ((1, 1, 1, 1), 0.0), ((0, 1, 2, 1), 1.0),
                                      ((0.5, 1, 2, 1), 0.5), ((3, 0, 1, 1), 0.0)])
def test_borde_compartido(b, largo):
    assert acceso.borde_compartido((0, 0, 1, 1), b) == pytest.approx(largo)


def test_partes_por_paso_minimo():
    rects = [(0, 0, 1.2, 6), (1.2, 4.8, 3, 1.2), (4.2, 6, 1.2, 3)]     # el tercero solo toca por una esquina
    assert acceso.partes(rects, 0.914) == 2
    assert acceso.partes(rects[:2], 0.914) == 1
    assert acceso.partes([(0, 0, 1, 1), (1, 0.4, 1, 1)], 0.914) == 2     # borde de 0,6 m


def test_sin_bano_con_hojas():
    g = nx.Graph([("d1", "c"), ("c", "clo"), ("clo", "b"), ("d2", "b")])
    tipo = {"d1": "dorm", "d2": "dorm", "clo": "closet", "b": "bano"}
    regla = {"dormitorios": {"dorm"}, "banos": {"bano"}, "no_cruzar": {"dorm"}}
    assert acceso.sin_bano(g, tipo, regla) == []
    assert acceso.sin_bano(g, tipo, regla, hojas={"closet"}) == ["d1"]


def test_reglas_acceso_del_repo():
    reglas, fallas = acceso.reglas_acceso(ABERTURAS, "a")
    assert fallas == []
    assert reglas["paso_min_m"] == pytest.approx(0.914)
    assert {"closet_blancos", "medio_bano", "garaje"} <= reglas["una_abertura"]


def test_reglas_acceso_malformadas():
    import copy
    d = copy.deepcopy(ABERTURAS)
    d["general"]["paso_min_m"] = 3
    d["espacios"]["despensa"]["una_abertura"] = "si"
    d["bano_de_dormitorio"]["banos"] = ["banio"]
    reglas, fallas = acceso.reglas_acceso(d, "a")
    assert reglas is None
    assert {f.campo for f in fallas} == {"general.paso_min_m", "espacios.despensa.una_abertura",
                                         "bano_de_dormitorio.banos"}
    assert acceso.reglas_acceso([], "a")[0] is None


def test_bano_de_habitable_opcional_y_validado():
    import copy
    reglas, _ = acceso.reglas_acceso(ABERTURAS, "a")
    assert reglas["bano_de_habitable"]["dormitorios"] == {"estudio", "loft"}
    sin = copy.deepcopy(ABERTURAS)
    del sin["bano_de_habitable"]
    reglas, fallas = acceso.reglas_acceso(sin, "a")
    assert fallas == [] and reglas["bano_de_habitable"] is None
    mal = copy.deepcopy(ABERTURAS)
    mal["bano_de_habitable"]["banos"] = ["banoo"]
    _, fallas = acceso.reglas_acceso(mal, "a")
    assert [f.campo for f in fallas] == ["bano_de_habitable.banos"]
