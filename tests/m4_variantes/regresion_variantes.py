"""Regresión byte a byte del módulo 4 con muchas entradas distintas.

Toma como 03_programa.yaml las salidas de las 26 variantes del módulo 3 (generadas en memoria) y las
combina con varios catálogos (n_max, redondeo, fusiones e intercambios distintos).

Uso (desde la raíz del repo):
    PYTHONPATH=. python tests/m4_variantes/regresion_variantes.py /tmp/antes    # antes del cambio
    PYTHONPATH=. python tests/m4_variantes/regresion_variantes.py /tmp/despues  # después
    diff -r /tmp/antes /tmp/despues

No es una prueba de pytest (no empieza con test_): sirve para refactorizar sin cambiar la salida.
Necesita el código del módulo 3 en el mismo árbol (para generar las entradas).
"""
import copy
import importlib.util
import sys
import time
from pathlib import Path

from programa_34.comun.errores import ErrorValidacion
from programa_34.comun.yaml_io import cargar
from programa_34.m3_programa.motor import generar_programa
from programa_34.m4_variantes.motor import generar_variantes
from programa_34.m4_variantes.salida import a_yaml

RAIZ = Path(".").resolve()
_spec = importlib.util.spec_from_file_location("reg_m3", RAIZ / "tests" / "m3_programa" / "regresion_variantes.py")
R3 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R3)

ALT = cargar((RAIZ / "datos/perfiles/california/alternativas.yaml").read_bytes())
ENT = {"programa": {"archivo": "programa", "sha256_12": "0" * 12},
       "catalogo": {"archivo": "catalogo", "sha256_12": "0" * 12},
       "alternativas": {"archivo": "alternativas", "sha256_12": "0" * 12}}


def _alt(**kw):
    def f(c):
        c["alternativas"].update(kw)
    return f


def _intercambio_extra(c):
    c["alternativas"]["intercambios"] = list(c["alternativas"]["intercambios"]) + [
        {"de": "closet_abrigos", "a": "closet_blancos"}, {"de": "despensa", "a": "closet_abrigos"}]


def _fusion_extra(c):
    c["alternativas"]["fusiones"] = list(c["alternativas"]["fusiones"]) + [
        {"id": "suite", "tipos": ["dorm_principal", "vestier"], "en": "suite", "zona": "privado",
         "lado_min_m": 3.4, "paso": "propio"},
        {"id": "cocina_comedor", "tipos": ["cocina", "comedor"], "en": "cocina_comedor", "zona": "social",
         "lado_min_m": 3.0, "paso": "atravesable"}]


CATALOGOS = {
    "cat_base": None,
    "cat_nmax2": _alt(n_max=2),
    "cat_nmax9": _alt(n_max=9),
    "cat_redondeo2": _alt(redondeo_area_hash_m2=2.0),
    "cat_sin_alt": _alt(fusiones=[], intercambios=[]),
    "cat_sin_impl": _alt(implantacion={}),
    "cat_mas_intercambios": _intercambio_extra,
    "cat_mas_fusiones": _fusion_extra,
    "cat_redondeo50": _alt(redondeo_area_hash_m2=50.0),
}
# Con el catálogo base se recorren las 26 entradas; con los demás, un subconjunto.
SUBCONJUNTO = ("base", "programas_repetidos", "todos_campos", "tres_autos", "forzar_loft_estudio", "piso2_chico", "haz_3")


def _programas():
    out = {}
    for nombre, b, e, c in R3.VARIANTES:
        try:
            out[nombre] = generar_programa(b, e, c, copy.deepcopy(R3.F), "2026-01-01T00:00:00Z", R3.ENT)
        except ErrorValidacion:
            pass
    # Programa repetido con otro id (y otro con menor puntaje): fuerza duplicados de programas.
    dup = copy.deepcopy(out["base"])
    for p in list(dup["programas"]):
        if p.get("viable"):
            q = copy.deepcopy(p)
            q["id"] = p["id"] + "-copia"
            q["puntaje"] = p["puntaje"] - 1
            dup["programas"].append(q)
    out["programas_repetidos"] = dup
    return out


def main(destino):
    d = Path(destino)
    d.mkdir(parents=True, exist_ok=True)
    programas = _programas()
    t0 = time.perf_counter()
    n = 0
    for cnombre, mod in CATALOGOS.items():
        cat = copy.deepcopy(R3.C)
        cfg = {"alternativas": copy.deepcopy(ALT)}      # los modificadores cambian cfg["alternativas"]
        if mod:
            mod(cfg)
        for pnombre, prog in programas.items():
            if cnombre != "cat_base" and pnombre not in SUBCONJUNTO:
                continue
            try:
                texto = a_yaml(generar_variantes(copy.deepcopy(prog), copy.deepcopy(cat), copy.deepcopy(cfg["alternativas"]),
                                                   "2026-01-01T00:00:00Z", ENT))
            except ErrorValidacion as ex:
                texto = f"ERROR\n{ex}\n"
            (d / f"{cnombre}__{pnombre}.yaml").write_text(texto, encoding="utf-8")
            n += 1
    print(f"{n} corridas del módulo 4 en {time.perf_counter() - t0:.2f} s")


if __name__ == "__main__":
    main(sys.argv[1])
