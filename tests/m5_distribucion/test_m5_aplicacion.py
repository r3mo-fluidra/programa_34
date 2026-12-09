"""CLI y caso de uso: el mismo resultado en disco que en memoria; vigencia aceptada como aviso."""
import shutil

from programa_34.m5_distribucion import __main__ as cli
from programa_34.m5_distribucion import aplicacion

from conftest import ARCHIVOS, GENERADO, PROYECTO, RAIZ, almacen_ejemplo


def test_cli_igual_que_memoria(corrida, tmp_path):
    almacen, r = corrida
    for ruta in ARCHIVOS.values():
        (tmp_path / ruta).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(RAIZ / ruta, tmp_path / ruta)
    assert cli.main([PROYECTO, "--raiz", str(tmp_path), "--generado", GENERADO]) == 0
    assert (tmp_path / r.destino).read_bytes() == almacen.archivos[r.destino]


def test_cli_error_codigo_2(tmp_path, capsys):
    assert cli.main([PROYECTO, "--raiz", str(tmp_path), "--generado", GENERADO]) == 2
    assert "04_variantes.yaml" in capsys.readouterr().err
    assert not (tmp_path / PROYECTO / "05_plantas.yaml").exists()


def test_m5_8_desactualizado_aceptado_queda_en_advertencias(monkeypatch):
    almacen = almacen_ejemplo()
    almacen.archivos[ARCHIVOS["programa"]] += b"\n# cambio\n"
    monkeypatch.setattr("programa_34.m5_distribucion.motor.distribuir",
                        lambda ctx, pol, lim: type("R", (), {"planta": None, "intentos": 1, "fallas": {"reparto": 1}})())
    r = aplicacion.ejecutar(almacen, PROYECTO, GENERADO, aceptar_desactualizado=True)
    assert any("04 desactualizado aceptado" in a for a in r.advertencias)
    assert r.plantas["resumen"]["plantas"] == 0 and r.plantas["sin_planta"]
