"""Ayudas de los CLI de los módulos (adaptadores locales): carpeta del proyecto respecto a la raíz y hora actual."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from programa_34.comun.errores import ErrorValidacion, Falla


def ruta_proyecto(proyecto: Path, raiz: Path) -> str:
    """Carpeta del proyecto como ruta del almacén (relativa a `raiz`, con `/`).

    Una ruta relativa se interpreta respecto a `raiz`, no al directorio actual. Una absoluta
    debe estar dentro de `raiz`; si no, ErrorValidacion (no se lee ni escribe fuera de la raíz).
    """
    proyecto, raiz = Path(proyecto), Path(raiz)
    if not proyecto.is_absolute():
        return proyecto.as_posix()
    try:
        return proyecto.resolve().relative_to(raiz.resolve()).as_posix()
    except ValueError:
        raise ErrorValidacion([Falla(proyecto.as_posix(), "(ruta)",
                                     f"una carpeta dentro de --raiz ({raiz.resolve().as_posix()})")]) from None


def ahora() -> str:
    """Hora UTC para `meta.generado`."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
