from programa_34.comun.meta import construir_meta, entradas_desactualizadas, sha256_12
from programa_34.comun.yaml_io import cargar, volcar
from programa_34.m3_programa.motor import Caso, _monotonia


def test_meta_y_desactualizadas():
    h = sha256_12(b"hola")
    assert len(h) == 12
    meta = construir_meta("programa@3", 3, "x", {"brief": {"archivo": "a.yaml", "sha256_12": h}})
    assert entradas_desactualizadas(meta, {"brief": h}) == []
    assert entradas_desactualizadas(meta, {"brief": "otro", "catalogo": h}) == ["brief", "catalogo"]


def test_yaml_ida_y_vuelta_sin_anclas():
    fila = {"a": 1}
    datos = {"x": [fila, fila], "y": [1, 2], "z": {1: {"u": 0.1}}}
    texto = volcar(datos, "No editar a mano")
    assert texto.startswith("# No editar a mano\n")
    assert "&" not in texto and "*" not in texto
    assert cargar(texto) == datos


def test_monotonia_rota():
    a = Caso(brief="b", pisos=1, nivel="min", viable=True, util_m2=90.0)
    b = Caso(brief="b", pisos=1, nivel="opt", viable=True, util_m2=85.0)
    c = Caso(brief="b", pisos=1, nivel="max", viable=True, util_m2=95.0)
    _monotonia([a, b, c])
    assert any(x.startswith("monotonía rota: útil opt") for x in b.advertencias)
    assert c.advertencias == []
