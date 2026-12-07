"""CLI del módulo 3: python -m programa_34.m3_programa proyectos/<id>

Único lugar con I/O: lee las cuatro entradas, calcula sha256_12 y `generado`,
llama al núcleo puro y escribe proyectos/<id>/03_programa.yaml.
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

from programa_34.comun.errores import ErrorValidacion, Falla
from programa_34.comun.meta import sha256_12
from programa_34.comun.yaml_io import cargar
from programa_34.m3_programa.motor import generar_programa
from programa_34.m3_programa.salida import a_yaml

SALIDA = "03_programa.yaml"


def _relativa(ruta: Path, raiz: Path) -> str:
    try:
        return ruta.resolve().relative_to(raiz.resolve()).as_posix()
    except ValueError:
        return ruta.resolve().as_posix()


def ejecutar(proyecto: Path, raiz: Path, generado: str | None = None) -> Path:
    """Genera el programa del proyecto y devuelve la ruta escrita."""
    rutas = {"brief": proyecto / "00_brief.yaml", "envolvente": proyecto / "02_envolvente.yaml"}
    crudos = {k: r.read_bytes() for k, r in rutas.items()}
    datos = {k: cargar(v) for k, v in crudos.items()}
    perfil = datos["brief"].get("perfil") if isinstance(datos["brief"], dict) else None
    if not isinstance(perfil, str) or not perfil:
        raise ErrorValidacion([Falla(_relativa(rutas["brief"], raiz), "perfil",
                                     "el nombre de una carpeta de datos/perfiles/", perfil)])
    carpeta = raiz / "datos" / "perfiles" / perfil
    rutas["catalogo"] = carpeta / "catalogo_espacios.yaml"
    rutas["factores"] = carpeta / "factores.yaml"
    faltan = [Falla(_relativa(rutas[k], raiz), "(archivo)", f"que exista para el perfil '{perfil}'")
              for k in ("catalogo", "factores") if not rutas[k].is_file()]
    if faltan:
        raise ErrorValidacion(faltan)
    for k in ("catalogo", "factores"):
        crudos[k] = rutas[k].read_bytes()
        datos[k] = cargar(crudos[k])
    entradas = {k: {"archivo": _relativa(rutas[k], raiz), "sha256_12": sha256_12(crudos[k])}
                for k in ("brief", "envolvente", "catalogo", "factores")}
    if generado is None:
        generado = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    resultado = generar_programa(datos["brief"], datos["envolvente"], datos["catalogo"], datos["factores"],
                                 generado, entradas)
    destino = proyecto / SALIDA
    destino.write_bytes(a_yaml(resultado).encode("utf-8"))
    for f in resultado["factibilidad"]:
        estado = (f"útil {f['util_m2']} m², construida {f['construida_m2']} m²" if f["viable"]
                  else f"no viable: {f['motivo']}")
        print(f"{f['brief']} p{f['pisos']} {f['nivel']}: {estado}")
    return destino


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
