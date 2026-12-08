"""Robustez del contrato común: rutas confinadas a la raíz, perfil saneado, YAML mal formado y archivos faltantes."""
import shutil
from pathlib import Path

import pytest

from programa_34.comun.almacen import AlmacenLocal, normalizar
from programa_34.comun.cli import ruta_proyecto
from programa_34.comun.errores import ErrorValidacion
from programa_34.comun.perfil import perfil_de
from programa_34.comun.yaml_io import cargar
from programa_34.m3_programa import __main__ as cli3
from programa_34.m3_programa import aplicacion as app3
from programa_34.m4_variantes import __main__ as cli4
from tests.m3_programa.conftest import ARCHIVOS, RAIZ
from tests.m3_programa.test_aplicacion import GENERADO, AlmacenMemoria


@pytest.mark.parametrize("ruta, esperado", [
    ("proyectos/ejemplo", "proyectos/ejemplo"), ("./proyectos//ejemplo/", "proyectos/ejemplo"),
    (".", "."), ("", "."),
])
def test_normalizar_acepta(ruta, esperado):
    assert normalizar(ruta) == esperado


@pytest.mark.parametrize("ruta", ["/etc/passwd", "../x", "proyectos/../../x", "a\\b", "C:/x", None])
def test_normalizar_rechaza(ruta):
    with pytest.raises(ErrorValidacion):
        normalizar(ruta)


def test_almacen_local_no_sale_de_la_raiz(tmp_path):
    a = AlmacenLocal(tmp_path / "raiz")
    for ruta in ("/etc/hosts", "../fuera.yaml"):
        with pytest.raises(ErrorValidacion):
            a.leer(ruta)
        with pytest.raises(ErrorValidacion):
            a.escribir(ruta, b"x")
    assert not (tmp_path / "fuera.yaml").exists()


def test_escritura_atomica_sin_temporales(tmp_path):
    a = AlmacenLocal(tmp_path)
    a.escribir("x.yaml", b"uno")
    a.escribir("x.yaml", b"dos")
    assert a.leer("x.yaml") == b"dos"
    assert [p.name for p in tmp_path.iterdir()] == ["x.yaml"]


def test_ruta_proyecto(tmp_path):
    assert ruta_proyecto(Path("proyectos/ejemplo"), tmp_path) == "proyectos/ejemplo"
    assert ruta_proyecto(tmp_path / "proyectos" / "ejemplo", tmp_path) == "proyectos/ejemplo"
    with pytest.raises(ErrorValidacion):
        ruta_proyecto(Path("/otra/carpeta"), tmp_path)


def _copiar_ejemplo(destino: Path) -> Path:
    shutil.copytree(RAIZ / "datos", destino / "datos")
    (destino / "proyectos" / "ejemplo").mkdir(parents=True)
    for k in ("brief", "envolvente"):
        shutil.copy(RAIZ / ARCHIVOS[k], destino / ARCHIVOS[k])
    return destino


def test_cli_proyecto_relativo_a_raiz_no_al_cwd(tmp_path, monkeypatch, capsys):
    """H1: desde otra carpeta, `proyectos/ejemplo --raiz R` lee y escribe dentro de R, con rutas relativas."""
    raiz = _copiar_ejemplo(tmp_path / "raiz")
    otra = tmp_path / "otra"
    otra.mkdir()
    monkeypatch.chdir(otra)
    assert cli3.main(["proyectos/ejemplo", "--raiz", str(raiz), "--generado", GENERADO]) == 0
    assert cli4.main(["proyectos/ejemplo", "--raiz", str(raiz), "--generado", GENERADO]) == 0
    assert f"escrito {raiz}/proyectos/ejemplo/04_variantes.yaml" in capsys.readouterr().out
    for nombre in ("03_programa.yaml", "04_variantes.yaml"):
        meta = cargar((raiz / "proyectos" / "ejemplo" / nombre).read_bytes())["meta"]
        assert all(not e["archivo"].startswith("/") for e in meta["entradas"].values())
    assert list(otra.iterdir()) == []


def test_cli_proyecto_absoluto_fuera_de_raiz(tmp_path, capsys):
    raiz = _copiar_ejemplo(tmp_path / "raiz")
    assert cli3.main([str(RAIZ / "proyectos" / "ejemplo"), "--raiz", str(raiz)]) == 2
    assert "una carpeta dentro de --raiz" in capsys.readouterr().err


def test_caso_de_uso_rechaza_ruta_que_sale():
    almacen = AlmacenMemoria({})
    with pytest.raises(ErrorValidacion):
        app3.ejecutar(almacen, "../otro", GENERADO)


@pytest.mark.parametrize("perfil", ["../../proyectos/otro", "California", "a/b", "", 3])
def test_perfil_saneado(perfil):
    with pytest.raises(ErrorValidacion):
        perfil_de({"perfil": perfil}, "00_brief.yaml")


def test_perfil_valido():
    assert perfil_de({"perfil": "california_2"}, "x") == "california_2"


def test_yaml_mal_formado_es_error_de_validacion():
    with pytest.raises(ErrorValidacion) as e:
        cargar(b"a: [1,", "p/03.yaml")
    assert e.value.fallas[0].archivo == "p/03.yaml" and e.value.fallas[0].campo == "(yaml)"
    with pytest.raises(ErrorValidacion) as e:
        cargar(b"\xff\xfe", "p/03.yaml")
    assert e.value.fallas[0].campo == "(codificación)"


def test_m3_sin_brief_ni_envolvente():
    almacen = AlmacenMemoria({})
    with pytest.raises(ErrorValidacion) as e:
        app3.ejecutar(almacen, "proyectos/ejemplo", GENERADO)
    assert [f.archivo for f in e.value.fallas] == [ARCHIVOS["brief"], ARCHIVOS["envolvente"]]


def test_cli_yaml_truncado_sale_con_2(tmp_path, capsys):
    raiz = _copiar_ejemplo(tmp_path)
    (raiz / ARCHIVOS["brief"]).write_text("briefs: [\n", encoding="utf-8")
    assert cli3.main(["proyectos/ejemplo", "--raiz", str(raiz)]) == 2
    assert "00_brief.yaml: (yaml)" in capsys.readouterr().err
