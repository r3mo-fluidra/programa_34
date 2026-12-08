"""Perfil de un proyecto: de qué carpeta de datos/perfiles/ salen el catálogo y los factores."""
from __future__ import annotations

import re

from programa_34.comun.almacen import Almacen, NoExiste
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


def leer_archivos(almacen: Almacen, rutas: dict, esperado: str) -> dict:
    """{nombre: bytes} leyendo cada ruta una sola vez (un GET en S3, sin HEAD previo).

    Las que no existen se juntan en un solo ErrorValidacion, una falla por ruta, con `esperado`.
    """
    crudos, faltan = {}, []
    for nombre, ruta in rutas.items():
        try:
            crudos[nombre] = almacen.leer(ruta)
        except NoExiste:
            faltan.append(Falla(ruta, "(archivo)", esperado))
    if faltan:
        raise ErrorValidacion(faltan)
    return crudos
