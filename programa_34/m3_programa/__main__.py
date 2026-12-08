"""CLI del módulo 3: python -m programa_34.m3_programa proyectos/<id>

Adaptador local: arma el almacén en disco, pone la hora en `generado` y llama a
`aplicacion.ejecutar`, que lee las cuatro entradas y escribe proyectos/<id>/03_programa.yaml.
La carpeta del proyecto es relativa a --raiz (por defecto, la carpeta actual).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from programa_34.comun.almacen import AlmacenLocal
from programa_34.comun.cli import ahora, ruta_proyecto
from programa_34.comun.errores import ErrorValidacion
from programa_34.m3_programa import aplicacion

SALIDA = aplicacion.SALIDA


def ejecutar_en_disco(proyecto: Path, raiz: Path, generado: str | None = None) -> Path:
    """Genera el programa del proyecto, imprime el resumen y devuelve la ruta escrita."""
    r = aplicacion.ejecutar(AlmacenLocal(raiz), ruta_proyecto(proyecto, raiz), generado or ahora())
    for f in r.programa["factibilidad"]:
        estado = (f"útil {f['util_m2']} m², construida {f['construida_m2']} m²" if f["viable"]
                  else f"no viable: {f['motivo']}")
        print(f"{f['brief']} p{f['pisos']} {f['nivel']}: {estado}")
    return Path(raiz) / r.destino


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m programa_34.m3_programa",
                                     description="Módulo 3: genera proyectos/<id>/03_programa.yaml")
    parser.add_argument("proyecto", help="carpeta del proyecto relativa a --raiz, por ejemplo proyectos/ejemplo")
    parser.add_argument("--raiz", default=".", help="raíz del repo, donde está datos/ (por defecto: .)")
    parser.add_argument("--generado", default=None, help="timestamp fijo para meta.generado (pruebas)")
    args = parser.parse_args(argv)
    try:
        destino = ejecutar_en_disco(Path(args.proyecto), Path(args.raiz), args.generado)
    except ErrorValidacion as e:
        print(e, file=sys.stderr)
        return 2
    print(f"escrito {destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
