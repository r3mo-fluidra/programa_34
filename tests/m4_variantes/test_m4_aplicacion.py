"""El caso de uso del módulo 4 corre sobre cualquier almacén: aquí uno en memoria (como S3 en Lambda)."""
import shutil
from pathlib import Path

import pytest

from programa_34.comun.errores import ErrorValidacion
from programa_34.m4_variantes import __main__ as cli
from programa_34.m4_variantes import aplicacion

RAIZ = Path(__file__).resolve().parents[2]
PROGRAMA = "proyectos/ejemplo/03_programa.yaml"
CATALOGO = "datos/perfiles/california/catalogo_espacios.yaml"
ALTERNATIVAS = "datos/perfiles/california/alternativas.yaml"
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
    return AlmacenMemoria({r: (RAIZ / r).read_bytes() for r in (PROGRAMA, CATALOGO, ALTERNATIVAS)})


def test_memoria_igual_que_cli(tmp_path):
    almacen = _almacen()
    r = aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO)
    assert r.destino == "proyectos/ejemplo/04_variantes.yaml"
    assert r.variantes["meta"]["entradas"]["catalogo"]["archivo"] == CATALOGO

    shutil.copytree(RAIZ / "datos", tmp_path / "datos")
    (tmp_path / "proyectos" / "ejemplo").mkdir(parents=True)
    shutil.copy(RAIZ / PROGRAMA, tmp_path / PROGRAMA)
    assert cli.main([str(tmp_path / "proyectos" / "ejemplo"), "--raiz", str(tmp_path), "--generado", GENERADO]) == 0
    assert almacen.archivos[r.destino] == (tmp_path / r.destino).read_bytes()


def test_memoria_sin_io(monkeypatch):
    almacen = _almacen()

    def prohibido(*a, **k):
        raise AssertionError("el caso de uso intentó hacer I/O fuera del almacén")

    for nombre in ("read_bytes", "write_bytes", "read_text", "write_text", "open"):
        monkeypatch.setattr(Path, nombre, prohibido)
    aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO)


def test_memoria_sin_programa():
    almacen = _almacen()
    del almacen.archivos[PROGRAMA]
    with pytest.raises(ErrorValidacion) as e:
        aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO)
    assert e.value.fallas[0].archivo == PROGRAMA and "módulo 3" in e.value.fallas[0].esperado
