"""El módulo 4 valida el catálogo con las mismas reglas que el 3 (un solo validador en comun)."""
import copy

from programa_34.comun.catalogo import validar_catalogo
from programa_34.m3_programa import validacion as v3
from programa_34.m4_variantes import validacion as v4


def test_mismo_validador_en_los_dos_modulos():
    assert v3.validar_catalogo is validar_catalogo is v4.validar_catalogo


def test_m4_rechaza_un_area_que_el_3_rechaza(catalogo):
    c = copy.deepcopy(catalogo)
    c["espacios"]["sala"]["area_m2"] = [20.0, 18.0, 26.0]   # min > opt: antes el 4 lo aceptaba
    fallas = validar_catalogo(c, "cat.yaml")
    assert any(f.campo == "espacios.sala.area_m2" for f in fallas)
