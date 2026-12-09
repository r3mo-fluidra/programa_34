"""CLI del catálogo: python -m programa_34.comun.catalogo_cli revisar <perfil>

Adaptador local: lee datos/perfiles/<perfil>/catalogo_espacios.yaml bajo --raiz, lo valida e imprime los
avisos de `revisar_catalogo` en stdout. No escribe nada. Código 0 con o sin avisos; 2 si el catálogo no es válido.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from programa_34.comun.almacen import AlmacenLocal
from programa_34.comun.catalogo import NOMBRE, revisar_catalogo, validar_catalogo
from programa_34.comun.errores import ErrorValidacion
from programa_34.comun.perfil import leer_archivos, perfil_de, ruta_perfil
from programa_34.comun.yaml_io import cargar


def revisar(perfil: str, raiz: Path) -> list[str]:
    """Avisos del catálogo del perfil; ErrorValidacion si el perfil o el catálogo no son válidos."""
    ruta = ruta_perfil(perfil_de({"perfil": perfil}, "(argumento perfil)"), NOMBRE)
    catalogo = cargar(leer_archivos(AlmacenLocal(raiz), {"catalogo": ruta}, "que exista")["catalogo"], ruta)
    fallas = validar_catalogo(catalogo, ruta)
    if fallas:
        raise ErrorValidacion(fallas)
    return revisar_catalogo(catalogo)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m programa_34.comun.catalogo_cli",
                                     description="Revisa el catálogo de un perfil (solo lectura)")
    sub = parser.add_subparsers(dest="comando", required=True)
    rev = sub.add_parser("revisar", help="valida el catálogo e imprime sus avisos")
    rev.add_argument("perfil", help="carpeta de datos/perfiles/, por ejemplo california")
    rev.add_argument("--raiz", default=".", help="raíz del repo, donde está datos/ (por defecto: .)")
    args = parser.parse_args(argv)
    try:
        avisos = revisar(args.perfil, Path(args.raiz))
    except ErrorValidacion as e:
        print(e, file=sys.stderr)
        return 2
    for a in avisos:
        print(a)
    print(f"{len(avisos)} aviso(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
