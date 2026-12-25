"""Cabida: 01 + 02 + 03 + 04 + normativa + perfil -> cabida.yaml (qué casas caben en el lote; entre el m4 y el m5)."""
from programa_34.cabida.aplicacion import Resultado, ejecutar
from programa_34.cabida.cabida import calcular_cabida

__all__ = ["Resultado", "calcular_cabida", "ejecutar"]
