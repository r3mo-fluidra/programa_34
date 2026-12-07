"""Fixtures: entradas del ejemplo cargadas como dicts (copias nuevas en cada prueba)."""
import copy
from pathlib import Path

import pytest

from programa_34.comun.yaml_io import cargar

RAIZ = Path(__file__).resolve().parents[2]
PROYECTO = RAIZ / "proyectos" / "ejemplo"


def _leer(ruta: Path):
    return cargar(ruta.read_bytes())


_BRIEF = _leer(PROYECTO / "00_brief.yaml")
_ENVOLVENTE = _leer(PROYECTO / "02_envolvente.yaml")
_PERFIL_DIR = RAIZ / "datos" / "perfiles" / _BRIEF["perfil"]
_CATALOGO = _leer(_PERFIL_DIR / "catalogo_espacios.yaml")
_FACTORES = _leer(_PERFIL_DIR / "factores.yaml")

ARCHIVOS = {
    "brief": "proyectos/ejemplo/00_brief.yaml",
    "envolvente": "proyectos/ejemplo/02_envolvente.yaml",
    "catalogo": f"datos/perfiles/{_BRIEF['perfil']}/catalogo_espacios.yaml",
    "factores": f"datos/perfiles/{_BRIEF['perfil']}/factores.yaml",
}


@pytest.fixture
def brief():
    return copy.deepcopy(_BRIEF)


@pytest.fixture
def envolvente():
    return copy.deepcopy(_ENVOLVENTE)


@pytest.fixture
def catalogo():
    return copy.deepcopy(_CATALOGO)


@pytest.fixture
def factores():
    return copy.deepcopy(_FACTORES)


@pytest.fixture
def archivos():
    return dict(ARCHIVOS)
