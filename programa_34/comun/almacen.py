"""Puerto de almacenamiento: cada módulo lee y escribe por aquí sin saber si es disco o S3.

Las rutas son textos con `/`, relativas a la raíz del repo (o del bucket), por ejemplo
`proyectos/ejemplo/00_brief.yaml`. Un adaptador de S3 solo tiene que implementar `Almacen`.
Ninguna ruta puede salir de la raíz: `normalizar` rechaza rutas absolutas, `..` y `\\`.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Protocol

from programa_34.comun.errores import ErrorValidacion, Falla


class Almacen(Protocol):
    def leer(self, ruta: str) -> bytes: ...

    def existe(self, ruta: str) -> bool: ...

    def escribir(self, ruta: str, datos: bytes) -> None: ...


def normalizar(ruta: str) -> str:
    """Ruta relativa con `/`, sin `.` ni barras sobrantes; `.` para la raíz.

    Lanza ErrorValidacion si la ruta es absoluta, usa `\\`, tiene `..` o no es texto:
    así ningún adaptador (disco o S3) lee ni escribe fuera de su raíz.
    """
    esperado = "una ruta relativa a la raíz, con '/' y sin '..' ni '\\'"
    if not isinstance(ruta, str) or "\\" in ruta or ruta.startswith("/") or ":" in ruta.split("/")[0]:
        raise ErrorValidacion([Falla(str(ruta), "(ruta)", esperado, ruta)])
    partes = [p for p in ruta.split("/") if p not in ("", ".")]
    if ".." in partes:
        raise ErrorValidacion([Falla(ruta, "(ruta)", esperado, ruta)])
    return "/".join(partes) or "."


class AlmacenLocal:
    """Almacén en disco con raíz en una carpeta. Toda ruta queda dentro de la raíz."""

    def __init__(self, raiz: Path):
        self.raiz = Path(raiz)

    def _ruta(self, ruta: str) -> Path:
        return self.raiz / normalizar(ruta)

    def leer(self, ruta: str) -> bytes:
        return self._ruta(ruta).read_bytes()

    def existe(self, ruta: str) -> bool:
        return self._ruta(ruta).is_file()

    def escribir(self, ruta: str, datos: bytes) -> None:
        """Escritura atómica: un temporal en la misma carpeta y `os.replace` (un corte no deja medio archivo)."""
        destino = self._ruta(ruta)
        fd, tmp = tempfile.mkstemp(prefix=f".{destino.name}.", suffix=".tmp", dir=destino.parent)
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(datos)
            os.replace(tmp, destino)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise


def unir(carpeta: str, nombre: str) -> str:
    """carpeta/nombre con `/`; la carpeta vacía o `.` es la raíz."""
    carpeta = carpeta.rstrip("/")
    return nombre if carpeta in ("", ".") else f"{carpeta}/{nombre}"
