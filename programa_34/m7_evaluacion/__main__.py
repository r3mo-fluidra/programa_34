"""CLI del módulo 7: python -m programa_34.m7_evaluacion proyectos/<id>

Adaptador local: arma el almacén en disco, pone la hora en `generado` y llama a `aplicacion.ejecutar`, que lee las
salidas 00 a 06, pesos_evaluacion.yaml y factores.yaml del perfil, y escribe proyectos/<id>/07_evaluacion.yaml.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from programa_34.comun.almacen import AlmacenLocal
from programa_34.comun.cli import ahora, ruta_proyecto
from programa_34.comun.errores import ErrorValidacion
from programa_34.m7_evaluacion import aplicacion


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m programa_34.m7_evaluacion",
                                     description="Módulo 7: genera proyectos/<id>/07_evaluacion.yaml")
    parser.add_argument("proyecto", help="carpeta del proyecto relativa a --raiz, por ejemplo proyectos/ejemplo")
    parser.add_argument("--raiz", default=".", help="raíz del repo, donde está datos/ (por defecto: .)")
    parser.add_argument("--generado", default=None, help="timestamp fijo para meta.generado (pruebas)")
    parser.add_argument("--aceptar-desactualizado", action="store_true",
                        help="seguir (con advertencia) si alguna salida 00 a 06 se hizo con entradas viejas")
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
    res = r.evaluacion["resumen"]
    print(f"plantas {res['plantas']}: pasan {res['pasan']}, no pasan {res['no_pasan']}, "
          f"grupos sin planta {res['grupos_sin_planta']}")
    for m in r.evaluacion["mejores"]:
        print(f"  {m['brief']} {m['nivel']}: {m['planta']} ({m['score']})")
    print(f"escrito {raiz / r.destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
