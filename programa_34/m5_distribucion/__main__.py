"""CLI del módulo 5: python -m programa_34.m5_distribucion proyectos/<id>

Adaptador local: arma el almacén en disco, pone la hora en `generado` y llama a `aplicacion.ejecutar`, que lee
04_variantes.yaml (y el 03 y el 02 de la misma carpeta, el catálogo y distribucion.yaml de su perfil) y escribe
proyectos/<id>/05_plantas.yaml.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from programa_34.comun.almacen import AlmacenLocal
from programa_34.comun.cli import ahora, ruta_proyecto
from programa_34.comun.errores import ErrorValidacion
from programa_34.m5_distribucion import aplicacion


def _imprimir_resumen(plantas: dict) -> None:
    for p in plantas["plantas"]:
        m = p["medido"]
        print(f"{p['id']}: puntaje {p['evaluacion']['puntaje']}, directas {m['relaciones_directas_cumplidas_pct']} %, "
              f"circulación {m['circulacion_pct']} %")
    for s in plantas["sin_planta"]:
        print(f"{s['variante']}: sin planta ({', '.join(f'{k} {n}' for k, n in s['fallas'].items())})")
    r = plantas["resumen"]
    print(f"variantes {r['variantes']}, plantas {r['plantas']}, sin planta {r['sin_planta']}")


def ejecutar_en_disco(proyecto: Path, raiz: Path, generado: str | None = None,
                      aceptar_desactualizado: bool = False) -> Path:
    r = aplicacion.ejecutar(AlmacenLocal(raiz), ruta_proyecto(proyecto, raiz), generado or ahora(),
                            aceptar_desactualizado)
    _imprimir_resumen(r.plantas)
    for aviso in r.advertencias:
        print(f"aviso: {aviso}", file=sys.stderr)
    return Path(raiz) / r.destino


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m programa_34.m5_distribucion",
                                     description="Módulo 5: genera proyectos/<id>/05_plantas.yaml")
    parser.add_argument("proyecto", help="carpeta del proyecto relativa a --raiz, por ejemplo proyectos/ejemplo")
    parser.add_argument("--raiz", default=".", help="raíz del repo, donde está datos/ (por defecto: .)")
    parser.add_argument("--generado", default=None, help="timestamp fijo para meta.generado (pruebas)")
    parser.add_argument("--aceptar-desactualizado", action="store_true",
                        help="generar aunque el 04 se haya hecho con otro 03, 02 o catálogo (queda como aviso)")
    args = parser.parse_args(argv)
    try:
        destino = ejecutar_en_disco(Path(args.proyecto), Path(args.raiz), args.generado, args.aceptar_desactualizado)
    except ErrorValidacion as e:
        print(e, file=sys.stderr)
        return 2
    print(f"escrito {destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
