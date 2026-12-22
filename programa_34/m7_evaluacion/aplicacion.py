"""Caso de uso del módulo 7 sobre un almacén: leer las salidas 00 a 06 y los datos, escribir 07_evaluacion.yaml.

No toca el disco ni el reloj. Vigencia en cadena: 06 ← 05 y 02, 05 ← 04, 04 ← 03, 03 ← 00 (si algo cambió después,
código 2, o advertencia con `aceptar_desactualizado`). No escribe en datos/: los factores van como propuesta.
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
from programa_34.m7_evaluacion.evaluacion import evaluar

SALIDA = "07_evaluacion.yaml"
PROYECTO = {"aberturas": "06_aberturas.yaml", "plantas": "05_plantas.yaml", "variantes": "04_variantes.yaml",
            "programa": "03_programa.yaml", "envolvente": ENVOLVENTE, "brief": "00_brief.yaml"}
PERFIL = {"pesos": "pesos_evaluacion.yaml", "factores": "factores.yaml"}
# (archivo cuyo meta registra, nombre de la entrada registrada)
VIGENCIA = (("aberturas", "plantas"), ("aberturas", "envolvente"), ("plantas", "variantes"),
            ("variantes", "programa"), ("programa", "brief"))
COMENTARIO = ("Salida del módulo 7 (evaluacion@1). No se edita a mano: se rehace corriendo el módulo 7.\n"
              "factores_propuestos no se aplica solo: copiarlo a datos/perfiles/<perfil>/factores.yaml si se acepta.")


@dataclass(frozen=True)
class Resultado:
    destino: str
    evaluacion: dict
    advertencias: list = field(default_factory=list)


def ejecutar(almacen: Almacen, proyecto: str, generado: str, aceptar_desactualizado: bool = False) -> Resultado:
    """Genera `<proyecto>/07_evaluacion.yaml`. Lanza ErrorValidacion con todas las fallas."""
    proyecto = normalizar(proyecto)
    rutas = {k: unir(proyecto, v) for k, v in PROYECTO.items()}
    crudos = leer_archivos(almacen, rutas, "que exista (lo generan los módulos 0 a 6)")
    datos = {k: cargar(v, rutas[k]) for k, v in crudos.items()}
    perfil = perfil_de(datos["plantas"], rutas["plantas"])
    del_perfil = {k: ruta_perfil(perfil, v) for k, v in PERFIL.items()}
    rutas.update(del_perfil)
    crudos.update(leer_archivos(almacen, del_perfil, f"que exista para el perfil '{perfil}'"))
    datos.update({k: cargar(crudos[k], rutas[k]) for k in del_perfil})
    fallas = validar_envolvente(datos["envolvente"], rutas["envolvente"])
    if fallas:
        raise ErrorValidacion(fallas)
    entradas = entradas_desde(rutas, crudos)
    vigencia = []
    for archivo, nombre in VIGENCIA:
        meta = datos[archivo].get("meta") if isinstance(datos[archivo], dict) else None
        vigencia += fallas_de_vigencia(meta, {nombre: entradas[nombre]}, rutas[archivo])
    if vigencia and not aceptar_desactualizado:
        raise ErrorValidacion(vigencia)
    salida = evaluar(datos, generado, {k: entradas[k] for k in ("aberturas", "plantas", "variantes", "programa",
                                                                 "envolvente", "brief", "pesos", "factores")}, rutas)
    advertencias = [f"desactualizado: {f}" for f in vigencia]
    if advertencias:
        salida["advertencias"] = advertencias
    destino = unir(proyecto, SALIDA)
    almacen.escribir(destino, volcar(salida, COMENTARIO).encode("utf-8"))
    return Resultado(destino=destino, evaluacion=salida, advertencias=advertencias)
