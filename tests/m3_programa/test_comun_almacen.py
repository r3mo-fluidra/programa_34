from programa_34.comun.almacen import AlmacenLocal, unir
from programa_34.comun.meta import entradas_desde, sha256_12


def test_unir():
    assert unir("proyectos/ejemplo", "a.yaml") == "proyectos/ejemplo/a.yaml"
    assert unir("proyectos/ejemplo/", "a.yaml") == "proyectos/ejemplo/a.yaml"
    assert unir(".", "a.yaml") == "a.yaml" and unir("", "a.yaml") == "a.yaml"


def test_almacen_local(tmp_path):
    a = AlmacenLocal(tmp_path)
    assert not a.existe("x.yaml")
    a.escribir("x.yaml", b"hola")
    assert a.existe("x.yaml") and a.leer("x.yaml") == b"hola"


def test_entradas_desde():
    e = entradas_desde({"brief": "p/00.yaml"}, {"brief": b"abc"})
    assert e == {"brief": {"archivo": "p/00.yaml", "sha256_12": sha256_12(b"abc")}}
