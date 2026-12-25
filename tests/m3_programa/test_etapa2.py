"""Capacidad, espacios, banda y forma (críticas 1, 2 y 3)."""
import pytest

from programa_34.m3_programa import banda, capacidad, espacios, forma
from tests.m3_programa.conftest import construir


def _banda(cat, br, pisos):
    sel = espacios.armar(cat, br, pisos)
    por_nivel = {}
    for nivel in ("min", "opt", "max"):
        tipos = dict(sel.nucleo)
        for t in espacios.elegibles(cat, sel, nivel):
            tipos[t] = sel.opcionales[t]
        por_nivel[nivel] = espacios.piezas(cat, br, tipos, nivel)
    return sel, banda.banda(por_nivel, pisos), por_nivel


def test_factor_util(factores, brief, envolvente, catalogo):
    _, _, _, fac = construir(brief, envolvente, catalogo, factores)
    assert capacidad.factor_util(fac, 1) == pytest.approx(0.82)
    assert capacidad.factor_util(fac, 2) == pytest.approx(0.795)


def test_capacidad_por_piso(brief, envolvente, catalogo, factores):
    _, _, env, fac = construir(brief, envolvente, catalogo, factores)
    # lote de San Diego (2026-12-23): 12,8 × 21,95 m (era 241.68)
    assert capacidad.area_poligono(env.poligonos_por_piso_m[1]) == pytest.approx(280.96, abs=0.01)
    assert capacidad.huella_piso_m2(env, 1) == pytest.approx(209.0)
    # 1 piso, nivel max: garaje de 48 m² en el piso 1
    assert capacidad.capacidad_util_m2(capacidad.huella_piso_m2(env, 1), 48.0, 0.82) == pytest.approx(132.02)
    assert capacidad.tope_util_lote_m2(env, 0.795, 48.0) == pytest.approx(278.7 * 0.795)


def test_banda_calculada(brief, envolvente, catalogo, factores):
    cat, br, _, _ = construir(brief, envolvente, catalogo, factores)
    _, b1, _ = _banda(cat, br, 1)
    _, b2, _ = _banda(cat, br, 2)
    # núcleo sin visitas (D12) con vestier (3 m² en min); medio_bano solo con 2 pisos
    # E2-D7: la despensa sale del núcleo (−1,5 m² en min); en opt entra la despensa y ya no la sala (umbral 7)
    assert b1["min"] == pytest.approx(93.2)
    assert b2["min"] == pytest.approx(112.2)  # vestier 4,0 (V2, 2026-12-24); escalera U 8,6 m² (2026-12-23, noche); era 105,0
    assert b1["opt"] == pytest.approx(124.8)
    assert b2["opt"] == pytest.approx(144.2)   # vestier 5,5 (V2); escalera U; era 137,0
    assert b2["max"] == pytest.approx(230.6)   # vestier 7,5 (V2, 2026-12-24); escalera U; era 223,9 y 230,1


def test_pisos_escalera_y_garaje(brief, envolvente, catalogo, factores):
    # el perfil ya no usa nucleo_desde_pisos: se prueba con un tipo sintético (copia del comedor)
    catalogo["espacios"]["comedor_formal"] = {**catalogo["espacios"]["comedor"], "nucleo_desde_pisos": 2}
    del catalogo["espacios"]["comedor_formal"]["nucleo"]
    # E2-D7: el perfil usa 20,5 m² por plaza en los tres niveles; para ver que el garaje toma el área de su nivel
    # se le dan áreas distintas
    catalogo["espacios"]["garaje"]["area_m2"] = [18.0, 20.0, 24.0]
    cat, br, _, _ = construir(brief, envolvente, catalogo, factores)
    sel1, _, niveles1 = _banda(cat, br, 1)
    sel2, _, _ = _banda(cat, br, 2)
    todas = [t for t, e in cat.espacios.items() if e.en_todas]
    assert todas and all(t not in sel1.nucleo and t not in sel1.opcionales for t in todas)
    assert all(t in sel2.nucleo for t in todas)
    # nucleo_desde_pisos por debajo de los pisos: queda como opcional
    desde2 = [t for t, e in cat.espacios.items() if e.nucleo_desde_pisos == 2 and e.existe_desde_pisos is None]
    assert desde2 == ["comedor_formal"] and all(t in sel1.opcionales and t in sel2.nucleo for t in desde2)
    # existe_desde_pisos: con 1 piso no existe; medio_bano (núcleo) entra con 2 pisos
    existe2 = [t for t, e in cat.espacios.items() if e.existe_desde_pisos == 2 and not e.en_todas]
    assert "medio_bano" in existe2
    assert all(t not in sel1.nucleo and t not in sel1.opcionales for t in existe2)
    assert all(t in sel2.nucleo or t in sel2.opcionales for t in existe2) and "medio_bano" in sel2.nucleo
    # el no útil (garaje) toma el área de su nivel con cantidad = vehiculos
    assert banda.no_util_m2(niveles1["min"]) == pytest.approx(36.0)
    assert banda.no_util_m2(niveles1["opt"]) == pytest.approx(40.0)
    assert banda.no_util_m2(niveles1["max"]) == pytest.approx(48.0)


def test_forzar_y_excluir(brief, envolvente, catalogo, factores):
    brief["briefs"][0]["forzar"] = ["estudio"]          # inactivo (teletrabajo 0): forzar gana
    brief["briefs"][0]["excluir"] = ["dorm_principal"]  # núcleo: advierte y arrastra a sus dependientes
    cat, br, _, _ = construir(brief, envolvente, catalogo, factores)
    sel = espacios.armar(cat, br, 2)
    assert "estudio" in sel.nucleo
    for t in ("dorm_principal", "bano_principal", "vestier"):
        assert t not in sel.nucleo and t not in sel.opcionales
    assert any(a.startswith("nucleo excluido: dorm_principal") for a in sel.advertencias)


def test_ancho(brief, envolvente, catalogo, factores):
    envolvente["ancho_util_m"] = 3.2
    cat, br, env, _ = construir(brief, envolvente, catalogo, factores)
    sel = espacios.armar(cat, br, 1)
    fuera = dict(forma.no_caben(cat, sel.nucleo, env.ancho_util_m))
    assert "sala_familiar" in fuera              # 3.4 m atravesable (con hijos es el estar del núcleo)
    assert fuera["dorm_principal"] == pytest.approx(3.4 + 0.91)     # propio: lado + pasillo
    assert "cocina" not in fuera                 # atravesable: 2.7 m cabe sin pasillo
    assert "bano" not in fuera                   # 1.5 + 0.91 = 2.41 cabe
    env_ok = construir(brief, {**envolvente, "ancho_util_m": 12.2}, catalogo, factores)[2]
    assert forma.no_caben(cat, sel.nucleo, env_ok.ancho_util_m) == []
