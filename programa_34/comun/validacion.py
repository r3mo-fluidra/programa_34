"""Piezas de validación comunes a los módulos: vocabulario del catálogo y chequeos de tipo."""
from __future__ import annotations

import math
from numbers import Real

ZONAS = {"social", "servicio", "privado", "circulacion"}
PASOS = {"propio", "atravesable"}
PLANTAS = {"baja", "alta", "cualquiera", "todas"}
RELACIONES = {"directa", "indirecta", "nula", "negativa"}


def es_numero(v) -> bool:
    """Número real que no es bool."""
    return isinstance(v, Real) and not isinstance(v, bool)


def es_finito(v) -> bool:
    """Número real finito (sin inf ni NaN) que no es bool."""
    return es_numero(v) and math.isfinite(v)


def es_entero(v) -> bool:
    """Entero que no es bool."""
    return isinstance(v, int) and not isinstance(v, bool)


def es_texto(v) -> bool:
    """Texto no vacío."""
    return isinstance(v, str) and bool(v)


def validar_esquema(c, d, esperado: str, modulo=None) -> None:
    """Agrega una falla a `c` si `meta.esquema` no es `esperado` (o `meta.modulo` no es `modulo`, si se da).

    Se compara la versión completa `nombre@N`: un archivo de otra versión no se interpreta a medias.
    """
    meta = d.get("meta") if isinstance(d, dict) else None
    if not isinstance(meta, dict):
        c.falla("meta", f"un mapa con esquema: {esperado}", meta)
        return
    if meta.get("esquema") != esperado:
        c.falla("meta.esquema", esperado, meta.get("esquema"))
    if modulo is not None and meta.get("modulo") != modulo:
        c.falla("meta.modulo", f"{modulo} (archivo generado por el módulo {modulo})", meta.get("modulo"))


def en(valor, conjunto) -> bool:
    """`valor in conjunto` que no se cae con valores no hashables (una lista o un mapa donde iba un texto)."""
    try:
        return valor in conjunto
    except TypeError:
        return False


def agregar(conjunto: set, valor) -> None:
    """`conjunto.add(valor)` solo si `valor` es hashable (lo demás ya se reportó como falla)."""
    try:
        conjunto.add(valor)
    except TypeError:
        pass


def textos(valor) -> set:
    """Los textos de una lista; vacío si no es una lista (la falla de tipo se reporta aparte)."""
    return {x for x in valor if isinstance(x, str)} if isinstance(valor, list) else set()
