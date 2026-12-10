"""Geometría de rectángulos y empaque en filas."""
from programa_34.m5_distribucion.empaque import empacar, repartir
from programa_34.m5_distribucion.geometria import bordes, dentro, muro, solape


def test_muro_solape_dentro():
    a, b = (0, 0, 2, 2), (2, 1, 2, 2)
    assert muro(a, b) == 1 and not solape(a, b)
    assert solape(a, (1, 1, 2, 2)) and muro(a, (5, 5, 1, 1)) == 0
    assert dentro((1, 1, 1, 1), a) and not dentro(b, a)
    assert bordes((0, 0, 1, 1), (0, 0, 4, 4)) == {"via", "izquierda"}


def test_repartir():
    assert repartir(10, [1, 1]) == [5, 5]
    assert sum(repartir(7, [3, 2, 2])) == 7
    assert repartir(1, [1, 1]) is None


def test_empacar_filas_exactas_y_escalera():
    cabe = lambda i, w, h: w >= 2 and h >= 2
    rects, circ, largo, ok = empacar(0, 4, [("a", 8), ("b", 12)], True, lambda i: 0, cabe,
                                     escalera=("e", 2, 2, 2))
    assert ok and rects["a"] == (0, 0, 4, 2) and rects["e"] == (2, 2, 2, 2)
    assert (0, 2, 2, 2) in circ and rects["b"] == (0, 4, 4, 3) and largo == 7


def test_absorber_por_tramos():
    """Una franja de 1 celda junto a dos recintos se parte: cada tramo va a su vecino si cabe; lo demás, sobrante."""
    from programa_34.m5_distribucion.empaque import absorber
    rects = {"cocina": (0, 0, 6, 6), "sala": (0, 6, 6, 8), "bano": (0, 14, 3, 2)}
    cabe = lambda i, w, h: i != "sala"                        # la sala no puede crecer
    quedan, sobrante = absorber(rects, [(6, 0, 1, 16), (0, 20, 4, 4)], 2, cabe)
    assert quedan == [(0, 20, 4, 4)]                           # lo ancho sigue siendo circulación
    assert rects["cocina"] == (0, 0, 7, 6) and rects["sala"] == (0, 6, 6, 8)
    assert sobrante == [(6, 6, 1, 10)]                         # junto a la sala y al lado del baño (no comparte lado entero)


def test_absorber_no_toca_los_fijos():
    from programa_34.m5_distribucion.empaque import absorber
    rects = {"bano": (0, 0, 3, 2)}
    _, sobrante = absorber(rects, [(3, 0, 1, 2)], 2, lambda i, w, h: True, fijos={"bano"})
    assert rects["bano"] == (0, 0, 3, 2) and sobrante == [(3, 0, 1, 2)]
