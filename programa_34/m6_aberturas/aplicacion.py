"""Caso de uso del módulo 6 sobre un almacén: leer el 05, el 02, el 01 y los datos de aberturas; escribir el 06.

No toca el disco ni el reloj. Vigencia en cadena: el 05 debe haberse hecho con el 02 actual y el 02 con el 01 actual
(si no, código 2, o advertencia con `aceptar_desactualizado`).
"""
from __future__ import annotations

from dataclasses import dataclass, field

from programa_34.comun.almacen import Almacen, normalizar, unir
from programa_34.comun.envolvente import NOMBRE as ENVOLVENTE
from programa_34.comun.envolvente import validar_envolvente
from programa_34.comun.errores import ErrorValidacion
from programa_34.comun.meta import entradas_desde, fallas_de_vigencia
from programa_34.comun.perfil import leer_archivos, perfil_de, ruta_perfil
from programa_34.comun.yaml_io import cargar, volcar
from programa_34.m1_sitio.aplicacion import SALIDA as SITIO
from programa_34.m6_aberturas.aberturas import ubicar_aberturas

SALIDA = "06_aberturas.yaml"
PLANTAS = "05_plantas.yaml"
DATOS = "aberturas.yaml"
COMENTARIO = ("Salida del módulo 6 (aberturas@1). No se edita a mano: editar el 05 (módulo 5) o\n"
              "datos/perfiles/<perfil>/aberturas.yaml y volver a correr el módulo 6.")


@dataclass(frozen=True)
class Resultado:
    destino: str
    aberturas: dict
    advertencias: list = field(default_factory=list)


def ejecutar(almacen: Almacen, proyecto: str, generado: str, aceptar_desactualizado: bool = False) -> Resultado:
    """Genera `<proyecto>/06_aberturas.yaml`. Lanza ErrorValidacion con todas las fallas."""
    proyecto = normalizar(proyecto)
    rutas = {"plantas": unir(proyecto, PLANTAS), "envolvente": unir(proyecto, ENVOLVENTE),
             "sitio": unir(proyecto, SITIO)}
    crudos = leer_archivos(almacen, rutas, "que exista (lo generan los módulos 1, 2 y 5)")
    datos = {k: cargar(v, rutas[k]) for k, v in crudos.items()}
    perfil = perfil_de(datos["plantas"], rutas["plantas"])
    rutas["aberturas"] = ruta_perfil(perfil, DATOS)
    crudos.update(leer_archivos(almacen, {"aberturas": rutas["aberturas"]}, f"que exista para el perfil '{perfil}'"))
    datos["aberturas"] = cargar(crudos["aberturas"], rutas["aberturas"])
    fallas = validar_envolvente(datos["envolvente"], rutas["envolvente"])
    if fallas:
        raise ErrorValidacion(fallas)
    entradas = entradas_desde(rutas, crudos)
    vigencia = fallas_de_vigencia((datos["plantas"] or {}).get("meta"), {"envolvente": entradas["envolvente"]},
                                  rutas["plantas"])
    vigencia += fallas_de_vigencia(datos["envolvente"].get("meta"), {"sitio": entradas["sitio"]}, rutas["envolvente"])
    if vigencia and not aceptar_desactualizado:
        raise ErrorValidacion(vigencia)
    salida = ubicar_aberturas(datos["plantas"], datos["sitio"], datos["envolvente"], datos["aberturas"], generado,
                              {k: entradas[k] for k in ("plantas", "envolvente", "sitio", "aberturas")}, rutas)
    advertencias = [f"desactualizado: {f}" for f in vigencia]
    salida["advertencias"] = advertencias + salida["advertencias"]
    destino = unir(proyecto, SALIDA)
    almacen.escribir(destino, volcar(salida, COMENTARIO).encode("utf-8"))
    return Resultado(destino=destino, aberturas=salida, advertencias=salida["advertencias"])
