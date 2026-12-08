"""Regresión byte a byte del módulo 3 con 26 variantes de brief, envolvente y catálogo.

Uso (desde la raíz del repo):
    PYTHONPATH=. python tests/m3_programa/regresion_variantes.py /tmp/antes   # antes del cambio
    PYTHONPATH=. python tests/m3_programa/regresion_variantes.py /tmp/despues # después
    diff -r /tmp/antes /tmp/despues

No es una prueba de pytest (no empieza con test_): sirve para refactorizar sin cambiar la salida.
"""
import copy
import sys
import time
from pathlib import Path

from programa_34.comun.yaml_io import cargar
from programa_34.comun.errores import ErrorValidacion
from programa_34.m3_programa.motor import generar_programa
from programa_34.m3_programa.salida import a_yaml

RAIZ = Path(".").resolve()
P = RAIZ / "proyectos" / "ejemplo"
B = cargar((P / "00_brief.yaml").read_bytes())
E = cargar((P / "02_envolvente.yaml").read_bytes())
C = cargar((RAIZ / "datos/perfiles/california/catalogo_espacios.yaml").read_bytes())
F = cargar((RAIZ / "datos/perfiles/california/factores.yaml").read_bytes())
ENT = {k: {"archivo": k, "sha256_12": "0" * 12} for k in ("brief", "envolvente", "catalogo", "factores")}


def var(nombre, fb=None, fe=None, fc=None):
    b, e, c = copy.deepcopy(B), copy.deepcopy(E), copy.deepcopy(C)
    if fb: fb(b["briefs"][0])
    if fe: fe(e)
    if fc: fc(c)
    return nombre, b, e, c


def campos(**kw):
    return lambda br: br["campos"].update(kw)


def todos(br):
    br["campos"].update(hijos=4, teletrabajo=1, visitas=1, mayores=1)


VARIANTES = [
    var("base"),
    var("sin_autos", campos(vehiculos=0)),
    var("tres_autos", campos(vehiculos=3)),
    var("cuatro_hijos", campos(hijos=4)),
    var("sin_hijos", campos(hijos=0)),
    var("todos_campos", todos),
    var("tope_150", lambda br: br.update(tope_construida_m2=150)),
    var("tope_250", lambda br: br.update(tope_construida_m2=250)),
    var("tope_90", lambda br: br.update(tope_construida_m2=90)),
    var("forzar_loft_estudio", lambda br: br.update(forzar=["loft", "estudio"])),
    var("excluir_dorm_principal", lambda br: br.update(excluir=["dorm_principal"])),
    var("excluir_cocina", lambda br: br.update(excluir=["cocina", "closet_abrigos"])),
    var("ancho_3_2", fe=lambda e: e.update(ancho_util_m=3.2)),
    var("ancho_3_0", fe=lambda e: e.update(ancho_util_m=3.0)),
    var("no_edificable", fe=lambda e: e.update(edificable=False, motivo="prueba")),
    var("huella_chica", fe=lambda e: e.update(huella_max_m2=90.0)),
    var("huella_muy_chica", fe=lambda e: e.update(huella_max_m2=60.0)),
    var("far_chico", fe=lambda e: e.update(area_construible_m2=120.0)),
    var("reglas_invertidas", fe=lambda e: e.update(reglas_computo={"parqueadero_cuenta_ic": True, "escalera_cuenta_ic": False})),
    var("sin_poligonos", fe=lambda e: (e.pop("poligonos_por_piso_m"), e.pop("poligono_edificable_m"))),
    var("piso2_chico", fe=lambda e: e["poligonos_por_piso_m"].update({2: [[0, 0], [8, 0], [8, 8], [0, 8]]})),
    var("haz_1", todos, fc=lambda c: c["parametros"].update(max_opcionales_completa=0, ancho_haz=1)),
    var("haz_3", todos, fc=lambda c: c["parametros"].update(max_opcionales_completa=0, ancho_haz=3)),
    var("haz_5_huella", todos, fe=lambda e: e.update(huella_max_m2=110.0),
        fc=lambda c: c["parametros"].update(max_opcionales_completa=0, ancho_haz=5)),
    var("completa_todos_huella", todos, fe=lambda e: e.update(huella_max_m2=110.0)),
    var("peso_afinidad_alto", todos, fe=lambda e: e.update(huella_max_m2=120.0),
        fc=lambda c: c["parametros"].update(peso_afinidad=5.0)),
]


def main(destino):
    d = Path(destino)
    d.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    for nombre, b, e, c in VARIANTES:
        try:
            texto = a_yaml(generar_programa(b, e, c, copy.deepcopy(F), "2026-01-01T00:00:00Z", ENT))
        except ErrorValidacion as ex:
            texto = f"ERROR\n{ex}\n"
        (d / f"{nombre}.yaml").write_text(texto, encoding="utf-8")
    print(f"{len(VARIANTES)} variantes en {time.perf_counter() - t0:.2f} s")


if __name__ == "__main__":
    main(sys.argv[1])
