"""Errores de validación que juntan todas las fallas antes de detener la corrida."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Falla:
    """Una falla de validación: en qué archivo, en qué campo y qué se esperaba."""

    archivo: str
    campo: str
    esperado: str
    encontrado: object = None

    def __str__(self) -> str:
        texto = f"{self.archivo}: {self.campo}: se esperaba {self.esperado}"
        if self.encontrado is not None:
            texto += f" (se encontró {self.encontrado!r})"
        return texto


class ErrorValidacion(Exception):
    """Se lanza con la lista completa de fallas."""

    def __init__(self, fallas: list[Falla]):
        self.fallas = list(fallas)
        lineas = [f"{len(self.fallas)} error(es) de validación:"]
        lineas += [f"  - {f}" for f in self.fallas]
        super().__init__("\n".join(lineas))


class Colector:
    """Junta fallas de un archivo; `lanzar_si_hay` termina con todas a la vez."""

    def __init__(self, archivo: str):
        self.archivo = archivo
        self.fallas: list[Falla] = []

    def falla(self, campo: str, esperado: str, encontrado: object = None) -> None:
        self.fallas.append(Falla(self.archivo, campo, esperado, encontrado))

    def lanzar_si_hay(self) -> None:
        if self.fallas:
            raise ErrorValidacion(self.fallas)
