"""Compatibilidad: `recalibrar` vive en `programa_34.comun.recalibrar` (la usan los módulos 3 y 7)."""
from programa_34.comun.recalibrar import CAMPOS, FUENTE, recalibrar

__all__ = ["CAMPOS", "FUENTE", "recalibrar"]
