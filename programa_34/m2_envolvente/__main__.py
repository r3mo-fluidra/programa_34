"""CLI del módulo 2: python -m programa_34.m2_envolvente proyectos/<id>

Adaptador local: arma el almacén en disco, pone la hora en `generado` y llama a `aplicacion.ejecutar`,
que lee proyectos/<id>/01_sitio.yaml y datos/normativa/<nombre>.yaml y escribe proyectos/<id>/02_envolvente.yaml.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from programa_34.comun.almacen import AlmacenLocal
from programa_34.comun.cli import ahora, ruta_proyecto
from programa_34.comun.errores import ErrorValidacion
from programa_34.m2_envolvente import aplicacion


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m programa_34.m2_envolvente",
                                     description="Módulo 2: genera proyectos/<id>/02_envolvente.yaml")
    parser.add_argument("proyecto", help="carpeta del proyecto relativa a --raiz, por ejemplo proyectos/ejemplo")
    parser.add_argument("--raiz", default=".", help="raíz del repo, donde está datos/ (por defecto: .)")
    parser.add_argument("--generado", default=None, help="timestamp fijo para meta.generado (pruebas)")
    args = parser.parse_args(argv)
    raiz = Path(args.raiz)
    try:
        r = aplicacion.ejecutar(AlmacenLocal(raiz), ruta_proyecto(Path(args.proyecto), raiz), args.generado or ahora())
    except ErrorValidacion as e:
        print(e, file=sys.stderr)
        return 2
    e = r.envolvente
    if e["edificable"]:
        print(f"huella {e['huella_max_m2']} m², construible {e['area_construible_m2']} m², "
              f"{e['pisos_max']} pisos, ancho útil {e['ancho_util_m']} m"
              + (f" ({len(e['advertencias'])} advertencias)" if e["advertencias"] else ""))
    else:
        print(f"no edificable: {e['motivo']}")
    print(f"escrito {raiz / r.destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
