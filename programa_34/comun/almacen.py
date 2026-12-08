"""Puerto de almacenamiento: cada módulo lee y escribe por aquí sin saber si es disco o S3.

Las rutas son textos con `/`, relativas a la raíz del repo (o del bucket), por ejemplo
`proyectos/ejemplo/00_brief.yaml`. Un adaptador de S3 solo tiene que implementar `Almacen`.
Ninguna ruta puede salir de la raíz: `normalizar` rechaza rutas absolutas, `..` y `\\`.
"""
from __future__ import annotations

import os
import secrets
from pathlib import Path
from typing import Protocol

from programa_34.comun.errores import ErrorValidacion, Falla


class NoExiste(Exception):
    """`Almacen.leer` de una ruta que no existe (en S3: NoSuchKey). Lleva la ruta pedida."""

    def __init__(self, ruta: str):
        super().__init__(ruta)
        self.ruta = ruta


class Almacen(Protocol):
    def leer(self, ruta: str) -> bytes:
        """Los bytes de `ruta`; lanza `NoExiste` si no hay un archivo ahí."""
        ...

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
        destino = self._ruta(ruta)
        try:
            return destino.read_bytes()
        except (FileNotFoundError, IsADirectoryError, NotADirectoryError):
            raise NoExiste(ruta) from None

    def existe(self, ruta: str) -> bool:
        return self._ruta(ruta).is_file()

    def escribir(self, ruta: str, datos: bytes) -> None:
        """Escritura atómica: un temporal en la misma carpeta y `os.replace` (un corte no deja medio archivo)."""
        destino = self._ruta(ruta)
        tmp = destino.parent / f".{destino.name}.{secrets.token_hex(6)}.tmp"
        previos = _permisos_previos(destino)
        # 0o666 con O_EXCL: el sistema aplica la umask (sin cambiarla, a diferencia de os.umask) y no pisa nada
        fd = os.open(tmp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o666)
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(datos)
            if previos is not None:
                os.chmod(tmp, previos)            # al reemplazar, se conservan los permisos del archivo anterior
            os.replace(tmp, destino)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise


def _permisos_previos(destino: Path) -> int | None:
    """Permisos del archivo que se reemplaza, o None si no existe (entonces mandan 0666 y la umask)."""
    try:
        return destino.stat().st_mode & 0o777
    except FileNotFoundError:
        return None


class AlmacenMemoria:
    """Almacén en memoria ({ruta: bytes}): para pruebas y para encadenar módulos sin disco."""

    def __init__(self, archivos: dict | None = None):
        self.archivos = {normalizar(k): v for k, v in (archivos or {}).items()}

    def leer(self, ruta: str) -> bytes:
        try:
            return self.archivos[normalizar(ruta)]
        except KeyError:
            raise NoExiste(ruta) from None

    def existe(self, ruta: str) -> bool:
        return normalizar(ruta) in self.archivos

    def escribir(self, ruta: str, datos: bytes) -> None:
        self.archivos[normalizar(ruta)] = datos


def unir(carpeta: str, nombre: str) -> str:
    """carpeta/nombre con `/`; la carpeta vacía o `.` es la raíz."""
    carpeta = carpeta.rstrip("/")
    return nombre if carpeta in ("", ".") else f"{carpeta}/{nombre}"
