"""Piezas comunes a los módulos: almacenamiento, contrato YAML, errores y validación."""
from programa_34.comun import esquemas
from programa_34.comun.almacen import Almacen, AlmacenLocal
from programa_34.comun.errores import ErrorValidacion, Falla

__all__ = ["Almacen", "AlmacenLocal", "ErrorValidacion", "Falla", "esquemas"]
