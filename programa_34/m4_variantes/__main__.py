"""CLI del módulo 4: python -m programa_34.m4_variantes proyectos/<id>

Adaptador local: arma el almacén en disco, pone la hora en `generado` y llama a
`aplicacion.ejecutar`, que lee 03_programa.yaml y el catálogo de su perfil y escribe
proyectos/<id>/04_variantes.yaml.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from programa_34.comun.almacen import AlmacenLocal
from programa_34.comun.cli import ahora, ruta_proyecto
from programa_34.comun.errores import ErrorValidacion
from programa_34.m4_variantes import aplicacion

ENTRADA = aplicacion.ENTRADA
SALIDA = aplicacion.SALIDA


def _imprimir_resumen(resultado: dict) -> None:
    por_programa: dict[str, list] = {}
    for v in resultado["variantes"]:
        por_programa.setdefault(v["programa"], []).append(v)
    for pid, vs in por_programa.items():
        print(f"{pid} (puntaje {vs[0]['puntaje_programa']}): {len(vs)} variantes")
    r = resultado["resumen"]
    print(f"candidatos {r['candidatos']}, variantes {r['variantes']}, duplicados {r['duplicados']}, "
          f"descartadas {r['descartadas']}")


def ejecutar_en_disco(proyecto: Path, raiz: Path, generado: str | None = None, aceptar_desactualizado: bool = False) -> Path:
    """Genera las variantes del proyecto, imprime el resumen (y los avisos en stderr) y devuelve la ruta escrita."""
    r = aplicacion.ejecutar(AlmacenLocal(raiz), ruta_proyecto(proyecto, raiz), generado or ahora(),
                            aceptar_desactualizado)
    _imprimir_resumen(r.variantes)
    for aviso in r.advertencias:
        print(f"aviso: {aviso}", file=sys.stderr)
    return Path(raiz) / r.destino


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m programa_34.m4_variantes",
                                     description="Módulo 4: genera proyectos/<id>/04_variantes.yaml")
    parser.add_argument("proyecto", help="carpeta del proyecto relativa a --raiz, por ejemplo proyectos/ejemplo")
    parser.add_argument("--raiz", default=".", help="raíz del repo, donde está datos/ (por defecto: .)")
    parser.add_argument("--generado", default=None, help="timestamp fijo para meta.generado (pruebas)")
    parser.add_argument("--aceptar-desactualizado", action="store_true",
                        help="generar aunque 03_programa.yaml se haya hecho con otro catálogo (queda como aviso)")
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
