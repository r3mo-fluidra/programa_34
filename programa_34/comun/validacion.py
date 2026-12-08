"""Piezas de validación comunes a los módulos: vocabulario del catálogo y chequeos de tipo."""
from __future__ import annotations

from numbers import Real

ZONAS = {"social", "servicio", "privado", "circulacion"}
PASOS = {"propio", "atravesable"}
PLANTAS = {"baja", "alta", "cualquiera", "todas"}
RELACIONES = {"directa", "indirecta", "nula", "negativa"}


def es_numero(v) -> bool:
    """Número real que no es bool."""
    return isinstance(v, Real) and not isinstance(v, bool)


def es_entero(v) -> bool:
    """Entero que no es bool."""
    return isinstance(v, int) and not isinstance(v, bool)


def es_texto(v) -> bool:
    """Texto no vacío."""
    return isinstance(v, str) and bool(v)
