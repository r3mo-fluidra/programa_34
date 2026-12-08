"""Caso de uso del módulo 4 sobre un almacén: leer entradas, generar y escribir 04_variantes.yaml.

No toca el disco ni el reloj por sí mismo: todo pasa por el `Almacen` que recibe y `generado`
llega desde afuera. Lo usan el CLI (almacén local) y, más adelante, el handler de Lambda (S3).
"""
from __future__ import annotations

from dataclasses import dataclass

from programa_34.comun.almacen import Almacen, unir
from programa_34.comun.meta import entradas_desde
from programa_34.comun.perfil import exigir_archivos, perfil_de, ruta_perfil
from programa_34.comun.yaml_io import cargar
from programa_34.m4_variantes.motor import generar_variantes
from programa_34.m4_variantes.salida import a_yaml

ENTRADA = "03_programa.yaml"
SALIDA = "04_variantes.yaml"
CATALOGO = "catalogo_espacios.yaml"


@dataclass(frozen=True)
class Resultado:
    destino: str        # ruta escrita en el almacén
    variantes: dict     # contenido de 04_variantes.yaml


def ejecutar(almacen: Almacen, proyecto: str, generado: str) -> Resultado:
    """Genera `<proyecto>/04_variantes.yaml`. Lanza ErrorValidacion con todas las fallas."""
    rutas = {"programa": unir(proyecto, ENTRADA)}
    exigir_archivos(almacen, [rutas["programa"]], "que exista (correr antes el módulo 3)")
    crudos = {"programa": almacen.leer(rutas["programa"])}
    datos = {"programa": cargar(crudos["programa"])}
    perfil = perfil_de(datos["programa"], rutas["programa"])
    rutas["catalogo"] = ruta_perfil(perfil, CATALOGO)
    exigir_archivos(almacen, [rutas["catalogo"]], f"que exista para el perfil '{perfil}'")
    crudos["catalogo"] = almacen.leer(rutas["catalogo"])
    datos["catalogo"] = cargar(crudos["catalogo"])
    variantes = generar_variantes(datos["programa"], datos["catalogo"], generado, entradas_desde(rutas, crudos))
    destino = unir(proyecto, SALIDA)
    almacen.escribir(destino, a_yaml(variantes).encode("utf-8"))
    return Resultado(destino=destino, variantes=variantes)
