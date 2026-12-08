"""Ayudas de los CLI de los módulos (adaptadores locales): rutas relativas a la raíz y hora actual."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path


def relativa(ruta: Path, raiz: Path) -> str:
    """Ruta relativa a la raíz con `/`; absoluta si está fuera de ella."""
    try:
        return ruta.resolve().relative_to(raiz.resolve()).as_posix()
    except ValueError:
        return ruta.resolve().as_posix()


def ahora() -> str:
    """Hora UTC para `meta.generado`."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
