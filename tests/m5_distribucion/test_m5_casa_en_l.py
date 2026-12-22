"""Casa en L (vacíos de arriba abajo, funciones puras) y `apoyo_carga_pct` (decisión (e) del 2026-12-09)."""
import copy
from types import SimpleNamespace

from programa_34.m5_distribucion import metricas_estructura
from programa_34.m5_distribucion.casa_en_l import recorte_pasillo, vacios_del_piso

G = 0.6
# huella de 10 × 12 celdas; pasillo en x = 4 (2 celdas); franja izquierda con un dormitorio y un final vacío de 4 × 4
PASILLO = (4, 0, 2, 12)
FINAL = (0, 8, 4, 4)
RECTS = {"dorm_1": (0, 0, 4, 8), "bano_1": (6, 0, 4, 3), "dorm_2": (6, 3, 4, 9)}


def test_recorte_pasillo_hasta_la_ultima_puerta_de_la_otra_franja():
    """dorm_2 (de la otra franja) llega al fondo pero ya tiene su puerta (y 3..5) debajo del vacío: el pasillo se
    corta a la altura del vacío (nunca más abajo)."""
    circ = [PASILLO, FINAL]
    pasillo, acortado, tramo = recorte_pasillo(FINAL, circ, RECTS, 12, 4, 2, 2, set())
    assert (pasillo, acortado, tramo) == (PASILLO, (4, 0, 2, 8), (4, 8, 2, 4))
    assert circ == [PASILLO, FINAL]                     # no muta


def test_recorte_pasillo_respeta_todo_el_lado_de_la_escalera():
    rects = {**RECTS, "escalera_1_p1": (6, 3, 4, 6)}
    del rects["dorm_2"]
    *_, tramo = recorte_pasillo(FINAL, [PASILLO, FINAL], rects, 12, 4, 2, 2, {"escalera_1_p1"})
    assert tramo == (4, 9, 2, 3)


def test_sin_recorte_si_el_tramo_es_corto():
    rects = {**RECTS, "dorm_2": (6, 3, 4, 8), "closet_1": (6, 11, 4, 1)}
    assert recorte_pasillo(FINAL, [PASILLO, FINAL], rects, 12, 4, 2, 2, set()) is None   # queda 1 < 3 celdas


def test_vacios_del_piso_sin_mutar_y_sin_voladizo():
    circ = [PASILLO, FINAL]
    vacios, quedan = vacios_del_piso(circ, RECTS, (0, 10), 12, 4, 2, G, 0.9, set())
    assert vacios == [FINAL, (4, 8, 2, 4)] and quedan == [(4, 0, 2, 8)]
    assert circ == [PASILLO, FINAL]
    # el piso de arriba construye sobre el tramo de pasillo recortado: nada es vacío y la circulación queda igual
    vacios, quedan = vacios_del_piso(circ, RECTS, (0, 10), 12, 4, 2, G, 0.9, set(), arriba=[(4, 10, 2, 2)])
    assert vacios == [] and quedan == circ and quedan is not circ


def _planta(ancho_alto: float, pasillo_bajo: bool = True) -> dict:
    """Dos pisos de 6 × 6 m con pasillo de 1,2 m en x = 2,4; arriba, la franja derecha pierde `6 - ancho_alto` m."""
    def piso(ancho, con_pasillo):
        recintos = [{"id": "a", "rect_m": [0, 0, 2.4, 6]}, {"id": "b", "rect_m": [3.6, 0, ancho - 3.6, 6]}]
        circ = [[2.4, 0, 1.2, 6]]
        if not con_pasillo:
            recintos = [{"id": "a", "rect_m": [0, 0, ancho, 6]}]
            circ = []
        return {"huella_m": [0, 0, ancho, 6], "recintos": recintos, "circulacion": {"rects_m": circ},
                "sobrante": {"rects_m": []}}
    return {"pisos": {1: piso(6.0, pasillo_bajo), 2: piso(ancho_alto, True)}}


def _medir(planta):
    ctx = SimpleNamespace(config=SimpleNamespace(grilla_m=G, ancho_pasillo_m=1.2, viga_max_m=6.6, dintel_max_m=2.4),
                          espacios={})
    return metricas_estructura.medir(planta, ctx, [])


def test_apoyo_carga_pct():
    assert _medir(_planta(6.0))["apoyo_carga_pct"] == 100.0
    # arriba 1,2 m menos: el muro exterior derecho (6 m) cae dentro de `b`, sin muro debajo
    m = _medir(_planta(4.8))
    total = 2 * 4.8 + 2 * 6 + 2 * 6                       # perímetro de arriba + los dos muros del pasillo
    assert abs(m["apoyo_carga_pct"] - round(100 * (total - 6) / total, 1)) < 1e-9
    # abajo sin pasillo (un solo recinto): los dos muros del pasillo de arriba quedan sin apoyo
    sin = _medir(_planta(6.0, pasillo_bajo=False))
    assert abs(sin["apoyo_carga_pct"] - round(100 * 24 / 36, 1)) < 1e-9
    assert copy.deepcopy(_medir(_planta(6.0)))["apoyo_muros_altos_pct"] == 100.0
