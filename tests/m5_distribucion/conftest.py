"""Fixtures del módulo 5: el ejemplo en un almacén en memoria y una corrida completa compartida por la sesión."""
from pathlib import Path

import pytest

from programa_34.comun.almacen import AlmacenMemoria
from programa_34.comun.yaml_io import cargar
from programa_34.m5_distribucion import aplicacion
from programa_34.comun.acceso import reglas_acceso
from programa_34.m5_distribucion.modelos import con_acceso, con_catalogo, config_desde_dict, contexto_desde_variante
from programa_34.m5_distribucion.validacion import poligonos_por_piso

RAIZ = Path(__file__).resolve().parents[2]
PROYECTO = "proyectos/ejemplo"
GENERADO = "2026-12-22T00:00:00Z"   # el de los 03, 04 y 05 del ejemplo (regenerados el 2026-12-22)
ARCHIVOS = {
    "variantes": f"{PROYECTO}/04_variantes.yaml",
    "programa": f"{PROYECTO}/03_programa.yaml",
    "envolvente": f"{PROYECTO}/02_envolvente.yaml",
    "catalogo": "datos/perfiles/california/catalogo_espacios.yaml",
    "distribucion": "datos/perfiles/california/distribucion.yaml",
    "aberturas": "datos/perfiles/california/aberturas.yaml",
}


def leer(nombre: str):
    return cargar((RAIZ / ARCHIVOS[nombre]).read_bytes())


def almacen_ejemplo() -> AlmacenMemoria:
    return AlmacenMemoria({r: (RAIZ / r).read_bytes() for r in ARCHIVOS.values()})


@pytest.fixture(scope="session")
def corrida():
    """Una corrida completa del módulo 5 sobre el ejemplo (unos 6 s): (almacén, resultado)."""
    almacen = almacen_ejemplo()
    return almacen, aplicacion.ejecutar(almacen, PROYECTO, GENERADO)


@pytest.fixture(scope="session")
def ejemplo():
    """Lo que necesitan las reglas: config, variantes por id, polígonos y la envolvente."""
    catalogo = leer("catalogo")
    acceso, _ = reglas_acceso(leer("aberturas"), "a")
    config = con_acceso(con_catalogo(config_desde_dict(leer("distribucion")), catalogo), acceso)
    variantes = {v["id"]: v for v in leer("variantes")["variantes"]}
    env = leer("envolvente")
    poligonos, _ = poligonos_por_piso(env, {1, 2}, "02")
    return {"config": config, "variantes": variantes, "poligonos": poligonos, "envolvente": env,
            "contexto": lambda vid: contexto_desde_variante(variantes[vid], config)}
