"""Puerto de almacenamiento: cada módulo lee y escribe por aquí sin saber si es disco o S3.

Las rutas son textos con `/`, relativas a la raíz del repo (o del bucket), por ejemplo
`proyectos/ejemplo/00_brief.yaml`. Un adaptador de S3 solo tiene que implementar `Almacen`.
"""
from __future__ import annotations

from pathlib import Path
from typing import Protocol


class Almacen(Protocol):
    def leer(self, ruta: str) -> bytes: ...

    def existe(self, ruta: str) -> bool: ...

    def escribir(self, ruta: str, datos: bytes) -> None: ...


class AlmacenLocal:
    """Almacén en disco con raíz en una carpeta. Una ruta absoluta se usa tal cual."""

    def __init__(self, raiz: Path):
        self.raiz = Path(raiz)

    def _ruta(self, ruta: str) -> Path:
        return self.raiz / ruta

    def leer(self, ruta: str) -> bytes:
        return self._ruta(ruta).read_bytes()

    def existe(self, ruta: str) -> bool:
        return self._ruta(ruta).is_file()

    def escribir(self, ruta: str, datos: bytes) -> None:
        self._ruta(ruta).write_bytes(datos)


def unir(carpeta: str, nombre: str) -> str:
    """carpeta/nombre con `/`; la carpeta vacía o `.` es la raíz."""
    carpeta = carpeta.rstrip("/")
    return nombre if carpeta in ("", ".") else f"{carpeta}/{nombre}"
