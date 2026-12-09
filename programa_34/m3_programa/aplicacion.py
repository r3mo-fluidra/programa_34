"""Caso de uso del módulo 3 sobre un almacén: leer entradas, generar y escribir 03_programa.yaml.

No toca el disco ni el reloj por sí mismo: todo pasa por el `Almacen` que recibe y `generado`
llega desde afuera. Lo usan el CLI (almacén local) y, más adelante, el handler de Lambda (S3).
"""
from __future__ import annotations

from dataclasses import dataclass

from programa_34.comun.almacen import Almacen, normalizar, unir
from programa_34.comun.catalogo import NOMBRE as NOMBRE_CATALOGO
from programa_34.comun.envolvente import NOMBRE as NOMBRE_ENVOLVENTE
from programa_34.comun.meta import entradas_desde
from programa_34.comun.perfil import leer_archivos, perfil_de, ruta_perfil
from programa_34.comun.yaml_io import cargar
from programa_34.m3_programa.motor import generar_programa
from programa_34.m3_programa.salida import a_yaml

SALIDA = "03_programa.yaml"
ENTRADAS_PROYECTO = {"brief": "00_brief.yaml", "envolvente": NOMBRE_ENVOLVENTE}
ENTRADAS_PERFIL = {"catalogo": NOMBRE_CATALOGO, "factores": "factores.yaml"}
ORDEN_ENTRADAS = ("brief", "envolvente", "catalogo", "factores")


@dataclass(frozen=True)
class Resultado:
    destino: str        # ruta escrita en el almacén
    programa: dict      # contenido de 03_programa.yaml


def rutas_perfil(perfil: str) -> dict:
    """Rutas del catálogo y los factores del perfil: datos/perfiles/<perfil>/..."""
    return {k: ruta_perfil(perfil, nombre) for k, nombre in ENTRADAS_PERFIL.items()}


def ejecutar(almacen: Almacen, proyecto: str, generado: str) -> Resultado:
    """Genera `<proyecto>/03_programa.yaml`. Lanza ErrorValidacion con todas las fallas."""
    proyecto = normalizar(proyecto)
    rutas = {k: unir(proyecto, nombre) for k, nombre in ENTRADAS_PROYECTO.items()}
    crudos = leer_archivos(almacen, rutas, "que exista (lo generan los módulos 0 y 2)")
    datos = {k: cargar(v, rutas[k]) for k, v in crudos.items()}
    perfil = perfil_de(datos["brief"], rutas["brief"])
    del_perfil = rutas_perfil(perfil)
    rutas.update(del_perfil)
    crudos.update(leer_archivos(almacen, del_perfil, f"que exista para el perfil '{perfil}'"))
    datos.update({k: cargar(crudos[k], rutas[k]) for k in del_perfil})
    entradas = entradas_desde({k: rutas[k] for k in ORDEN_ENTRADAS}, crudos)
    programa = generar_programa(datos["brief"], datos["envolvente"], datos["catalogo"], datos["factores"],
                                generado, entradas)
    destino = unir(proyecto, SALIDA)
    almacen.escribir(destino, a_yaml(programa).encode("utf-8"))
    return Resultado(destino=destino, programa=programa)
