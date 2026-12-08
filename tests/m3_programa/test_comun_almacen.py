import pytest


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


def test_leer_lo_que_no_existe_lanza_no_existe(tmp_path):
    from programa_34.comun.almacen import AlmacenLocal, AlmacenMemoria, NoExiste
    for a in (AlmacenLocal(tmp_path), AlmacenMemoria()):
        with pytest.raises(NoExiste) as e:
            a.leer("falta.yaml")
        assert e.value.ruta == "falta.yaml"
    (tmp_path / "carpeta").mkdir()
    with pytest.raises(NoExiste):
        AlmacenLocal(tmp_path).leer("carpeta")


def test_escribir_respeta_la_umask_y_los_permisos_previos(tmp_path):
    import os
    import stat

    from programa_34.comun.almacen import AlmacenLocal
    a = AlmacenLocal(tmp_path)
    mascara = os.umask(0o022)
    try:
        a.escribir("nuevo.yaml", b"x")
        assert stat.S_IMODE((tmp_path / "nuevo.yaml").stat().st_mode) == 0o644
        (tmp_path / "nuevo.yaml").chmod(0o640)
        a.escribir("nuevo.yaml", b"y")
        assert stat.S_IMODE((tmp_path / "nuevo.yaml").stat().st_mode) == 0o640
    finally:
        os.umask(mascara)
