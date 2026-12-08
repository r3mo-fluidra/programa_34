"""Fixtures del módulo 4: el programa del ejemplo, el catálogo y las alternativas, como dicts (copias nuevas).

- `programa`: el 03 del ejemplo con solo el brief familia_tipo (6 programas: 2 pisos × 3 niveles).
- `alternativas`: alternativas.yaml del perfil, tal cual (las que usa el motor de verdad).
- `alternativas_simples`: alternativas@2 fijas para probar mecanismos (dos fusiones disjuntas que se pueden
  combinar, un par de intercambios, sin reubicaciones ni recorridos, umbral de diversidad 0 y dos ejes de
  implantación: social_hacia × 2 y escalera × 3, que solo une algo con 2 pisos); no cambian cuando se
  recalibra el perfil. Se usan con `catalogo_desde_dict`, sin validar: no tienen una fusión universal (M4-6).
- `programa_huespedes_opcional`: `programa` con dorm_huespedes en `opcionales_elegidos` de cada programa. En el
  ejemplo el cuarto de huéspedes es núcleo (visitas) y un intercambio no quita el núcleo; así el intercambio
  dorm_huespedes->estudio de `alternativas_simples` aplica y se combina con las fusiones.
"""
import copy
from pathlib import Path

import pytest

from programa_34.comun.yaml_io import cargar

from apoyo_m4 import marcar_opcionales

RAIZ = Path(__file__).resolve().parents[2]
PROYECTO = RAIZ / "proyectos" / "ejemplo"


def _leer(ruta: Path):
    return cargar(ruta.read_bytes())


_PROGRAMA = _leer(PROYECTO / "03_programa.yaml")
_PROGRAMA["programas"] = [p for p in _PROGRAMA["programas"] if p["brief"] == "familia_tipo"]
_PROGRAMA["factibilidad"] = [f for f in _PROGRAMA["factibilidad"] if f["brief"] == "familia_tipo"]
_CATALOGO = _leer(RAIZ / "datos" / "perfiles" / _PROGRAMA["perfil"] / "catalogo_espacios.yaml")
_ALTERNATIVAS = _leer(RAIZ / "datos" / "perfiles" / _PROGRAMA["perfil"] / "alternativas.yaml")

ARCHIVOS = {
    "programa": "proyectos/ejemplo/03_programa.yaml",
    "catalogo": f"datos/perfiles/{_PROGRAMA['perfil']}/catalogo_espacios.yaml",
    "alternativas": f"datos/perfiles/{_PROGRAMA['perfil']}/alternativas.yaml",
}


@pytest.fixture
def programa():
    return copy.deepcopy(_PROGRAMA)


@pytest.fixture
def programa_huespedes_opcional():
    return marcar_opcionales(copy.deepcopy(_PROGRAMA), "dorm_huespedes")


@pytest.fixture
def catalogo():
    return copy.deepcopy(_CATALOGO)


@pytest.fixture
def alternativas():
    return copy.deepcopy(_ALTERNATIVAS)


_SIMPLES = {
    "meta": {"esquema": "alternativas@2", "modulo": None, "generado": "2026-12-08", "entradas": {}},
    "perfil": _PROGRAMA["perfil"],
    "n_max": 4,
    "max_cambios": 3,
    "redondeo_area_hash_m2": 0.5,
    "descuento_fusion_pct": 0,
    "proporcion_max_fusion": 2.0,
    "equivalencia_util_pct": 0,
    "fusiones": [
        {"id": "great_room", "tipos": ["cocina", "sala_familiar"], "en": "great_room", "zona": "social",
         "lado_min_m": 3.4, "paso": "atravesable"},
        {"id": "sala_comedor", "tipos": ["sala", "comedor"], "en": "sala_comedor", "zona": "social",
         "lado_min_m": 3.4, "paso": "atravesable"},
    ],
    "intercambios": [{"de": "estudio", "a": "dorm_huespedes"}, {"de": "dorm_huespedes", "a": "estudio"}],
    "reubicaciones": [],
    "recorridos": [],
    # social_hacia une el mayor estar del piso 1; escalera solo tiene espacio que unir con 2 pisos
    "implantacion": {"fachadas": ["via", "fondo", "lateral"], "fijas": {},
                     "ejes": {"social_hacia": {"une": "estar", "valores": ["via", "fondo"]},
                              "escalera": {"une": "escalera", "valores": ["via", "fondo", "lateral"]}}},
    "diversidad": {"umbral": 0, "peso_rasgos": 0.1, "peso_diversidad": 0.5, "iteraciones_wl": 2},
    "puntaje": {"afinidad": 0.5, "privacidad": 0.25, "area": 0.25},
}


@pytest.fixture
def alternativas_simples():
    return copy.deepcopy(_SIMPLES)


@pytest.fixture
def archivos():
    return dict(ARCHIVOS)

