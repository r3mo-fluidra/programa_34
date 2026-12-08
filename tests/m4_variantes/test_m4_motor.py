import re
import shutil
from pathlib import Path

import pytest

from programa_34.comun.errores import ErrorValidacion
from programa_34.comun.meta import sha256_12
from programa_34.comun.yaml_io import cargar
from programa_34.m4_variantes import __main__ as cli
from programa_34.m4_variantes.motor import generar_variantes
from programa_34.m4_variantes.salida import a_yaml

from apoyo_m4 import programa_por_id

RAIZ = Path(__file__).resolve().parents[2]
GENERADO = "2026-12-07T00:00:00Z"
CATALOGO = "datos/perfiles/california/catalogo_espacios.yaml"
ENTRADAS = {"programa": {"archivo": "proyectos/ejemplo/03_programa.yaml", "sha256_12": "0" * 12},
            "catalogo": {"archivo": CATALOGO, "sha256_12": sha256_12((RAIZ / CATALOGO).read_bytes())},
            "alternativas": {"archivo": "datos/perfiles/california/alternativas.yaml", "sha256_12": "2" * 12}}


def _generar(programa, catalogo, alternativas, **kw):
    return generar_variantes(programa, catalogo, alternativas, GENERADO, ENTRADAS, **kw)


def test_ejemplo_24_variantes_sin_duplicados(programa, catalogo, alternativas):
    s = _generar(programa, catalogo, alternativas)
    assert s["meta"]["esquema"] == "variantes@2" and s["meta"]["modulo"] == 4
    assert s["resumen"] == {"programas": 6, "candidatos": 80, "variantes": 24, "duplicados": 0, "descartadas": 0}
    assert s["duplicados"] == [] and s["descartadas"] == []
    vs = s["variantes"]
    assert len(vs) == 24
    por_programa = {}
    for v in vs:
        por_programa.setdefault(v["programa"], []).append(v)
    assert all(len(x) == 4 for x in por_programa.values())
    # programas por puntaje descendente; ids -v1.. en orden de selección
    puntajes = [x[0]["puntaje_programa"] for x in por_programa.values()]
    assert puntajes == sorted(puntajes, reverse=True)
    for pid, x in por_programa.items():
        assert [v["id"] for v in x] == [f"{pid}-v{n}" for n in range(1, 5)]
        assert x[0]["cambios"] == []
    # sin duplicados: ningún par (clave, implantación) se repite
    firmas = [(v["clave_grafo"], tuple(v["implantacion"].items())) for v in vs]
    assert len(set(firmas)) == len(firmas)
    for v in vs:
        assert re.fullmatch(r"[0-9a-f]{12}", v["clave_grafo"])
        assert v["rasgos"]["apertura_social"] == sum("fusionar" in c for c in v["cambios"])
        assert v["rasgos"]["intercambios"] == sum("intercambiar" in c for c in v["cambios"])
        assert {k: v["rasgos"][k] for k in v["implantacion"]} == v["implantacion"]


def test_diversidad_opt_y_max(programa, catalogo, alternativas):
    s = _generar(programa, catalogo, alternativas)
    for nivel in ("opt", "max"):
        for pisos in (1, 2):
            vs = [v for v in s["variantes"] if v["programa"].endswith(f"p{pisos}-{nivel}")]
            grafos = {tuple(c["en"] for c in v["cambios"]) for v in vs}
            assert len(grafos) == 4
            assert len({tuple(v["implantacion"].items()) for v in vs}) >= 2
            if pisos == 1:
                assert all(list(v["implantacion"].values())[1] is None for v in vs)


def test_fusion_en_la_salida_conserva_area(programa, catalogo, alternativas):
    s = _generar(programa, catalogo, alternativas)
    origen = {p["id"]: {e["id"]: e for e in p["espacios"]} for p in programa["programas"]}
    for v in s["variantes"]:
        for c in v["cambios"]:
            partes = [origen[v["programa"]][i] for i in c["fusionar"]]
            assert c["area_m2"] == pytest.approx(sum(p["area_m2"] for p in partes))
            assert c["planta"] == partes[0]["planta"]


def test_programas_iguales_una_sola_serie(programa, catalogo, alternativas):
    import copy
    d = programa_por_id(programa, "p2-opt")
    copia = copy.deepcopy(d)
    copia["id"] = "familia_tipo-copia"
    copia["puntaje"] = 1.0
    programa["programas"].append(copia)
    s = _generar(programa, catalogo, alternativas)
    assert {"programa": "familia_tipo-copia", "igual_a": d["id"]} in s["duplicados"]
    assert not any(v["programa"] == "familia_tipo-copia" for v in s["variantes"])
    assert s["resumen"]["programas"] == 7 and s["resumen"]["variantes"] == 24
    assert s["resumen"]["candidatos"] == 80 and s["resumen"]["duplicados"] == 1


def test_valida_antes_de_generar(programa, catalogo, alternativas):
    alternativas["n_max"] = "cuatro"
    with pytest.raises(ErrorValidacion) as exc:
        _generar(programa, catalogo, alternativas)
    assert any(f.campo == "n_max" for f in exc.value.fallas)


def test_determinista_y_puro(programa, catalogo, alternativas):
    a = a_yaml(_generar(programa, catalogo, alternativas))
    b = a_yaml(_generar(programa, catalogo, alternativas))
    assert a == b
    assert a.startswith("# Salida del módulo 4. No editar a mano")
    assert "&" not in a and "*id" not in a


def test_nucleo_sin_io(programa, catalogo, alternativas, monkeypatch):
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
    a_yaml(_generar(programa, catalogo, alternativas))


def _copiar_repo(tmp_path: Path) -> Path:
    shutil.copytree(RAIZ / "datos", tmp_path / "datos")
    (tmp_path / "proyectos" / "ejemplo").mkdir(parents=True)
    shutil.copy(RAIZ / "proyectos" / "ejemplo" / "03_programa.yaml",
                tmp_path / "proyectos" / "ejemplo" / "03_programa.yaml")
    return tmp_path


def test_cli_dos_corridas_bytes_identicos(tmp_path, capsys):
    raiz = _copiar_repo(tmp_path)
    args = [str(raiz / "proyectos" / "ejemplo"), "--raiz", str(raiz), "--generado", GENERADO]
    assert cli.main(args) == 0
    primera = (raiz / "proyectos" / "ejemplo" / "04_variantes.yaml").read_bytes()
    assert cli.main(args) == 0
    segunda = (raiz / "proyectos" / "ejemplo" / "04_variantes.yaml").read_bytes()
    assert primera == segunda
    meta = cargar(primera)["meta"]
    assert meta["generado"] == GENERADO
    assert meta["entradas"]["programa"]["archivo"] == "proyectos/ejemplo/03_programa.yaml"
    assert meta["entradas"]["catalogo"]["archivo"] == "datos/perfiles/california/catalogo_espacios.yaml"
    assert meta["entradas"]["alternativas"]["archivo"] == "datos/perfiles/california/alternativas.yaml"
    assert all(re.fullmatch(r"[0-9a-f]{12}", e["sha256_12"]) for e in meta["entradas"].values())
    assert "variantes 24" in capsys.readouterr().out


def test_cli_junta_errores(tmp_path, capsys):
    raiz = _copiar_repo(tmp_path)
    ruta = raiz / "datos" / "perfiles" / "california" / "alternativas.yaml"
    texto = ruta.read_text(encoding="utf-8").replace("n_max: 4", "n_max: 0", 1).replace(
        "redondeo_area_hash_m2: 0.5", "redondeo_area_hash_m2: 0", 1)
    ruta.write_text(texto, encoding="utf-8")
    codigo = cli.main([str(raiz / "proyectos" / "ejemplo"), "--raiz", str(raiz), "--generado", GENERADO])
    assert codigo == 2
    err = capsys.readouterr().err
    assert "alternativas.yaml: n_max" in err
    assert "alternativas.yaml: redondeo_area_hash_m2" in err
    assert not (raiz / "proyectos" / "ejemplo" / "04_variantes.yaml").exists()


def test_cli_sin_programa_o_perfil(tmp_path, capsys):
    raiz = _copiar_repo(tmp_path)
    ruta = raiz / "proyectos" / "ejemplo" / "03_programa.yaml"
    ruta.write_text(ruta.read_text(encoding="utf-8").replace("perfil: california", "perfil: marte", 1),
                    encoding="utf-8")
    assert cli.main([str(raiz / "proyectos" / "ejemplo"), "--raiz", str(raiz)]) == 2
    assert "datos/perfiles/marte/catalogo_espacios.yaml: (archivo)" in capsys.readouterr().err
    ruta.unlink()
    assert cli.main([str(raiz / "proyectos" / "ejemplo"), "--raiz", str(raiz)]) == 2
    assert "03_programa.yaml: (archivo)" in capsys.readouterr().err


def test_codigo_no_conoce_ids(catalogo, alternativas):
    alt = alternativas
    ids = set(catalogo["espacios"]) | {f["id"] for f in alt["fusiones"]} | {f["en"] for f in alt["fusiones"]}
    ids |= {v for valores in alt["implantacion"].values() for v in valores}
    carpeta = RAIZ / "programa_34" / "m4_variantes"
    textos = {r.name: r.read_text(encoding="utf-8") for r in carpeta.glob("*.py")}
    for nombre, texto in textos.items():
        for i in ids:
            assert not re.search(rf"['\"]{i}['\"]", texto), f"{nombre} menciona el id '{i}'"
    assert "california" not in "".join(textos.values())
