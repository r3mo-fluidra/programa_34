"""programa_34: módulos 3 (programa arquitectónico) y 4 (variantes topológicas) del workflow.

API pública:
- `programa_34.m3_programa`: `ejecutar` (caso de uso sobre un Almacen) y `generar_programa` (núcleo puro).
- `programa_34.m4_variantes`: `ejecutar` y `generar_variantes`.
- `programa_34.comun`: `AlmacenLocal`, `Almacen`, `ErrorValidacion`, `Falla` y `esquemas`.
"""
from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("programa_34")
except PackageNotFoundError:   # corriendo desde el repo sin instalar
    __version__ = "0.0.0+repo"

__all__ = ["__version__"]
