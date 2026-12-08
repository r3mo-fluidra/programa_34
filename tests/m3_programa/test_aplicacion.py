"""El caso de uso corre sobre cualquier almacén: aquí uno en memoria, como lo haría S3 en Lambda."""
from pathlib import Path

import pytest

from programa_34.comun.errores import ErrorValidacion
from programa_34.m3_programa import __main__ as cli
from programa_34.m3_programa import aplicacion
from tests.m3_programa.conftest import ARCHIVOS, RAIZ

GENERADO = "2026-12-07T00:00:00Z"


class AlmacenMemoria:
    def __init__(self, archivos: dict):
        self.archivos = dict(archivos)

    def leer(self, ruta: str) -> bytes:
        return self.archivos[ruta]

    def existe(self, ruta: str) -> bool:
        return ruta in self.archivos

    def escribir(self, ruta: str, datos: bytes) -> None:
        self.archivos[ruta] = datos


def _almacen() -> AlmacenMemoria:
    return AlmacenMemoria({r: (RAIZ / r).read_bytes() for r in ARCHIVOS.values()})


def test_memoria_igual_que_cli(tmp_path, monkeypatch):
    almacen = _almacen()
    r = aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO)
    assert r.destino == "proyectos/ejemplo/03_programa.yaml"
    assert r.programa["meta"]["entradas"]["brief"]["archivo"] == ARCHIVOS["brief"]

    import shutil
    shutil.copytree(RAIZ / "datos", tmp_path / "datos")
    (tmp_path / "proyectos" / "ejemplo").mkdir(parents=True)
    for k in ("brief", "envolvente"):
        shutil.copy(RAIZ / ARCHIVOS[k], tmp_path / ARCHIVOS[k])
    assert cli.main([str(tmp_path / "proyectos" / "ejemplo"), "--raiz", str(tmp_path), "--generado", GENERADO]) == 0
    assert almacen.archivos[r.destino] == (tmp_path / r.destino).read_bytes()


def test_memoria_sin_io(monkeypatch):
    almacen = _almacen()

    def prohibido(*a, **k):
        raise AssertionError("el caso de uso intentó hacer I/O fuera del almacén")

    for nombre in ("read_bytes", "write_bytes", "read_text", "write_text", "open"):
        monkeypatch.setattr(Path, nombre, prohibido)
    aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO)


def test_memoria_perfil_sin_archivos():
    almacen = _almacen()
    texto = almacen.archivos[ARCHIVOS["brief"]].decode("utf-8").replace("perfil: california", "perfil: marte", 1)
    almacen.archivos[ARCHIVOS["brief"]] = texto.encode("utf-8")
    with pytest.raises(ErrorValidacion) as e:
        aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO)
    assert [f.archivo for f in e.value.fallas] == ["datos/perfiles/marte/catalogo_espacios.yaml",
                                                   "datos/perfiles/marte/factores.yaml"]
    assert "proyectos/ejemplo/03_programa.yaml" not in almacen.archivos
