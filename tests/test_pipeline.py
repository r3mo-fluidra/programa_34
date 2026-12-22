"""Dry run del pipeline completo (m0 → m7) desde los insumos del ejemplo: cada salida igual byte a byte a la del repo."""
import importlib
import shutil
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
GENERADO = "2026-12-22T00:00:00Z"     # el de las salidas del ejemplo
MODULOS = ["m0_brief", "m1_sitio", "m2_envolvente", "m3_programa", "m4_variantes", "m5_distribucion",
           "m6_aberturas", "m7_evaluacion"]
SALIDAS = ["00_brief", "01_sitio", "02_envolvente", "03_programa", "04_variantes", "05_plantas", "06_aberturas",
           "07_evaluacion"]


@pytest.mark.lento
def test_pipeline_completo_reproduce_el_ejemplo(tmp_path):
    shutil.copytree(RAIZ / "datos", tmp_path / "datos")
    proyecto = tmp_path / "proyectos" / "ejemplo"
    shutil.copytree(RAIZ / "proyectos" / "ejemplo" / "insumos", proyecto / "insumos")
    for m in MODULOS:
        cli = importlib.import_module(f"programa_34.{m}.__main__")
        assert cli.main([str(proyecto), "--raiz", str(tmp_path), "--generado", GENERADO]) == 0, m
    for s in SALIDAS:
        assert (proyecto / f"{s}.yaml").read_bytes() == (RAIZ / "proyectos" / "ejemplo" / f"{s}.yaml").read_bytes(), s
