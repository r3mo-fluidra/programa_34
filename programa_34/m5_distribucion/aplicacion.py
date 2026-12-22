"""Caso de uso del módulo 5 sobre un almacén: leer entradas, distribuir y escribir 05_plantas.yaml.

No toca el disco ni el reloj por sí mismo: todo pasa por el `Almacen` que recibe y `generado` llega desde afuera.
"""
from __future__ import annotations

from dataclasses import dataclass

from programa_34.comun.almacen import Almacen, normalizar, unir
from programa_34.comun.catalogo import NOMBRE as NOMBRE_CATALOGO
from programa_34.comun.envolvente import NOMBRE as NOMBRE_ENVOLVENTE
from programa_34.comun.meta import entradas_desde
from programa_34.comun.perfil import leer_archivos, perfil_de, ruta_perfil
from programa_34.comun.yaml_io import cargar
from programa_34.m5_distribucion.motor import generar_plantas
from programa_34.m5_distribucion.salida import a_yaml

ENTRADA = "04_variantes.yaml"
PROGRAMA = "03_programa.yaml"         # solo por su hash (vigencia del 04)
SALIDA = "05_plantas.yaml"
# aberturas.yaml: el m5 usa sus criterios de acceso (paso mínimo, satélites, baño de dormitorio), los mismos del m6
ENTRADAS_PERFIL = {"catalogo": NOMBRE_CATALOGO, "distribucion": "distribucion.yaml", "aberturas": "aberturas.yaml"}


@dataclass(frozen=True)
class Resultado:
    destino: str
    plantas: dict

    @property
    def advertencias(self) -> list:
        return self.plantas["advertencias"]


def ejecutar(almacen: Almacen, proyecto: str, generado: str, aceptar_desactualizado: bool = False) -> Resultado:
    """Genera `<proyecto>/05_plantas.yaml`. Lanza ErrorValidacion con todas las fallas."""
    proyecto = normalizar(proyecto)
    rutas = {"variantes": unir(proyecto, ENTRADA), "programa": unir(proyecto, PROGRAMA),
             "envolvente": unir(proyecto, NOMBRE_ENVOLVENTE)}
    crudos = leer_archivos(almacen, rutas, "que exista (correr antes los módulos 2, 3 y 4)")
    datos = {k: cargar(crudos[k], rutas[k]) for k in ("variantes", "envolvente")}
    perfil = perfil_de(datos["variantes"], rutas["variantes"])
    del_perfil = {k: ruta_perfil(perfil, nombre) for k, nombre in ENTRADAS_PERFIL.items()}
    rutas.update(del_perfil)
    crudos.update(leer_archivos(almacen, del_perfil, f"que exista para el perfil '{perfil}'"))
    datos.update({k: cargar(crudos[k], rutas[k]) for k in del_perfil})
    plantas = generar_plantas(datos, rutas, generado, entradas_desde(rutas, crudos), aceptar_desactualizado)
    destino = unir(proyecto, SALIDA)
    almacen.escribir(destino, a_yaml(plantas).encode("utf-8"))
    return Resultado(destino=destino, plantas=plantas)
