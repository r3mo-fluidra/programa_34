"""Caso de uso del módulo 0 sobre un almacén: leer la entrada del usuario y los datos, escribir 00_brief.yaml.

No toca el disco ni el reloj: todo pasa por el `Almacen` y `generado` llega desde afuera (CLI o Lambda).
"""
from __future__ import annotations

from dataclasses import dataclass

from programa_34.comun.almacen import Almacen, normalizar, unir
from programa_34.comun.errores import ErrorValidacion
from programa_34.comun.meta import entradas_desde
from programa_34.comun.perfil import leer_archivos, perfil_de, ruta_perfil
from programa_34.comun.yaml_io import cargar, volcar
from programa_34.m0_brief.brief import resolver_brief, validar_sin_arquetipos

SALIDA = "00_brief.yaml"
ENTRADA = "insumos/brief.yaml"
ESQUEMA_BRIEF = "datos/esquema_brief.yaml"
ARQUETIPOS = "arquetipos_familia.yaml"
COMENTARIO = ("Salida del módulo 0 (brief@3). Se puede editar: es la única salida que también es entrada.\n"
              "Para rehacerla: editar insumos/brief.yaml y volver a correr el módulo 0.")


@dataclass(frozen=True)
class Resultado:
    destino: str   # ruta escrita en el almacén
    brief: dict    # contenido de 00_brief.yaml


def ejecutar(almacen: Almacen, proyecto: str, generado: str) -> Resultado:
    """Genera `<proyecto>/00_brief.yaml`. Lanza ErrorValidacion con todas las fallas."""
    proyecto = normalizar(proyecto)
    rutas = {"entrada": unir(proyecto, ENTRADA), "esquema_brief": ESQUEMA_BRIEF}
    crudos = leer_archivos(almacen, rutas, "que exista (lo escribe el usuario o el formulario)")
    datos = {k: cargar(v, rutas[k]) for k, v in crudos.items()}
    try:
        perfil = perfil_de(datos["entrada"], rutas["entrada"])
    except ErrorValidacion:
        # sin perfil no hay arquetipos, pero el resto de la entrada se valida igual: todas las fallas de una vez
        raise ErrorValidacion(validar_sin_arquetipos(datos["entrada"], datos["esquema_brief"], rutas)) from None
    rutas["arquetipos"] = ruta_perfil(perfil, ARQUETIPOS)
    crudos.update(leer_archivos(almacen, {"arquetipos": rutas["arquetipos"]},
                                f"que exista para el perfil '{perfil}'"))
    datos["arquetipos"] = cargar(crudos["arquetipos"], rutas["arquetipos"])
    brief = resolver_brief(datos["entrada"], datos["esquema_brief"], datos["arquetipos"], generado,
                           entradas_desde(rutas, crudos), rutas)
    destino = unir(proyecto, SALIDA)
    almacen.escribir(destino, volcar(brief, COMENTARIO).encode("utf-8"))
    return Resultado(destino=destino, brief=brief)
