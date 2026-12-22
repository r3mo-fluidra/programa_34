"""Caso de uso del módulo 2 sobre un almacén: leer el 01 y la normativa, escribir 02_envolvente.yaml.

No toca el disco ni el reloj: todo pasa por el `Almacen` y `generado` llega desde afuera (CLI o Lambda).
"""
from __future__ import annotations

from dataclasses import dataclass

from programa_34.comun.almacen import Almacen, normalizar, unir
from programa_34.comun.envolvente import NOMBRE as SALIDA
from programa_34.comun.meta import entradas_desde
from programa_34.comun.perfil import leer_archivos
from programa_34.comun.yaml_io import cargar, volcar
from programa_34.m1_sitio.aplicacion import SALIDA as SITIO
from programa_34.m1_sitio.aplicacion import ruta_normativa
from programa_34.m2_envolvente.envolvente import calcular_envolvente

COMENTARIO = ("Salida del módulo 2 (envolvente@1). No se edita a mano: editar insumos/lote.yaml o la normativa y volver\n"
              "a correr los módulos 1 y 2.")


@dataclass(frozen=True)
class Resultado:
    destino: str       # ruta escrita en el almacén
    envolvente: dict   # contenido de 02_envolvente.yaml


def ejecutar(almacen: Almacen, proyecto: str, generado: str) -> Resultado:
    """Genera `<proyecto>/02_envolvente.yaml`. Lanza ErrorValidacion con todas las fallas."""
    proyecto = normalizar(proyecto)
    rutas = {"sitio": unir(proyecto, SITIO)}
    crudos = leer_archivos(almacen, rutas, "que exista (lo genera el módulo 1)")
    sitio = cargar(crudos["sitio"], rutas["sitio"])
    rutas["normativa"] = ruta_normativa(sitio, rutas["sitio"])
    crudos.update(leer_archivos(almacen, {"normativa": rutas["normativa"]}, "que exista (datos/normativa/)"))
    normativa = cargar(crudos["normativa"], rutas["normativa"])
    env = calcular_envolvente(sitio, normativa, generado, entradas_desde(rutas, crudos), rutas)
    destino = unir(proyecto, SALIDA)
    almacen.escribir(destino, volcar(env, COMENTARIO).encode("utf-8"))
    return Resultado(destino=destino, envolvente=env)
