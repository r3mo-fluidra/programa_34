"""CLI de la cabida: python -m programa_34.cabida proyectos/<id>

Adaptador local: arma el almacén en disco, pone la hora en `generado` y llama a `aplicacion.ejecutar`, que escribe
proyectos/<id>/cabida.yaml.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from programa_34.cabida import aplicacion
from programa_34.comun.almacen import AlmacenLocal
from programa_34.comun.cli import ahora, ruta_proyecto
from programa_34.comun.errores import ErrorValidacion


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m programa_34.cabida",
                                     description="Cabida: genera proyectos/<id>/cabida.yaml (qué casas caben)")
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
    c = r.cabida
    h = c["huella_partida"]
    print(f"lote {h['tipo_lote']} ({h['forma']}): frente {h['frente_edificable_m']} m, fondo "
          f"{h['fondo_edificable_m']} m")
    for f in c["variantes"]:
        caben = [t["nombre"] for t in f["tipologias"] if t["cabe"]]
        print(f"  {f['id']}: {len(caben)} de {len(f['tipologias'])} tipologías caben"
              + (f" ({', '.join(caben)})" if caben else f" — {f.get('motivo', '')}"))
    if c["sin_solucion"]:
        print(f"SIN SOLUCIÓN: {c['sin_solucion']}")
    print(f"escrito {raiz / r.destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
