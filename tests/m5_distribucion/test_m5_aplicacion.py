"""CLI y caso de uso: el mismo resultado en disco que en memoria; vigencia aceptada como aviso."""
import shutil

import pytest

from programa_34.comun.yaml_io import cargar, volcar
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
                        lambda ctx, pol, lim: type("R", (), {"planta": None, "intentos": 1, "fallas": {"reparto": 1}, "mas_cerca": ()})())
    r = aplicacion.ejecutar(almacen, PROYECTO, GENERADO, aceptar_desactualizado=True)
    assert any("04 desactualizado aceptado" in a for a in r.advertencias)
    assert r.plantas["resumen"]["plantas"] == 0 and r.plantas["sin_planta"]


def test_m5_10_determinista_con_otro_hashseed(corrida, tmp_path):
    """Mismo 05 byte a byte en otro proceso con otro PYTHONHASHSEED (el orden de los set no se cuela)."""
    import os
    import subprocess
    import sys
    almacen, r = corrida
    for ruta in ARCHIVOS.values():
        (tmp_path / ruta).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(RAIZ / ruta, tmp_path / ruta)
    env = {**os.environ, "PYTHONHASHSEED": "12345", "PYTHONPATH": str(RAIZ)}
    subprocess.run([sys.executable, "-m", "programa_34.m5_distribucion", PROYECTO, "--raiz", str(tmp_path),
                    "--generado", GENERADO], check=True, env=env, capture_output=True)
    assert (tmp_path / r.destino).read_bytes() == almacen.archivos[r.destino]


def test_sin_planta_no_falla_la_corrida():
    """Un polígono diminuto: todas las variantes van a sin_planta, con aviso, y el 05 se escribe igual."""
    almacen = almacen_ejemplo()
    env = cargar(almacen.archivos[ARCHIVOS["envolvente"]])
    env["poligonos_por_piso_m"] = {p: [[1.52, 6.1], [4.52, 6.1], [4.52, 9.1], [1.52, 9.1]] for p in (1, 2)}
    almacen.archivos[ARCHIVOS["envolvente"]] = volcar(env).encode()
    r = aplicacion.ejecutar(almacen, PROYECTO, GENERADO, aceptar_desactualizado=True)
    assert r.plantas["resumen"]["plantas"] == 0 and len(r.plantas["sin_planta"]) == r.plantas["resumen"]["variantes"]
    assert any("ninguna variante" in a for a in r.advertencias)


@pytest.mark.parametrize("vid", ["familia_tipo-p2-opt-v5", "familia_tipo-p1-min-v5"])
def test_mas_intentos_nunca_bajan_el_puntaje(ejemplo, vid):
    """Etapa 3.7: la búsqueda es monótona en el presupuesto (la secuencia con n intentos es prefijo de la de n + k)."""
    from dataclasses import replace

    from programa_34.m5_distribucion.generador import distribuir
    from programa_34.m5_distribucion.modelos import contexto_desde_variante
    puntajes = []
    for n in (120, 200, 300, 400):
        ctx = contexto_desde_variante(ejemplo["variantes"][vid], replace(ejemplo["config"], intentos=n))
        r = distribuir(ctx, ejemplo["poligonos"], ejemplo["envolvente"])
        puntajes.append(r.planta["evaluacion"]["puntaje"] if r.planta else -1)
    assert puntajes == sorted(puntajes), puntajes


def test_servicio_cruzado_solo_con_aviso(corrida):
    """Servicio como regla (etapa 3): una planta cuyo garaje -> cocina cruza solo sale si la variante no tiene
    ninguna sin cruce, y entonces con aviso."""
    _, r = corrida
    cruzan = [p["id"] for p in r.plantas["plantas"]
              if any(d.startswith("servicio") for d in p["medido"]["cruces_detalle"])]
    aviso = next((a for a in r.plantas["advertencias"] if "servicio" in a), "")
    assert all(i in aviso for i in cruzan)


def test_frente_que_no_mira_a_y_minima_da_aviso():
    almacen = almacen_ejemplo()
    env = cargar(almacen.archivos[ARCHIVOS["envolvente"]])
    env["poligonos_por_piso_m"] = {p: [[1.52, 6.1], [4.52, 6.1], [4.52, 9.1], [1.52, 9.1]] for p in (1, 2)}
    env["frente"] = {"lado": "L2", "normal": [1.0, 0.0], "borde_m": None}
    almacen.archivos[ARCHIVOS["envolvente"]] = volcar(env).encode()
    r = aplicacion.ejecutar(almacen, PROYECTO, GENERADO, aceptar_desactualizado=True)
    assert any("no mira a y mínima" in a for a in r.advertencias)
