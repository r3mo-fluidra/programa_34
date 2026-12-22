"""Caso de uso del módulo 1 sobre un almacén: leer el lote y la normativa, escribir 01_sitio.yaml.

No toca el disco ni el reloj: todo pasa por el `Almacen` y `generado` llega desde afuera (CLI o Lambda).
"""
from __future__ import annotations

from dataclasses import dataclass

from programa_34.comun.almacen import Almacen, normalizar, unir
from programa_34.comun.errores import ErrorValidacion, Falla
from programa_34.comun.meta import entradas_desde
from programa_34.comun.perfil import PATRON_PERFIL, leer_archivos
from programa_34.comun.yaml_io import cargar, volcar
from programa_34.m1_sitio.sitio import analizar_sitio

SALIDA = "01_sitio.yaml"
ENTRADA = "insumos/lote.yaml"
COMENTARIO = ("Salida del módulo 1 (sitio@1). No se edita a mano: editar insumos/lote.yaml y volver a correr el módulo 1.\n"
              "Lados L1..Ln en el orden de los vértices del lote; posición respecto a la vía principal (la usa el módulo 2).")


@dataclass(frozen=True)
class Resultado:
    destino: str   # ruta escrita en el almacén
    sitio: dict    # contenido de 01_sitio.yaml


def ruta_normativa(entrada, archivo: str) -> str:
    """datos/normativa/<normativa>.yaml desde la entrada; ErrorValidacion si el nombre no es simple."""
    nombre = entrada.get("normativa") if isinstance(entrada, dict) else None
    if not isinstance(nombre, str) or not PATRON_PERFIL.fullmatch(nombre):
        raise ErrorValidacion([Falla(archivo, "normativa",
                                     "el nombre de un archivo de datos/normativa/ sin .yaml ([a-z0-9_-]+)", nombre)])
    return f"datos/normativa/{nombre}.yaml"


def ejecutar(almacen: Almacen, proyecto: str, generado: str) -> Resultado:
    """Genera `<proyecto>/01_sitio.yaml`. Lanza ErrorValidacion con todas las fallas."""
    proyecto = normalizar(proyecto)
    rutas = {"lote": unir(proyecto, ENTRADA)}
    crudos = leer_archivos(almacen, rutas, "que exista (lo escribe el usuario o el formulario)")
    entrada = cargar(crudos["lote"], rutas["lote"])
    rutas["normativa"] = ruta_normativa(entrada, rutas["lote"])
    crudos.update(leer_archivos(almacen, {"normativa": rutas["normativa"]}, "que exista (datos/normativa/)"))
    normativa = cargar(crudos["normativa"], rutas["normativa"])
    sitio = analizar_sitio(entrada, normativa, generado, entradas_desde(rutas, crudos), rutas)
    destino = unir(proyecto, SALIDA)
    almacen.escribir(destino, volcar(sitio, COMENTARIO).encode("utf-8"))
    return Resultado(destino=destino, sitio=sitio)
