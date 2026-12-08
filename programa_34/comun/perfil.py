"""Perfil de un proyecto: de qué carpeta de datos/perfiles/ salen el catálogo y los factores."""
from __future__ import annotations

import re

from programa_34.comun.almacen import Almacen
from programa_34.comun.errores import ErrorValidacion, Falla

PATRON_PERFIL = re.compile(r"[a-z0-9_-]+")


def perfil_de(datos, archivo: str) -> str:
    """El campo `perfil` de una entrada ya cargada; ErrorValidacion si falta o no es un nombre simple.

    Solo minúsculas, dígitos, `_` y `-`: así `perfil` no puede salir de datos/perfiles/ (p. ej. con `..`).
    """
    perfil = datos.get("perfil") if isinstance(datos, dict) else None
    if not isinstance(perfil, str) or not PATRON_PERFIL.fullmatch(perfil):
        raise ErrorValidacion([Falla(archivo, "perfil",
                                     "el nombre de una carpeta de datos/perfiles/ ([a-z0-9_-]+)", perfil)])
    return perfil


def ruta_perfil(perfil: str, nombre: str) -> str:
    """datos/perfiles/<perfil>/<nombre>."""
    return f"datos/perfiles/{perfil}/{nombre}"


def exigir_archivos(almacen: Almacen, rutas: list, esperado: str) -> None:
    """ErrorValidacion con una falla por cada ruta que no existe en el almacén."""
    faltan = [Falla(r, "(archivo)", esperado) for r in rutas if not almacen.existe(r)]
    if faltan:
        raise ErrorValidacion(faltan)
