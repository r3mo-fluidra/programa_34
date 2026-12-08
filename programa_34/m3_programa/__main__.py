"""CLI del módulo 3: python -m programa_34.m3_programa proyectos/<id>

Adaptador local: arma el almacén en disco, pone la hora en `generado` y llama a
`aplicacion.ejecutar`, que lee las cuatro entradas y escribe proyectos/<id>/03_programa.yaml.
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

from programa_34.comun.almacen import AlmacenLocal
from programa_34.comun.errores import ErrorValidacion
from programa_34.m3_programa import aplicacion

SALIDA = aplicacion.SALIDA


def _relativa(ruta: Path, raiz: Path) -> str:
    try:
        return ruta.resolve().relative_to(raiz.resolve()).as_posix()
    except ValueError:
        return ruta.resolve().as_posix()


def ahora() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ejecutar(proyecto: Path, raiz: Path, generado: str | None = None) -> Path:
    """Genera el programa del proyecto, imprime el resumen y devuelve la ruta escrita."""
    r = aplicacion.ejecutar(AlmacenLocal(raiz), _relativa(proyecto, raiz), generado or ahora())
    for f in r.programa["factibilidad"]:
        estado = (f"útil {f['util_m2']} m², construida {f['construida_m2']} m²" if f["viable"]
                  else f"no viable: {f['motivo']}")
        print(f"{f['brief']} p{f['pisos']} {f['nivel']}: {estado}")
    return proyecto / SALIDA


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m programa_34.m3_programa",
                                     description="Módulo 3: genera proyectos/<id>/03_programa.yaml")
    parser.add_argument("proyecto", help="carpeta del proyecto, por ejemplo proyectos/ejemplo")
    parser.add_argument("--raiz", default=".", help="raíz del repo, donde está datos/ (por defecto: .)")
    parser.add_argument("--generado", default=None, help="timestamp fijo para meta.generado (pruebas)")
    args = parser.parse_args(argv)
    try:
        destino = ejecutar(Path(args.proyecto), Path(args.raiz), args.generado)
    except ErrorValidacion as e:
        print(e, file=sys.stderr)
        return 2
    print(f"escrito {destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
