"""Revisión del catálogo (E1a): avisos que no fallan, contra una lista esperada, y su CLI."""
from programa_34.comun.catalogo import revisar_catalogo, validar_catalogo
from programa_34.comun.catalogo_cli import main

from tests.m3_programa.conftest import RAIZ

# Lista esperada para California: un aviso nuevo (o uno que desaparece) hace fallar la prueba a propósito.
ESPERADOS_CALIFORNIA = [
    "espacios.closet_blancos: paso propio sin relación con un espacio atravesable o de circulación "
    "(quedaría sin acceso)",
]


def test_avisos_de_california_son_los_esperados(catalogo):
    assert validar_catalogo(catalogo, "cat.yaml") == []
    assert revisar_catalogo(catalogo) == ESPERADOS_CALIFORNIA


def test_cada_aviso_se_dispara(catalogo):
    e = catalogo["espacios"]
    e["loft"]["activa"] = False                                          # nada lo activa
    e["despensa"]["lado_min_m"] = 1.5                                   # 2,25 m² > 1,5 m²
    catalogo["relaciones"] = [r for r in catalogo["relaciones"] if "cuarto_maquinas" not in r[:2]]
    catalogo["relaciones"].append(["dorm", "garaje", "directa"])        # alta frente a baja
    avisos = "\n".join(revisar_catalogo(catalogo))
    assert "espacios.loft: nada lo activa" in avisos
    assert "espacios.despensa: lado_min_m²" in avisos
    assert "espacios.cuarto_maquinas: sin relaciones" in avisos
    assert "espacios.cuarto_maquinas: paso propio sin relación" in avisos
    assert "relaciones [dorm, garaje, directa]: plantas fijas distintas (alta y baja)" in avisos


def test_misma_planta_que_hereda_la_planta(catalogo):
    catalogo["relaciones"].append(["bano_principal", "garaje", "directa"])   # bano_principal va con dorm_principal
    assert any("[bano_principal, garaje, directa]" in a for a in revisar_catalogo(catalogo))


def test_cli_revisar(capsys):
    assert main(["revisar", "california", "--raiz", str(RAIZ)]) == 0
    assert capsys.readouterr().out.splitlines() == ESPERADOS_CALIFORNIA + ["1 aviso(s)"]
    assert main(["revisar", "../fuera", "--raiz", str(RAIZ)]) == 2
    assert main(["revisar", "no_existe", "--raiz", str(RAIZ)]) == 2
