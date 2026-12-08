"""Caso de uso del módulo 3 sobre un almacén: leer entradas, generar y escribir 03_programa.yaml.

No toca el disco ni el reloj por sí mismo: todo pasa por el `Almacen` que recibe y `generado`
llega desde afuera. Lo usan el CLI (almacén local) y, más adelante, el handler de Lambda (S3).
"""
from __future__ import annotations

from dataclasses import dataclass

from programa_34.comun.almacen import Almacen, unir
from programa_34.comun.errores import ErrorValidacion, Falla
from programa_34.comun.meta import entradas_desde
from programa_34.comun.yaml_io import cargar
from programa_34.m3_programa.motor import generar_programa
from programa_34.m3_programa.salida import a_yaml

SALIDA = "03_programa.yaml"
ENTRADAS_PROYECTO = {"brief": "00_brief.yaml", "envolvente": "02_envolvente.yaml"}
ENTRADAS_PERFIL = {"catalogo": "catalogo_espacios.yaml", "factores": "factores.yaml"}
ORDEN_ENTRADAS = ("brief", "envolvente", "catalogo", "factores")


@dataclass(frozen=True)
class Resultado:
    destino: str        # ruta escrita en el almacén
    programa: dict      # contenido de 03_programa.yaml


def rutas_perfil(perfil: str) -> dict:
    """Rutas del catálogo y los factores del perfil: datos/perfiles/<perfil>/..."""
    return {k: f"datos/perfiles/{perfil}/{nombre}" for k, nombre in ENTRADAS_PERFIL.items()}


def perfil_del_brief(brief, archivo: str) -> str:
    perfil = brief.get("perfil") if isinstance(brief, dict) else None
    if not isinstance(perfil, str) or not perfil:
        raise ErrorValidacion([Falla(archivo, "perfil", "el nombre de una carpeta de datos/perfiles/", perfil)])
    return perfil


def ejecutar(almacen: Almacen, proyecto: str, generado: str) -> Resultado:
    """Genera `<proyecto>/03_programa.yaml`. Lanza ErrorValidacion con todas las fallas."""
    rutas = {k: unir(proyecto, nombre) for k, nombre in ENTRADAS_PROYECTO.items()}
    crudos = {k: almacen.leer(r) for k, r in rutas.items()}
    datos = {k: cargar(v) for k, v in crudos.items()}
    perfil = perfil_del_brief(datos["brief"], rutas["brief"])
    rutas.update(rutas_perfil(perfil))
    faltan = [Falla(rutas[k], "(archivo)", f"que exista para el perfil '{perfil}'")
              for k in ENTRADAS_PERFIL if not almacen.existe(rutas[k])]
    if faltan:
        raise ErrorValidacion(faltan)
    for k in ENTRADAS_PERFIL:
        crudos[k] = almacen.leer(rutas[k])
        datos[k] = cargar(crudos[k])
    entradas = entradas_desde({k: rutas[k] for k in ORDEN_ENTRADAS}, crudos)
    programa = generar_programa(datos["brief"], datos["envolvente"], datos["catalogo"], datos["factores"],
                                generado, entradas)
    destino = unir(proyecto, SALIDA)
    almacen.escribir(destino, a_yaml(programa).encode("utf-8"))
    return Resultado(destino=destino, programa=programa)
