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
ENVOLVENTE = cargar((RAIZ / "proyectos" / "ejemplo" / "02_envolvente.yaml").read_bytes())   # ancho útil 12,2 m


def _generar(programa, catalogo, alternativas, **kw):
    kw.setdefault("envolvente", ENVOLVENTE)
    return generar_variantes(programa, catalogo, alternativas, GENERADO, ENTRADAS, **kw)


# p1-opt y p1-max tienen la misma topología y el mismo útil (141,8 m²): p1-opt es `casi_igual` de p1-max
# (equivalencia_util_pct) y no genera variantes. Quedan 5 programas × n_max 6.
CASI_IGUAL = {"programa": "familia_tipo-p1-opt", "igual_a": "familia_tipo-p1-max", "casi_igual": True,
              "diferencia_util_pct": 0.0}


def test_ejemplo_30_variantes_una_por_grafo(programa, catalogo, alternativas):
    s = _generar(programa, catalogo, alternativas)
    assert s["meta"]["esquema"] == "variantes@4" and s["meta"]["modulo"] == 4
    # grafos (max_cambios 3): p1 min 12 (great_room | cocina_comedor × lavanderia_mudroom × suite), p1 max 30
    # (5 sociales + 3 con sala->estudio, × lavanderia_mudroom × suite, sin las de 4 cambios); con 2 pisos entran
    # las reubicaciones: p2 min 47, opt 101, max 30 (en p2-max las reubicaciones a planta 1 exceden su capacidad
    # y sala->estudio no reparte su área). Implantación con el ancho útil del 02 (12,2 m): el garaje lateral
    # necesita 6,0 + 7,3 m y nunca cabe; social_hacia × 2 por grafo, menos las que pasan el frente del lote.
    # p1-opt (casi igual a p1-max) no cuenta.
    assert s["resumen"] == {"programas": 6, "candidatos": 405, "variantes": 30, "duplicados": 1, "descartadas": 3}
    assert all(v["implantacion"]["garaje"] == "via" for v in s["variantes"])
    assert s["duplicados"] == [CASI_IGUAL] and s["advertencias"] == []
    assert [(d["programa"], d["alternativa"]) for d in s["descartadas"]] == [
        ("familia_tipo-p2-max", "sala->estudio"), ("familia_tipo-p2-max", "dorm_principal@planta1"),
        ("familia_tipo-p2-max", "dorm_huespedes@planta1")]
    assert all(d["motivo"].startswith("excede la capacidad útil del piso 1") for d in s["descartadas"][1:])
    assert "sin pasar su máximo de catálogo" in s["descartadas"][0]["motivo"]
    vs = s["variantes"]
    por_programa = {}
    for v in vs:
        por_programa.setdefault(v["programa"], []).append(v)
    # todos llenan n_max = 6
    assert {pid: len(x) for pid, x in por_programa.items()} == {
        f"familia_tipo-p{p}-{n}": 6 for p, n in ((1, "min"), (1, "max"), (2, "min"), (2, "opt"), (2, "max"))}
    # programas por puntaje descendente; ids -v1.. en orden de selección
    puntajes = [x[0]["puntaje_programa"] for x in por_programa.values()]
    assert puntajes == sorted(puntajes, reverse=True)
    pesos = alternativas["puntaje"]
    for pid, x in por_programa.items():
        assert [v["id"] for v in x] == [f"{pid}-v{n}" for n in range(1, len(x) + 1)]
        # MMR empieza por el de mayor puntaje
        assert x[0]["evaluacion"]["puntaje"] == max(v["evaluacion"]["puntaje"] for v in x)
        assert len({tuple(c["alternativa"] for c in v["cambios"]) for v in x}) == len(x)   # una por grafo
        assert len({v["clave_grafo"] for v in x}) == len(x)
    for v in vs:
        assert re.fullmatch(r"[0-9a-f]{12}", v["clave_grafo"])
        assert "rasgos" not in v
        ev = v["evaluacion"]
        assert set(ev) == {"puntaje", "afinidad", "privacidad", "banda", "implantacion"}
        assert 0 <= ev["puntaje"] <= 100
        medidos = {k: p for k, p in pesos.items() if ev[k] is not None}     # None: no medible, se renormaliza
        assert ev["puntaje"] == pytest.approx(100 * sum(p * ev[k] for k, p in medidos.items())
                                              / sum(medidos.values()), abs=0.1)
        assert re.fullmatch(r"[0-9a-f]{12}", v["clave_topologia"])
        assert ["entrada_1", "via"] in v["fachadas"]                   # implantacion.fijas
        ids_piso_1 = {e["id"] for e in v["espacios"] if e["planta"] == 1}
        assert all(i in ids_piso_1 for i, _ in v["fachadas"])
        assert len(v["cambios"]) <= alternativas["max_cambios"]
        assert v["espacios"] and v["relaciones"]                      # autocontenida (M4-3)


def test_diversidad_opt_y_max(programa, catalogo, alternativas):
    s = _generar(programa, catalogo, alternativas)
    for nivel in ("opt", "max"):
        for pisos in (1, 2):
            vs = [v for v in s["variantes"] if v["programa"].endswith(f"p{pisos}-{nivel}")]
            if (pisos, nivel) == (1, "opt"):                  # casi igual a p1-max: sin variantes propias
                assert vs == []
                continue
            grafos = {tuple(c["alternativa"] for c in v["cambios"]) for v in vs}
            assert len(grafos) == len(vs) == alternativas["n_max"]
            assert len({tuple(v["implantacion"].items()) for v in vs}) >= 2
            assert len({tuple(map(tuple, v["fachadas"])) for v in vs}) >= 2
            reubica = any("reubicar" in c for v in vs for c in v["cambios"])
            assert reubica == (pisos == 2)                     # las reubicaciones solo con 2 pisos


def test_fusion_en_la_salida_conserva_area(programa, catalogo, alternativas):
    """El área de una fusión es la suma de sus partes en el estado que la recibe (con el `area_a` de un
    intercambio previo) menos descuento_fusion_pct; su lado mínimo no deja un pasillo (proporcion_max_fusion)."""
    s = _generar(programa, catalogo, alternativas)
    descuento = alternativas["descuento_fusion_pct"]
    origen = {p["id"]: {e["id"]: e for e in p["espacios"]} for p in programa["programas"]}
    vistas = 0
    for v in s["variantes"]:
        area = {i: e["area_m2"] for i, e in origen[v["programa"]].items()}
        planta = {i: e["planta"] for i, e in origen[v["programa"]].items()}
        finales = {e["id"]: e for e in v["espacios"]}
        for c in v["cambios"]:
            if "intercambiar" in c:
                area[c["por"]], planta[c["por"]] = c["area_m2"], c["planta"]
                for receptor in c.get("area_a", []):
                    area[receptor["espacio"]] += receptor["area_m2"]
            elif "reubicar" in c:
                planta.update(dict.fromkeys(c["reubicar"], c["a_planta"]))
            elif "fusionar" in c:
                vistas += 1
                partes = c["fusionar"]
                assert c["area_m2"] == pytest.approx(sum(area[i] for i in partes) * (1 - descuento / 100), abs=0.051)
                assert {planta[i] for i in partes} == {c["planta"]}
                lado = finales[c["en"]]["lado_min_m"]
                assert lado >= (c["area_m2"] / alternativas["proporcion_max_fusion"]) ** 0.5 - 0.051
                area[c["en"]], planta[c["en"]] = c["area_m2"], c["planta"]
    assert vistas


def test_programas_iguales_una_sola_serie(programa, catalogo, alternativas):
    import copy
    d = programa_por_id(programa, "p2-opt")
    copia = copy.deepcopy(d)
    copia["id"] = "familia_tipo-copia"
    copia["puntaje"] = 1.0
    programa["programas"].append(copia)
    s = _generar(programa, catalogo, alternativas)
    assert {"programa": "familia_tipo-copia", "igual_a": d["id"]} in s["duplicados"]
    assert CASI_IGUAL in s["duplicados"]
    assert not any(v["programa"] == "familia_tipo-copia" for v in s["variantes"])
    assert s["resumen"]["programas"] == 7 and s["resumen"]["variantes"] == 30
    assert s["resumen"]["candidatos"] == 405 and s["resumen"]["duplicados"] == 2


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
    shutil.copy(RAIZ / "proyectos" / "ejemplo" / "02_envolvente.yaml",
                tmp_path / "proyectos" / "ejemplo" / "02_envolvente.yaml")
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
    # el 03 del repo: 2 briefs, 12 programas; p1-opt de familia_tipo es casi igual a p1-max: 11 × n_max 6
    assert "variantes 66" in capsys.readouterr().out


def test_cli_junta_errores(tmp_path, capsys):
    raiz = _copiar_repo(tmp_path)
    ruta = raiz / "datos" / "perfiles" / "california" / "alternativas.yaml"
    texto = ruta.read_text(encoding="utf-8").replace("n_max: 6", "n_max: 0", 1).replace(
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
    imp = alt["implantacion"]
    ids |= set(imp["fachadas"]) | set(imp["fijas"]) | set(imp["fijas"].values()) | set(imp["ejes"])
    ids |= {e["une"] for e in imp["ejes"].values()} | {v for e in imp["ejes"].values() for v in e["valores"]}
    carpeta = RAIZ / "programa_34" / "m4_variantes"
    textos = {r.name: r.read_text(encoding="utf-8") for r in carpeta.glob("*.py")}
    for nombre, texto in textos.items():
        for i in ids:
            assert not re.search(rf"['\"]{i}['\"]", texto), f"{nombre} menciona el id '{i}'"
    assert "california" not in "".join(textos.values())
