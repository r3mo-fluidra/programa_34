"""Perfil de un proyecto: de qué carpeta de datos/perfiles/ salen el catálogo y los factores."""
from __future__ import annotations

from programa_34.comun.almacen import Almacen
from programa_34.comun.errores import ErrorValidacion, Falla


def perfil_de(datos, archivo: str) -> str:
    """El campo `perfil` de una entrada ya cargada; ErrorValidacion si falta o no es texto."""
    perfil = datos.get("perfil") if isinstance(datos, dict) else None
    if not isinstance(perfil, str) or not perfil:
        raise ErrorValidacion([Falla(archivo, "perfil", "el nombre de una carpeta de datos/perfiles/", perfil)])
    return perfil


def ruta_perfil(perfil: str, nombre: str) -> str:
    """datos/perfiles/<perfil>/<nombre>."""
    return f"datos/perfiles/{perfil}/{nombre}"


def exigir_archivos(almacen: Almacen, rutas: list, esperado: str) -> None:
    """ErrorValidacion con una falla por cada ruta que no existe en el almacén."""
    faltan = [Falla(r, "(archivo)", esperado) for r in rutas if not almacen.existe(r)]
    if faltan:
        raise ErrorValidacion(faltan)
