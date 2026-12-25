"""Cabida (E2, usuario 2026-12-25): qué casas caben en el lote, sin dibujar plantas. El ejemplo no se toca; el lote
estrecho se arma en una copia con los módulos 0 a 4."""
import importlib
import shutil
import sys
import time
from pathlib import Path

import pytest

from programa_34.cabida import aplicacion
from programa_34.cabida.cabida import _programa
from programa_34.comun.almacen import AlmacenLocal
from programa_34.comun.yaml_io import cargar

RAIZ = Path(__file__).resolve().parents[2]
GENERADO = "2026-12-25T00:00:00Z"
MODULOS = ["m0_brief", "m1_sitio", "m2_envolvente", "m3_programa", "m4_variantes"]


@pytest.fixture(scope="module")
def ejemplo() -> dict:
    t = time.perf_counter()
    c = aplicacion.ejecutar(_SoloLectura(RAIZ), "proyectos/ejemplo", GENERADO).cabida
    c["_segundos"] = time.perf_counter() - t
    return c


class _SoloLectura(AlmacenLocal):
    """El almacén del repo sin escribir: el cabida.yaml del ejemplo no se toca en las pruebas."""

    def escribir(self, ruta, datos):
        self.escrito = (ruta, datos)


def _variante(c: dict, vid: str) -> dict:
    return next(v for v in c["variantes"] if v["id"] == vid)


def _tipo(c: dict, vid: str, nombre: str) -> dict:
    return next(t for t in _variante(c, vid)["tipologias"] if t["nombre"] == nombre)


def test_ejemplo_huella_y_programas(ejemplo):
    h = ejemplo["huella_partida"]
    assert (h["tipo_lote"], h["frente_edificable_m"], h["fondo_edificable_m"]) == ("medianera", 12.8, 21.95)
    assert all(p["cabe"] for p in ejemplo["programas"])
    assert ejemplo["sin_solucion"] is None
    assert len(ejemplo["variantes"]) == 36


def test_ejemplo_fondo_l_porche_cabe_en_el_p2_min_v1_desde_10_8(ejemplo):
    t = _tipo(ejemplo, "familia_tipo-p2-min-v1", "fondo_l_porche")
    assert t["cabe"] and t["ancho_min_m"] == 10.8 and t["ancho_max_m"] == 12.6   # el m5 la dibuja con 10,8 m


def test_ejemplo_principal_abajo_solo_admite_alas_al_fondo(ejemplo):
    for vid in ("familia_tipo-p2-min-v4", "familia_tipo-p2-min-v5", "familia_tipo-p2-opt-v4", "familia_tipo-p2-opt-v5"):
        caben = {t["nombre"] for t in _variante(ejemplo, vid)["tipologias"] if t["cabe"]}
        assert caben == {"ala_fondo", "ala_fondo_escalonada"}, vid


def test_ejemplo_lo_que_no_cabe_lleva_su_motivo(ejemplo):
    t = _tipo(ejemplo, "familia_tipo-p2-min-v1", "lateral_l")
    assert not t["cabe"] and t["motivo"].startswith("ancho mínimo ") and "> frente 12,6 m" in t["motivo"]
    for v in ejemplo["variantes"]:
        for t in v["tipologias"]:
            assert t["cabe"] == (t["motivo"] is None)


def test_ejemplo_es_rapida(ejemplo):
    assert ejemplo["_segundos"] < 2.0   # 36 variantes; el m5 tarda minutos en las mismas


def test_ejemplo_no_escribe_en_el_repo_y_la_salida_carga():
    a = _SoloLectura(RAIZ)
    aplicacion.ejecutar(a, "proyectos/ejemplo", GENERADO)
    ruta, datos = a.escrito
    assert ruta == "proyectos/ejemplo/cabida.yaml"
    assert cargar(datos, ruta)["meta"]["esquema"] == "cabida@1"


def test_programa_no_viable_y_garaje_que_no_entra():
    env = {"pisos_max": 2, "huella_max_m2": 200.0}
    p = {"viable": False, "motivo": "no alcanza", "pisos": 2, "plantas": {}}
    assert _programa(p, env, 12.0, 20.0, 6.0) == ["el 03 lo marca no viable: no alcanza"]
    p = {"viable": True, "pisos": 3, "plantas": {1: {"util_m2": 150, "no_util_m2": 60}},
         "espacios": [{"tipo": "garaje"}]}
    motivos = _programa(p, env, 5.0, 20.0, 6.1)
    assert len(motivos) == 4   # pisos, huella máxima, frente × fondo y garaje


@pytest.fixture(scope="module")
def estrecho(tmp_path_factory) -> dict:
    """El ejemplo en un lote de 10 × 30 m (frente edificable 7,56 m): los módulos 0 a 4 y la cabida."""
    raiz = tmp_path_factory.mktemp("estrecho")
    shutil.copytree(RAIZ / "datos", raiz / "datos")
    proyecto = raiz / "proyectos" / "estrecho"
    shutil.copytree(RAIZ / "proyectos" / "ejemplo" / "insumos", proyecto / "insumos")
    lote = proyecto / "insumos" / "lote.yaml"
    lote.write_text(lote.read_text().replace("[[0, 0], [15.24, 0], [15.24, 30.48], [0, 30.48]]",
                                             "[[0, 0], [10, 0], [10, 30], [0, 30]]"))
    for m in MODULOS:
        cli = importlib.import_module(f"programa_34.{m}.__main__")
        assert cli.main([str(proyecto), "--raiz", str(raiz), "--generado", GENERADO]) == 0, m
    return aplicacion.ejecutar(AlmacenLocal(raiz), "proyectos/estrecho", GENERADO).cabida


def test_lote_estrecho_sin_solucion_con_el_frente_que_falta(estrecho):
    assert estrecho["huella_partida"]["frente_edificable_m"] == 7.56
    assert not any(t["cabe"] for v in estrecho["variantes"] for t in v["tipologias"])
    s = estrecho["sin_solucion"]
    assert s and s.startswith("ninguna"), s
    print(s, file=sys.stderr)
