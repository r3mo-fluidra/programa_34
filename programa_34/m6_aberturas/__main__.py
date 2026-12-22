"""CLI del módulo 6: python -m programa_34.m6_aberturas proyectos/<id>

Adaptador local: arma el almacén en disco, pone la hora en `generado` y llama a `aplicacion.ejecutar`,
que lee 05_plantas.yaml, 02_envolvente.yaml, 01_sitio.yaml y datos/perfiles/<perfil>/aberturas.yaml y escribe
proyectos/<id>/06_aberturas.yaml.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from programa_34.comun.almacen import AlmacenLocal
from programa_34.comun.cli import ahora, ruta_proyecto
from programa_34.comun.errores import ErrorValidacion
from programa_34.m6_aberturas import aplicacion


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m programa_34.m6_aberturas",
                                     description="Módulo 6: genera proyectos/<id>/06_aberturas.yaml")
    parser.add_argument("proyecto", help="carpeta del proyecto relativa a --raiz, por ejemplo proyectos/ejemplo")
    parser.add_argument("--raiz", default=".", help="raíz del repo, donde está datos/ (por defecto: .)")
    parser.add_argument("--generado", default=None, help="timestamp fijo para meta.generado (pruebas)")
    parser.add_argument("--aceptar-desactualizado", action="store_true",
                        help="seguir (con advertencia) si el 05 o el 02 se hicieron con entradas viejas")
    args = parser.parse_args(argv)
    raiz = Path(args.raiz)
    try:
        r = aplicacion.ejecutar(AlmacenLocal(raiz), ruta_proyecto(Path(args.proyecto), raiz),
                                args.generado or ahora(), args.aceptar_desactualizado)
    except ErrorValidacion as e:
        print(e, file=sys.stderr)
        return 2
    for a in r.advertencias:
        print(f"aviso: {a}", file=sys.stderr)
    res = r.aberturas["resumen"]
    print(f"plantas {res['plantas']} (sin fallas {res['sin_fallas']}), aberturas {res['aberturas']}, "
          f"ventanas {res['ventanas']}, fallas {res['fallas_por_regla'] or 'ninguna'}")
    print(f"escrito {raiz / r.destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
