"""Caso de uso del módulo 4 sobre un almacén: leer entradas, generar y escribir 04_variantes.yaml.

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
from programa_34.m4_variantes.motor import generar_variantes
from programa_34.m4_variantes.salida import a_yaml

ENTRADA = "03_programa.yaml"
ENVOLVENTE = NOMBRE_ENVOLVENTE      # la misma que usó el módulo 3: su ancho útil limita la implantación
SALIDA = "04_variantes.yaml"
ENTRADAS_PERFIL = {"catalogo": NOMBRE_CATALOGO, "alternativas": "alternativas.yaml"}


@dataclass(frozen=True)
class Resultado:
    destino: str        # ruta escrita en el almacén
    variantes: dict     # contenido de 04_variantes.yaml

    @property
    def advertencias(self) -> list:
        """Avisos de la corrida (también quedan en el 04): para el log del CLI o del handler."""
        return self.variantes["advertencias"]


def ejecutar(almacen: Almacen, proyecto: str, generado: str, aceptar_desactualizado: bool = False) -> Resultado:
    """Genera `<proyecto>/04_variantes.yaml`. Lanza ErrorValidacion con todas las fallas.

    `aceptar_desactualizado`: generar aunque el 03 se haya hecho con otro catálogo (queda como advertencia).
    """
    proyecto = normalizar(proyecto)
    rutas = {"programa": unir(proyecto, ENTRADA), "envolvente": unir(proyecto, ENVOLVENTE)}
    crudos = leer_archivos(almacen, rutas, "que exista (correr antes los módulos 2 y 3)")
    datos = {k: cargar(crudos[k], rutas[k]) for k in rutas}
    perfil = perfil_de(datos["programa"], rutas["programa"])
    del_perfil = {k: ruta_perfil(perfil, nombre) for k, nombre in ENTRADAS_PERFIL.items()}
    rutas.update(del_perfil)
    crudos.update(leer_archivos(almacen, del_perfil, f"que exista para el perfil '{perfil}'"))
    datos.update({k: cargar(crudos[k], rutas[k]) for k in del_perfil})
    variantes = generar_variantes(datos["programa"], datos["catalogo"], datos["alternativas"], generado,
                                  entradas_desde(rutas, crudos), aceptar_desactualizado=aceptar_desactualizado,
                                  envolvente=datos["envolvente"])
    destino = unir(proyecto, SALIDA)
    almacen.escribir(destino, a_yaml(variantes).encode("utf-8"))
    return Resultado(destino=destino, variantes=variantes)
