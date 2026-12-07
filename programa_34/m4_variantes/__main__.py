"""CLI del módulo 4: python -m programa_34.m4_variantes proyectos/<id>

Único lugar con I/O: lee 03_programa.yaml y el catálogo de su perfil, calcula sha256_12 y
`generado`, llama al núcleo puro y escribe proyectos/<id>/04_variantes.yaml.
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

from programa_34.comun.errores import ErrorValidacion, Falla
from programa_34.comun.meta import sha256_12
from programa_34.comun.yaml_io import cargar
from programa_34.m4_variantes.motor import generar_variantes
from programa_34.m4_variantes.salida import a_yaml

ENTRADA = "03_programa.yaml"
SALIDA = "04_variantes.yaml"


def _relativa(ruta: Path, raiz: Path) -> str:
    try:
        return ruta.resolve().relative_to(raiz.resolve()).as_posix()
    except ValueError:
        return ruta.resolve().as_posix()


def ejecutar(proyecto: Path, raiz: Path, generado: str | None = None) -> Path:
    """Genera las variantes del proyecto y devuelve la ruta escrita."""
    rutas = {"programa": proyecto / ENTRADA}
    if not rutas["programa"].is_file():
        raise ErrorValidacion([Falla(_relativa(rutas["programa"], raiz), "(archivo)",
                                     "que exista (correr antes el módulo 3)")])
    crudos = {"programa": rutas["programa"].read_bytes()}
    datos = {"programa": cargar(crudos["programa"])}
    perfil = datos["programa"].get("perfil") if isinstance(datos["programa"], dict) else None
    if not isinstance(perfil, str) or not perfil:
        raise ErrorValidacion([Falla(_relativa(rutas["programa"], raiz), "perfil",
                                     "el nombre de una carpeta de datos/perfiles/", perfil)])
    rutas["catalogo"] = raiz / "datos" / "perfiles" / perfil / "catalogo_espacios.yaml"
    if not rutas["catalogo"].is_file():
        raise ErrorValidacion([Falla(_relativa(rutas["catalogo"], raiz), "(archivo)",
                                     f"que exista para el perfil '{perfil}'")])
    crudos["catalogo"] = rutas["catalogo"].read_bytes()
    datos["catalogo"] = cargar(crudos["catalogo"])
    entradas = {k: {"archivo": _relativa(rutas[k], raiz), "sha256_12": sha256_12(crudos[k])}
                for k in ("programa", "catalogo")}
    if generado is None:
        generado = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    resultado = generar_variantes(datos["programa"], datos["catalogo"], generado, entradas)
    destino = proyecto / SALIDA
    destino.write_bytes(a_yaml(resultado).encode("utf-8"))
    por_programa: dict[str, list] = {}
    for v in resultado["variantes"]:
        por_programa.setdefault(v["programa"], []).append(v)
    for pid, vs in por_programa.items():
        print(f"{pid} (puntaje {vs[0]['puntaje_programa']}): {len(vs)} variantes")
    r = resultado["resumen"]
    print(f"candidatos {r['candidatos']}, variantes {r['variantes']}, duplicados {r['duplicados']}, "
          f"descartadas {r['descartadas']}")
    return destino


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
