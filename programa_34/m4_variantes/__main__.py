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
from programa_34.comun.cli import ahora, relativa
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


def ejecutar(proyecto: Path, raiz: Path, generado: str | None = None) -> Path:
    """Genera las variantes del proyecto, imprime el resumen y devuelve la ruta escrita."""
    r = aplicacion.ejecutar(AlmacenLocal(raiz), relativa(proyecto, raiz), generado or ahora())
    _imprimir_resumen(r.variantes)
    return proyecto / SALIDA


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m programa_34.m4_variantes",
                                     description="Módulo 4: genera proyectos/<id>/04_variantes.yaml")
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
