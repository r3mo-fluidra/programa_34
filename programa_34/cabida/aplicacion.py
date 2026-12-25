"""Caso de uso de la cabida sobre un almacén: leer el 01, el 02, el 03, el 04, la normativa y el perfil, y escribir
cabida.yaml. No toca el disco ni el reloj: todo pasa por el `Almacen` y `generado` llega desde afuera."""
from __future__ import annotations

from dataclasses import dataclass

from programa_34.cabida.cabida import calcular_cabida
from programa_34.comun.almacen import Almacen, normalizar, unir
from programa_34.comun.catalogo import NOMBRE as NOMBRE_CATALOGO
from programa_34.comun.envolvente import NOMBRE as NOMBRE_ENVOLVENTE
from programa_34.comun.meta import entradas_desde
from programa_34.comun.normativa import ruta_normativa
from programa_34.comun.perfil import leer_archivos, perfil_de, ruta_perfil
from programa_34.comun.sitio import NOMBRE as NOMBRE_SITIO
from programa_34.comun.yaml_io import cargar, volcar

SALIDA = "cabida.yaml"
DEL_PROYECTO = {"sitio": NOMBRE_SITIO, "envolvente": NOMBRE_ENVOLVENTE, "programa": "03_programa.yaml",
                "variantes": "04_variantes.yaml"}
DEL_PERFIL = {"catalogo": NOMBRE_CATALOGO, "distribucion": "distribucion.yaml", "aberturas": "aberturas.yaml",
              "datos_cabida": "cabida.yaml"}
COMENTARIO = ("Salida de la cabida (cabida@1): qué casas caben en el lote, sin dibujar plantas. No se edita a mano:\n"
              "volver a correr python -m programa_34.cabida <proyecto> después de los módulos 1 a 4.")


@dataclass(frozen=True)
class Resultado:
    destino: str
    cabida: dict


def ejecutar(almacen: Almacen, proyecto: str, generado: str) -> Resultado:
    """Genera `<proyecto>/cabida.yaml`. Lanza ErrorValidacion con todas las fallas."""
    proyecto = normalizar(proyecto)
    rutas = {k: unir(proyecto, n) for k, n in DEL_PROYECTO.items()}
    crudos = leer_archivos(almacen, rutas, "que exista (correr antes los módulos 1 a 4)")
    datos = {k: cargar(crudos[k], rutas[k]) for k in rutas}
    rutas["normativa"] = ruta_normativa(datos["sitio"], rutas["sitio"])
    perfil = perfil_de(datos["variantes"], rutas["variantes"])
    otras = {"normativa": rutas["normativa"], **{k: ruta_perfil(perfil, n) for k, n in DEL_PERFIL.items()}}
    rutas.update(otras)
    crudos.update(leer_archivos(almacen, otras, "que exista (datos/)"))
    datos.update({k: cargar(crudos[k], rutas[k]) for k in otras})
    cabida = calcular_cabida(datos, rutas, generado, entradas_desde(rutas, crudos))
    destino = unir(proyecto, SALIDA)
    almacen.escribir(destino, volcar(cabida, COMENTARIO).encode("utf-8"))
    return Resultado(destino=destino, cabida=cabida)
