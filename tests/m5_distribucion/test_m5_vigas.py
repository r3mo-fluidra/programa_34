"""Vigas declaradas del piso alto (rediseño R2): tramos, dinteles, extremos, tope y cupo con el garaje."""
from programa_34.m5_distribucion.vigas import _tramos, clasificar

G = 0.6


def _v(i, j0, j1):
    """Bordes verticales sobre la línea x = i, de la celda j0 a la j1 (sin incluir)."""
    return [(i, j, "v") for j in range(j0, j1)]


def _clasificar(bordes, muros_abajo, duenio=None, garajes=()):
    return clasificar(bordes, set(muros_abajo), duenio or {}, set(garajes), 2, 0.0, 0.0, G, 6.6, 2.4)


def test_tramos_seguidos_sobre_la_misma_linea():
    assert _tramos(_v(3, 0, 4) + _v(3, 6, 8) + [(0, 5, "h"), (1, 5, "h")]) == [
        ("h", 5, 0, 2), ("v", 3, 0, 4), ("v", 3, 6, 8)]


def test_dintel_hasta_2_4_m():
    c = _clasificar(_v(3, 0, 4), [])          # 2,4 m: dintel aunque los extremos no apoyen
    assert [t["largo_m"] for t in c["dinteles"]] == [2.4] and c["vigas"] == [] and c["sin_apoyo"] == []


def test_viga_con_extremos_apoyados():
    abajo = [(3, -1, "v"), (3, 6, "v")]       # muro de abajo que sigue la línea antes y después del tramo
    c = _clasificar(_v(3, 0, 6), abajo)
    assert [(v["largo_m"], v["tramo_m"], v["garaje"]) for v in c["vigas"]] == [(3.6, [1.8, 0.0, 1.8, 3.6], False)]
    sin = _clasificar(_v(3, 0, 6), abajo[:1])  # un extremo en el aire
    assert sin["vigas"] == [] and sin["sin_apoyo"][0]["motivo"] == "extremos"


def test_tope_de_6_6_m():
    c = _clasificar(_v(3, 0, 12), [(3, -1, "v"), (3, 12, "v")])   # 7,2 m
    assert c["vigas"] == [] and c["sin_apoyo"][0]["motivo"] == "largo"


def test_una_viga_por_piso_o_dos_si_una_es_del_garaje():
    abajo = [(x, j, "v") for x in (3, 10) for j in (-1, 6, 7, 14)]
    bordes = _v(3, 0, 6) + _v(3, 8, 14) + _v(10, 0, 6)
    c = _clasificar(bordes, abajo)
    assert len(c["vigas"]) == 1 and sorted(t["motivo"] for t in c["sin_apoyo"]) == ["cupo", "cupo"]
    garaje = {(9, j): "garaje" for j in range(6)}                 # el tramo x = 10 va sobre la luz del garaje
    c = _clasificar(bordes, abajo, garaje, {"garaje"})
    assert len(c["vigas"]) == 2 and any(v["garaje"] for v in c["vigas"]) and len(c["sin_apoyo"]) == 1
