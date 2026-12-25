"""Motor completo, salida y CLI."""
import re
import shutil
from pathlib import Path

import pytest

from programa_34.comun.yaml_io import cargar
from programa_34.m3_programa import __main__ as cli
from programa_34.m3_programa.motor import generar_programa
from programa_34.m3_programa.salida import a_yaml
from tests.m3_programa.conftest import ARCHIVOS, RAIZ

GENERADO = "2026-12-07T00:00:00Z"
ENTRADAS = {k: {"archivo": v, "sha256_12": "000000000000"} for k, v in ARCHIVOS.items()}

# Caso de familia_tipo: (útil, garaje, construida, FAR sin garaje) — catálogo de la meta v1 (doc/meta_v1.md).
# Brief sin visitas (D12): el núcleo no tiene dorm_huespedes.
# E2-D7: garaje de 20,5 m² por plaza en los tres niveles (2 plazas = 41 m²); la despensa sale del núcleo y entra
# desde opt; la sala entra solo en max (umbral 3) y, con 2 pisos, también el loft (estar ≤ 3). Con 1 piso,
# reserva_huella_pct 4 %: max lo limita la huella (opt, 123,8, ya no topa); con 2 pisos max lo limita el FAR.
ESPERADOS = {
    (1, "min"): (93.2, 41.0, 154.7, 113.7),   # vestier 4,0/5,5/7,5 (V2, 2026-12-24)
    (1, "opt"): (124.8, 41.0, 193.2, 152.2),
    (1, "max"): (132.2, 41.0, 202.2, 161.2),
    # escalera en U de 8,6 m² por piso (2026-12-23, noche; era 5,5): min 105,0, opt 137,0, max 221,5 de útil
    (2, "min"): (112.2, 41.0, 182.1, 141.1),
    (2, "opt"): (144.2, 41.0, 222.4, 181.4),
    (2, "max"): (221.4, 41.0, 319.5, 278.5),
}
LIMITADOS = {(1, "max"), (2, "max")}


def _generar(brief, envolvente, catalogo, factores):
    return generar_programa(brief, envolvente, catalogo, factores, GENERADO, ENTRADAS)


def _programa(salida, pisos, nivel):
    return next(p for p in salida["programas"] if p["pisos"] == pisos and p["nivel"] == nivel)


@pytest.mark.parametrize("pisos,nivel", sorted(ESPERADOS))
def test_valores_esperados_del_ejemplo(brief, envolvente, catalogo, factores, pisos, nivel):
    p = _programa(_generar(brief, envolvente, catalogo, factores), pisos, nivel)
    util, garaje, construida, far = ESPERADOS[(pisos, nivel)]
    assert p["viable"] is True
    assert p["util_m2"] == pytest.approx(util, abs=0.1)
    assert p["no_util_m2"] == pytest.approx(garaje, abs=0.1)
    assert p["construida_m2"] == pytest.approx(construida, abs=0.1)
    assert p["computable_m2"] == pytest.approx(far, abs=0.1)
    assert p["computable_m2"] <= 278.7                     # area_construible_m2 del lote
    assert p["metodo_seleccion"] == "completa"
    avisos = [a for a in p["advertencias"] if not a.startswith(("alcance", "reserva_huella_pct"))]
    assert avisos == []
    assert any(a.startswith("alcance") for a in p["advertencias"]) == ((pisos, nivel) in LIMITADOS)
    assert any(a.startswith("reserva_huella_pct 4 %") for a in p["advertencias"]) == (pisos == 1)
    # la suma de los espacios útiles coincide con el útil del programa y de las plantas
    suma = sum(e["area_m2"] for e in p["espacios"] if e["computa_util"])
    assert suma == pytest.approx(p["util_m2"], abs=1e-6)
    assert sum(pl["util_m2"] for pl in p["plantas"].values()) == pytest.approx(p["util_m2"], abs=1e-6)
    for pl in p["plantas"].values():
        assert pl["util_m2"] <= pl["capacidad_util_m2"] + 0.05


def test_esquema_y_escalera(brief, envolvente, catalogo, factores):
    s = _generar(brief, envolvente, catalogo, factores)
    assert s["meta"]["esquema"] == "programa@4" and s["meta"]["modulo"] == 3
    assert s["perfil"] == "california"
    assert len(s["factibilidad"]) == 6                     # 1 brief × 2 pisos × 3 niveles
    p1 = _programa(s, 1, "max")
    assert p1["fraccion_reparto"] == pytest.approx(0.295, abs=0.001)     # vestier 4,0 (V2, 2026-12-24); E2-D7: era 0,355 y 0,306
    assert next(e for e in p1["espacios"] if e["id"] == "sala_1")["area_m2"] == 17.5  # vestier V2 (2026-12-24); E2-D7: era 18,3 y 17,7
    assert all(e["vertical"] is None for e in p1["espacios"])
    p2 = _programa(s, 2, "min")
    esc = [e for e in p2["espacios"] if e["vertical"] is not None]
    assert [(e["id"], e["planta"], e["area_m2"]) for e in esc] == [("escalera_1_p1", 1, 8.6), ("escalera_1_p2", 2, 8.6)]  # escalera U 8,6 m² (2026-12-23, noche)
    assert ["escalera_1_p1", "escalera_1_p2", "directa"] in p2["relaciones"]
    ids = [e["id"] for e in p2["espacios"]]
    assert len(ids) == len(set(ids))
    assert all(re.fullmatch(r"[a-z_]+_\d+(_p\d+)?", i) for i in ids)
    assert {"dorm_1", "dorm_2", "garaje_1"} <= set(ids) and "garaje_2" not in ids
    garaje = next(e for e in p2["espacios"] if e["id"] == "garaje_1")
    assert garaje["unidades"] == 2 and garaje["area_m2"] == 41.0      # E2-D7: 2 × 20,5 m² (era 36)


def test_determinista_y_puro(brief, envolvente, catalogo, factores):
    a = a_yaml(_generar(brief, envolvente, catalogo, factores))
    b = a_yaml(_generar(brief, envolvente, catalogo, factores))
    assert a == b
    assert a.startswith("# Salida del módulo 3. No editar a mano")
    assert "&" not in a and "*id" not in a           # sin anclas


def test_nucleo_sin_io(brief, envolvente, catalogo, factores, monkeypatch):
    """El núcleo no abre archivos ni lee el reloj: todo eso lo hace __main__.py."""
    import builtins
    import io
    import os

    def prohibido(*a, **k):
        raise AssertionError("el núcleo intentó hacer I/O")

    for modulo, nombre in ((builtins, "open"), (io, "open"), (os, "open"),
                           (Path, "write_bytes"), (Path, "write_text"),
                           (Path, "read_bytes"), (Path, "read_text")):
        monkeypatch.setattr(modulo, nombre, prohibido)
    a_yaml(_generar(brief, envolvente, catalogo, factores))


def _copiar_repo(tmp_path: Path) -> Path:
    shutil.copytree(RAIZ / "datos", tmp_path / "datos")
    (tmp_path / "proyectos" / "ejemplo").mkdir(parents=True)
    for nombre in ("00_brief.yaml", "02_envolvente.yaml"):
        shutil.copy(RAIZ / "proyectos" / "ejemplo" / nombre, tmp_path / "proyectos" / "ejemplo" / nombre)
    return tmp_path


def test_cli_dos_corridas_bytes_identicos(tmp_path, capsys):
    raiz = _copiar_repo(tmp_path)
    args = [str(raiz / "proyectos" / "ejemplo"), "--raiz", str(raiz), "--generado", GENERADO]
    assert cli.main(args) == 0
    primera = (raiz / "proyectos" / "ejemplo" / "03_programa.yaml").read_bytes()
    assert cli.main(args) == 0
    segunda = (raiz / "proyectos" / "ejemplo" / "03_programa.yaml").read_bytes()
    assert primera == segunda
    meta = cargar(primera)["meta"]
    assert meta["generado"] == GENERADO
    assert meta["entradas"]["catalogo"]["archivo"] == "datos/perfiles/california/catalogo_espacios.yaml"
    assert all(re.fullmatch(r"[0-9a-f]{12}", e["sha256_12"]) for e in meta["entradas"].values())


def test_cli_junta_errores(tmp_path, capsys):
    raiz = _copiar_repo(tmp_path)
    ruta = raiz / "datos" / "perfiles" / "california" / "catalogo_espacios.yaml"
    texto = re.sub(r"(?m)^(  sala: .*?)paso: atravesable", r"\1paso: volando", ruta.read_text(encoding="utf-8"), count=1)
    ruta.write_text(texto, encoding="utf-8")
    codigo = cli.main([str(raiz / "proyectos" / "ejemplo"), "--raiz", str(raiz), "--generado", GENERADO])
    assert codigo == 2
    err = capsys.readouterr().err
    assert "datos/perfiles/california/catalogo_espacios.yaml: espacios.sala.paso" in err
    assert not (raiz / "proyectos" / "ejemplo" / "03_programa.yaml").exists()


def test_cli_perfil_inexistente(tmp_path, capsys):
    raiz = _copiar_repo(tmp_path)
    ruta = raiz / "proyectos" / "ejemplo" / "00_brief.yaml"
    ruta.write_text(ruta.read_text(encoding="utf-8").replace("perfil: california", "perfil: marte", 1),
                    encoding="utf-8")
    codigo = cli.main([str(raiz / "proyectos" / "ejemplo"), "--raiz", str(raiz), "--generado", GENERADO])
    assert codigo == 2                                   # mismo camino que los demás errores de validación
    err = capsys.readouterr().err
    assert "datos/perfiles/marte/catalogo_espacios.yaml: (archivo)" in err
    assert "datos/perfiles/marte/factores.yaml: (archivo)" in err


def test_ancho_lote_angosto_falla_por_geometria(brief, envolvente, catalogo, factores):
    envolvente["ancho_util_m"] = 3.2
    s = _generar(brief, envolvente, catalogo, factores)
    assert all(not f["viable"] and f["motivo"].startswith("geometría") for f in s["factibilidad"])


def test_pisos_huella_chica_rechaza_dos_pisos(brief, envolvente, catalogo, factores):
    envolvente["huella_max_m2"] = 50.0
    envolvente["area_construible_m2"] = 500.0
    envolvente["reglas_computo"]["parqueadero_cuenta_ic"] = False
    s = _generar(brief, envolvente, catalogo, factores)
    p2 = _programa(s, 2, "min")
    assert not p2["viable"] and p2["motivo"].startswith("plantas")


def test_tope_del_brief(brief, envolvente, catalogo, factores):
    # el tope limita: el garaje baja a su mínimo y (250 − 41) × 0.795 = 166.2 útiles en 2 pisos
    # E2-D7: el mínimo del garaje es 2 × 20,5 = 41 m² (era 36 m² y 170,1 útiles)
    brief["briefs"][0]["tope_construida_m2"] = 250.0
    s = _generar(brief, envolvente, catalogo, factores)
    p = _programa(s, 2, "max")
    assert p["viable"] and p["tope_util_m2"] == pytest.approx(166.2, abs=0.1)
    assert p["no_util_m2"] == 41.0
    assert any(a.startswith("alcance") and "tope del brief" in a for a in p["advertencias"])
    assert p["util_m2"] <= p["tope_util_m2"]
    assert p["construida_m2"] <= 250.0 + 0.1                # el garaje ya no deja pasar el tope


def test_no_edificable(brief, envolvente, catalogo, factores):
    envolvente["edificable"] = False
    envolvente["motivo"] = "lote en zona de riesgo"
    s = _generar(brief, envolvente, catalogo, factores)
    assert all(f["motivo"] == "envolvente: lote en zona de riesgo" for f in s["factibilidad"])


def test_advertencias(brief, envolvente, catalogo, factores):
    brief["briefs"][0]["campos"]["vehiculos"] = 1
    brief["briefs"][0]["excluir"] = ["cuarto_maquinas"]
    s = _generar(brief, envolvente, catalogo, factores)
    adv = _programa(s, 1, "opt")["advertencias"]
    assert "parqueaderos_min sin cumplir: 1 de 2" in adv
    assert any(a.startswith("nucleo excluido: cuarto_maquinas") for a in adv)


def test_codigo_no_conoce_ids(catalogo):
    ids = set(catalogo["espacios"])
    carpeta = RAIZ / "programa_34" / "m3_programa"
    for ruta in carpeta.glob("*.py"):
        texto = ruta.read_text(encoding="utf-8")
        for i in ids:
            assert not re.search(rf"['\"]{i}['\"]", texto), f"{ruta.name} menciona el id '{i}'"
    assert "california" not in "".join(r.read_text(encoding="utf-8") for r in carpeta.glob("*.py"))
