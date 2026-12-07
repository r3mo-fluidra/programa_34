"""Fixtures del módulo 4: el programa del ejemplo y el catálogo, como dicts (copias nuevas)."""
import copy
from pathlib import Path

import pytest

from programa_34.comun.yaml_io import cargar

RAIZ = Path(__file__).resolve().parents[2]
PROYECTO = RAIZ / "proyectos" / "ejemplo"


def _leer(ruta: Path):
    return cargar(ruta.read_bytes())


_PROGRAMA = _leer(PROYECTO / "03_programa.yaml")
_CATALOGO = _leer(RAIZ / "datos" / "perfiles" / _PROGRAMA["perfil"] / "catalogo_espacios.yaml")

ARCHIVOS = {
    "programa": "proyectos/ejemplo/03_programa.yaml",
    "catalogo": f"datos/perfiles/{_PROGRAMA['perfil']}/catalogo_espacios.yaml",
}


@pytest.fixture
def programa():
    return copy.deepcopy(_PROGRAMA)


@pytest.fixture
def catalogo():
    return copy.deepcopy(_CATALOGO)


@pytest.fixture
def archivos():
    return dict(ARCHIVOS)


def programa_por_id(programa_d: dict, sufijo: str) -> dict:
    """El dict del programa cuyo id termina en `sufijo` (p. ej. "p2-opt")."""
    return next(p for p in programa_d["programas"] if p["id"].endswith(sufijo))
