"""Contrato 03 -> 04: esquemas, vigencia del catálogo, 03 sin viables y robustez ante tipos inesperados."""
import copy
import os
import random
import shutil
from pathlib import Path

import pytest

from programa_34.comun import esquemas
from programa_34.comun.errores import ErrorValidacion
from programa_34.comun.meta import sha256_12
from programa_34.m4_variantes import __main__ as cli
from programa_34.m4_variantes import aplicacion
from programa_34.m4_variantes.motor import generar_variantes
from tests.m3_programa.test_fuzz import RAROS, hojas, poner
from tests.m4_variantes.test_m4_aplicacion import GENERADO, AlmacenMemoria

RAIZ = Path(__file__).resolve().parents[2]
PROGRAMA = "proyectos/ejemplo/03_programa.yaml"
ENVOLVENTE = "proyectos/ejemplo/02_envolvente.yaml"
CATALOGO = "datos/perfiles/california/catalogo_espacios.yaml"
ALTERNATIVAS = "datos/perfiles/california/alternativas.yaml"


FUZZ_MUESTRAS = int(os.environ.get("FUZZ_MUESTRAS", "150"))


def _entradas():
    return {k: {"archivo": r, "sha256_12": sha256_12((RAIZ / r).read_bytes())}
            for k, r in (("programa", PROGRAMA), ("catalogo", CATALOGO), ("alternativas", ALTERNATIVAS))}


def _generar(programa, catalogo, alternativas, entradas=None, **kw):
    return generar_variantes(programa, catalogo, alternativas, GENERADO, entradas or _entradas(), **kw)


def _almacen():
    return AlmacenMemoria({r: (RAIZ / r).read_bytes() for r in (PROGRAMA, ENVOLVENTE, CATALOGO, ALTERNATIVAS)})


# --- H3: meta.esquema ---------------------------------------------------------------

def test_salida_con_esquema_vigente(programa, catalogo, alternativas):
    s = _generar(programa, catalogo, alternativas)
    assert s["meta"]["esquema"] == esquemas.VARIANTES and s["advertencias"] == []
    assert programa["meta"]["esquema"] == esquemas.PROGRAMA


@pytest.mark.parametrize("cual, archivo", [("programa", PROGRAMA), ("catalogo", CATALOGO),
                                           ("alternativas", ALTERNATIVAS)])
@pytest.mark.parametrize("meta", ["viejo@1", None, "sin_meta"])
def test_esquema_equivocado(programa, catalogo, alternativas, cual, archivo, meta):
    d = {"programa": programa, "catalogo": catalogo, "alternativas": alternativas}[cual]
    if meta == "sin_meta":
        del d["meta"]
    else:
        d["meta"]["esquema"] = meta
    with pytest.raises(ErrorValidacion) as e:
        _generar(programa, catalogo, alternativas, aceptar_desactualizado=True)
    assert any(f.archivo == archivo and f.campo.startswith("meta") for f in e.value.fallas)


def test_programa_de_otro_modulo(programa, catalogo, alternativas):
    programa["meta"]["modulo"] = 4
    with pytest.raises(ErrorValidacion) as e:
        _generar(programa, catalogo, alternativas)
    assert [f.campo for f in e.value.fallas] == ["meta.modulo"]


# --- H2: vigencia del catálogo ------------------------------------------------------------

def test_catalogo_cambiado_tras_el_modulo_3_es_error(programa, catalogo, alternativas):
    entradas = _entradas()
    entradas["catalogo"]["sha256_12"] = "f" * 12
    with pytest.raises(ErrorValidacion) as e:
        _generar(programa, catalogo, alternativas, entradas)
    [f] = e.value.fallas
    assert (f.archivo, f.campo) == (PROGRAMA, "meta.entradas.catalogo.sha256_12")
    assert f.encontrado == programa["meta"]["entradas"]["catalogo"]["sha256_12"] and "f" * 12 in f.esperado


def test_aceptar_desactualizado_deja_advertencia(programa, catalogo, alternativas):
    entradas = _entradas()
    entradas["catalogo"]["sha256_12"] = "f" * 12
    s = _generar(programa, catalogo, alternativas, entradas, aceptar_desactualizado=True)
    assert s["resumen"]["variantes"] == 36                    # 6 programas × n_max 6 (E2-D7: eran 5, p1-opt casi igual)
    assert len(s["advertencias"]) == 1 and s["advertencias"][0].startswith("03 desactualizado aceptado")


def test_programa_sin_entradas_registradas(programa, catalogo, alternativas):
    del programa["meta"]["entradas"]
    with pytest.raises(ErrorValidacion) as e:
        _generar(programa, catalogo, alternativas)
    assert [f.campo for f in e.value.fallas] == ["meta.entradas.catalogo.sha256_12"]


def test_editar_alternativas_no_deja_viejo_el_03():
    """Las alternativas viven aparte: cambiarlas no obliga a correr de nuevo el módulo 3."""
    almacen = _almacen()
    almacen.archivos[ALTERNATIVAS] = almacen.archivos[ALTERNATIVAS].replace(b"n_max: 6", b"n_max: 2", 1)
    r = aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO)
    # 6 programas × n_max 2 (E2-D7: ya ninguno es casi igual a otro; eran 5 × 2)
    assert r.variantes["resumen"]["variantes"] == 12 and r.advertencias == []


def test_caso_de_uso_catalogo_cambiado():
    almacen = _almacen()
    almacen.archivos[CATALOGO] += b"\n# un cambio\n"
    with pytest.raises(ErrorValidacion):
        aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO)
    assert "proyectos/ejemplo/04_variantes.yaml" not in almacen.archivos
    r = aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO, aceptar_desactualizado=True)
    assert r.advertencias and r.variantes["meta"]["entradas"]["catalogo"]["sha256_12"] == sha256_12(
        almacen.archivos[CATALOGO])


def _copiar_repo(tmp_path: Path) -> Path:
    shutil.copytree(RAIZ / "datos", tmp_path / "datos")
    (tmp_path / "proyectos" / "ejemplo").mkdir(parents=True)
    shutil.copy(RAIZ / PROGRAMA, tmp_path / PROGRAMA)
    shutil.copy(RAIZ / ENVOLVENTE, tmp_path / ENVOLVENTE)
    return tmp_path


def test_cli_desactualizado(tmp_path, capsys):
    raiz = _copiar_repo(tmp_path)
    with open(raiz / CATALOGO, "a", encoding="utf-8") as f:
        f.write("\n# un cambio\n")
    assert cli.main(["proyectos/ejemplo", "--raiz", str(raiz)]) == 2
    assert "meta.entradas.catalogo.sha256_12" in capsys.readouterr().err
    assert cli.main(["proyectos/ejemplo", "--raiz", str(raiz), "--aceptar-desactualizado"]) == 0
    assert "aviso: 03 desactualizado aceptado" in capsys.readouterr().err


# --- H4: 03 sin programas viables -------------------------------------------------------

def test_sin_viables_advierte_con_los_motivos(programa, catalogo, alternativas):
    for p in programa["programas"]:
        p["viable"] = False
    for f in programa["factibilidad"]:
        f["viable"], f["motivo"] = False, "envolvente: el lote no es edificable"
    s = _generar(programa, catalogo, alternativas)
    assert s["variantes"] == [] and s["resumen"]["programas"] == 0
    assert s["advertencias"] == ["03 sin programas viables: envolvente: el lote no es edificable"]


def test_cli_sin_viables_avisa_y_sale_con_0(tmp_path, capsys):
    raiz = _copiar_repo(tmp_path)
    ruta = raiz / PROGRAMA
    ruta.write_text(ruta.read_text(encoding="utf-8").replace("viable: true", "viable: false"), encoding="utf-8")
    assert cli.main(["proyectos/ejemplo", "--raiz", str(raiz)]) == 0
    assert "aviso: 03 sin programas viables" in capsys.readouterr().err
    assert (raiz / "proyectos" / "ejemplo" / "04_variantes.yaml").exists()


# --- NUEVO-1: robustez ante tipos inesperados --------------------------------------------------

def _correr(dd):
    try:
        _generar(dd["programa"], dd["catalogo"], dd["alternativas"], aceptar_desactualizado=True)
    except ErrorValidacion:
        pass


@pytest.mark.parametrize("nombre", ["programa", "catalogo", "alternativas"])
@pytest.mark.parametrize("valor", [None, [1], 3, "texto", {}])
def test_raiz_de_tipo_inesperado(programa, catalogo, alternativas, nombre, valor):
    dd = {"programa": programa, "catalogo": catalogo, "alternativas": alternativas}
    dd[nombre] = valor
    _correr(dd)


@pytest.mark.parametrize("valor", [[[1]], True, 1.5, -1, "sala", None, ["no_existe"], ["sala", "sala"]])
def test_opcionales_elegidos_de_tipo_inesperado(programa, catalogo, alternativas, valor):
    """`opcionales_elegidos` debe ser una lista de tipos distintos del catálogo: si no, ErrorValidacion."""
    programa["programas"][1]["opcionales_elegidos"] = valor
    with pytest.raises(ErrorValidacion):
        _generar(programa, catalogo, alternativas, aceptar_desactualizado=True)


@pytest.mark.lento
def test_hojas_de_tipo_inesperado(programa, catalogo, alternativas):
    base = {"programa": programa, "catalogo": catalogo, "alternativas": alternativas}
    todos = [(n, r, v) for n, d in base.items() for r in sorted(set(hojas(d)), key=str) for v in RAROS]
    # FUZZ_MUESTRAS=1500 (o más) para una pasada profunda; por defecto 150 para que la suite siga rápida.
    for nombre, ruta, valor in random.Random(0).sample(todos, min(len(todos), FUZZ_MUESTRAS)):
        dd = dict(base)
        dd[nombre] = copy.deepcopy(base[nombre])      # solo se copia el documento que se muta
        poner(dd[nombre], ruta, valor)
        try:
            _correr(dd)
        except Exception as e:  # noqa: BLE001
            raise AssertionError(f"{nombre}{list(ruta)} = {valor!r}: {type(e).__name__}: {e}") from e


@pytest.mark.parametrize("tipo", ["cocina", "loft"])
def test_opcionales_elegidos_coherentes_con_catalogo_y_programa(programa, catalogo, alternativas, tipo):
    """Un tipo siempre presente en el núcleo (cocina) o que no está en el programa (loft en 1 piso) no es opcional."""
    p = next(x for x in programa["programas"] if x["pisos"] == 1)
    p["opcionales_elegidos"] = [*p["opcionales_elegidos"], tipo]
    with pytest.raises(ErrorValidacion, match=tipo):
        _generar(programa, catalogo, alternativas, aceptar_desactualizado=True)


def test_envolvente_sin_entrada_registrada(programa, catalogo, alternativas):
    """Con `envolvente`, `entradas.envolvente` es obligatoria: sin ella no se revisa que sea la del módulo 3."""
    from programa_34.comun.yaml_io import cargar
    env = cargar((RAIZ / ENVOLVENTE).read_bytes())
    with pytest.raises(ErrorValidacion) as e:
        _generar(programa, catalogo, alternativas, envolvente=env)
    assert [f.campo for f in e.value.fallas] == ["entradas.envolvente"]
    hash_env = sha256_12((RAIZ / ENVOLVENTE).read_bytes())
    entradas = {**_entradas(), "envolvente": {"archivo": ENVOLVENTE, "sha256_12": hash_env}}
    assert _generar(programa, catalogo, alternativas, entradas, envolvente=env)["resumen"]["variantes"] > 0
