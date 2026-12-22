"""Módulo 0: de insumos/brief.yaml a 00_brief.yaml (brief@3)."""
import copy
import shutil
from pathlib import Path

import pytest

from programa_34.comun.almacen import AlmacenMemoria
from programa_34.comun.errores import ErrorValidacion
from programa_34.comun.yaml_io import cargar
from programa_34.m0_brief import __main__ as cli
from programa_34.m0_brief import aplicacion
from programa_34.m0_brief.brief import resolver_brief
from programa_34.m3_programa import aplicacion as m3
from programa_34.m3_programa.validacion import validar_brief

RAIZ = Path(__file__).resolve().parents[2]
GENERADO = "2026-12-21T00:00:00Z"
ENTRADA = "proyectos/ejemplo/insumos/brief.yaml"
ESQUEMA = "datos/esquema_brief.yaml"
ARQUETIPOS = "datos/perfiles/california/arquetipos_familia.yaml"
ARCHIVOS = {"entrada": ENTRADA, "esquema_brief": ESQUEMA, "arquetipos": ARQUETIPOS}

_ESQUEMA = cargar((RAIZ / ESQUEMA).read_bytes())
_ARQ = cargar((RAIZ / ARQUETIPOS).read_bytes())
_ENTRADA = cargar((RAIZ / ENTRADA).read_bytes())
_00 = cargar((RAIZ / "proyectos/ejemplo/00_brief.yaml").read_bytes())


def _resolver(entrada=None, esquema=None, arquetipos=None) -> dict:
    return resolver_brief(copy.deepcopy(entrada or _ENTRADA), copy.deepcopy(esquema or _ESQUEMA),
                          copy.deepcopy(arquetipos or _ARQ), GENERADO, {}, ARCHIVOS)


def _entrada(modo="default", briefs=None) -> dict:
    return {"meta": {"esquema": "entrada_brief@1"}, "perfil": "california", "modo": modo, "briefs": briefs or []}


def _fallas(**kw) -> list:
    with pytest.raises(ErrorValidacion) as e:
        _resolver(**kw)
    return e.value.fallas


def _campos_fallidos(**kw) -> list[str]:
    return [f.campo for f in _fallas(**kw)]


# --- contrato: entrada vacía = 00 actual ---------------------------------------------------------------------

def test_vacia_reproduce_00_actual():
    b = _resolver()
    assert b["perfil"] == _00["perfil"]
    assert b["briefs"] == _00["briefs"]
    assert {k: v for k, v in b["meta"].items() if k not in ("generado", "entradas")} == \
           {k: v for k, v in _00["meta"].items() if k not in ("generado", "entradas")}
    assert validar_brief(b, "00_brief.yaml") == []


def test_orden_de_campos_es_el_del_esquema():
    b = _resolver(_entrada(briefs=[{"id": "x", "campos": {"vehiculos": 1, "adultos": 1}}]))["briefs"][0]
    assert list(b["campos"]) == list(_ESQUEMA["campos"])
    assert list(b["origen"]) == list(_ESQUEMA["campos"])


# --- completar faltantes: usuario > inferido > default -------------------------------------------------------

def test_parcial_conserva_usuario_y_completa_con_arquetipo():
    b = _resolver(_entrada(briefs=[{"id": "pareja", "campos": {"hijos": 0, "visitas": True}}]))["briefs"][0]
    base = _ARQ["arquetipos"]["familia_tipo"]["campos"]
    assert b["campos"]["hijos"] == 0 and b["origen"]["hijos"] == "usuario"
    assert b["campos"]["visitas"] == 1 and b["origen"]["visitas"] == "usuario"     # booleano -> 0/1
    for k in set(base) - {"hijos", "visitas"}:
        assert b["campos"][k] == base[k] and b["origen"][k] == "default"


def test_miembros_se_resumen_como_inferidos():
    miembros = [{"edad": 40, "teletrabajo": True}, {"edad": 38}, {"edad": 10}, {"edad": 17},
                {"edad": 18}, {"edad": 64}, {"edad": 65, "movilidad_reducida": True}, {"edad": 80}]
    b = _resolver(_entrada(briefs=[{"id": "m", "miembros": miembros}]))["briefs"][0]
    esperado = {"adultos": 4, "hijos": 2, "mayores": 2, "movilidad_reducida": 1, "teletrabajo": 1}
    assert {k: b["campos"][k] for k in esperado} == esperado
    assert all(b["origen"][k] == "inferido" for k in esperado)
    assert b["origen"]["vehiculos"] == "default"


def test_usuario_gana_a_inferido():
    b = _resolver(_entrada(briefs=[{"id": "m", "miembros": [{"edad": 40}], "campos": {"adultos": 3}}]))["briefs"][0]
    assert b["campos"]["adultos"] == 3 and b["origen"]["adultos"] == "usuario"
    assert b["origen"]["hijos"] == "inferido"


def test_copia_forzar_excluir_y_tope():
    pedido = {"id": "t", "forzar": ["estudio"], "excluir": ["dorm_huespedes"], "tope_construida_m2": 180}
    b = _resolver(_entrada(briefs=[pedido]))["briefs"][0]
    assert (b["forzar"], b["excluir"], b["tope_construida_m2"]) == (["estudio"], ["dorm_huespedes"], 180)


# --- modos -----------------------------------------------------------------------------------------------------

def test_modo_dado_completo():
    campos = dict(_ARQ["arquetipos"]["familia_tipo"]["campos"], vehiculos=1)
    b = _resolver(_entrada("dado", [{"id": "d", "campos": campos}]))
    assert b["meta"]["modo"] == "dado"
    assert set(b["briefs"][0]["origen"].values()) == {"usuario"}


def test_modo_dado_con_miembros_basta_con_lo_no_inferible():
    campos = {"vehiculos": 1, "visitas": 0, "servicio_interno": 0}
    b = _resolver(_entrada("dado", [{"id": "d", "campos": campos, "miembros": [{"edad": 30}]}]))["briefs"][0]
    assert "default" not in b["origen"].values()


def test_modo_dado_con_faltantes_es_error():
    campos = _campos_fallidos(entrada=_entrada("dado", [{"id": "d", "campos": {"adultos": 2}}]))
    assert set(campos) == {f"briefs[0].campos.{k}" for k in _ESQUEMA["campos"] if k != "adultos"}


def test_modo_dado_sin_briefs_es_error():
    assert _campos_fallidos(entrada=_entrada("dado")) == ["briefs"]


def test_modo_catalogo_un_brief_por_arquetipo():
    arq = copy.deepcopy(_ARQ)
    arq["arquetipos"]["pareja"] = {"campos": dict(arq["arquetipos"]["familia_tipo"]["campos"], hijos=0)}
    b = _resolver(_entrada("catalogo"), arquetipos=arq)
    assert [x["id"] for x in b["briefs"]] == ["familia_tipo", "pareja"]
    assert b["briefs"][1]["campos"]["hijos"] == 0
    assert all(set(x["origen"].values()) == {"default"} for x in b["briefs"])
    assert validar_brief(b, "00_brief.yaml") == []


def test_modo_catalogo_con_briefs_es_error():
    assert _campos_fallidos(entrada=_entrada("catalogo", [{"id": "x"}])) == ["briefs"]


# --- validación y advertencias ---------------------------------------------------------------------------------

def test_desconocidos_son_advertencia():
    pedido = {"id": "x", "campos": {"piscina": 1}, "mascotas": 2, "miembros": [{"edad": 30, "altura": 170}]}
    b = _resolver(_entrada(briefs=[pedido]))["briefs"][0]
    assert b["advertencias"] == ["campo desconocido ignorado: piscina", "clave desconocida ignorada: mascotas",
                                 "clave desconocida ignorada: miembros[0].altura"]
    assert "piscina" not in b["campos"]


@pytest.mark.parametrize("campos, aviso", [
    ({"adultos": 0, "mayores": 0}, "hogar sin adultos (adultos + mayores = 0)"),
    ({"adultos": 1, "teletrabajo": 2}, "teletrabajo (2) mayor que adultos + mayores (1)"),
])
def test_contradicciones_de_conteos(campos, aviso):
    assert aviso in _resolver(_entrada(briefs=[{"id": "x", "campos": campos}]))["briefs"][0]["advertencias"]


def test_contradiccion_movilidad_sin_principal():
    pedido = {"id": "x", "campos": {"movilidad_reducida": 1}, "excluir": ["dorm_principal"]}
    avisos = _resolver(_entrada(briefs=[pedido]))["briefs"][0]["advertencias"]
    assert any(a.startswith("movilidad_reducida: 1 con dorm_principal excluido") for a in avisos)


@pytest.mark.parametrize("pedido, campo", [
    ({"id": "x", "campos": {"adultos": -1}}, "briefs[0].campos.adultos"),
    ({"id": "x", "campos": {"adultos": 2.5}}, "briefs[0].campos.adultos"),
    ({"id": "x", "campos": {"visitas": 2}}, "briefs[0].campos.visitas"),
    ({"id": "x", "campos": [1]}, "briefs[0].campos"),
    ({"id": "x", "miembros": [{"edad": 200}]}, "briefs[0].miembros[0].edad"),
    ({"id": "x", "miembros": [{"edad": 30, "teletrabajo": "si"}]}, "briefs[0].miembros[0].teletrabajo"),
    ({"id": "x", "miembros": {"edad": 30}}, "briefs[0].miembros"),
    ({"id": "x", "forzar": "estudio"}, "briefs[0].forzar"),
    ({"id": "x", "forzar": ["estudio"], "excluir": ["estudio"]}, "briefs[0].forzar / excluir"),
    ({"id": "x", "tope_construida_m2": 0}, "briefs[0].tope_construida_m2"),
    ({"campos": {}}, "briefs[0].id"),
    ({"id": "x", "campos": {"adultos": True}}, "briefs[0].campos.adultos"),
    ({"id": "x", "miembros": [{"edad": 5}] * 21}, "briefs[0].miembros"),
])
def test_entrada_invalida(pedido, campo):
    assert campo in _campos_fallidos(entrada=_entrada(briefs=[pedido]))


def test_ids_repetidos():
    assert "briefs[1].id" in _campos_fallidos(entrada=_entrada(briefs=[{"id": "a"}, {"id": "a"}]))


def test_modo_y_perfil_invalidos_juntan_todas_las_fallas():
    entrada = dict(_entrada(), modo="otro", perfil="Cali fornia")
    fallas = _fallas(entrada=entrada)
    assert {"modo", "perfil"} <= {f.campo for f in fallas if f.archivo == ENTRADA}
    assert any(f.archivo == ARQUETIPOS and f.campo == "perfil" for f in fallas)


def test_esquema_brief_invalido():
    esq = copy.deepcopy(_ESQUEMA)
    esq["campos"]["adultos"] = {"tipo": "real", "min": 0, "max": 1}
    esq["miembros"] = {"edad_adulto": 70, "edad_mayor": 65}
    fallas = _fallas(esquema=esq)
    assert {f.campo for f in fallas} == {"campos.adultos", "miembros"}
    assert all(f.archivo == ESQUEMA for f in fallas)


def test_arquetipos_incompletos_o_fuera_de_rango():
    arq = copy.deepcopy(_ARQ)
    del arq["arquetipos"]["familia_tipo"]["campos"]["vehiculos"]
    arq["arquetipos"]["familia_tipo"]["campos"]["visitas"] = 3
    arq["por_defecto"] = "otro"
    assert set(_campos_fallidos(arquetipos=arq)) == {"por_defecto", "arquetipos.familia_tipo.campos.vehiculos",
                                                     "arquetipos.familia_tipo.campos.visitas"}


def test_binario_acepta_true():
    b = _resolver(_entrada(briefs=[{"id": "x", "campos": {"visitas": True}}]))["briefs"][0]
    assert b["campos"]["visitas"] == 1


def test_inferido_fuera_de_rango_no_cuenta_si_el_usuario_lo_da():
    pedido = {"id": "x", "campos": {"hijos": 3}, "miembros": [{"edad": 40}] + [{"edad": 5}] * 21}
    assert _resolver(_entrada(briefs=[pedido]))["briefs"][0]["campos"]["hijos"] == 3


def test_usuario_distinto_de_miembros_avisa():
    pedido = {"id": "x", "campos": {"hijos": 3}, "miembros": [{"edad": 40}, {"edad": 5}]}
    avisos = _resolver(_entrada(briefs=[pedido]))["briefs"][0]["advertencias"]
    assert "campos.hijos (3) no coincide con lo que sale de miembros (1); manda campos" in avisos


@pytest.mark.parametrize("campos, inicio", [
    ({"mayores": 1}, "mayores (1) no cambia el programa"),
    ({"servicio_interno": 1}, "servicio_interno: 1 no cambia el programa"),
    ({"adultos": 3}, "adultos + mayores = 3: el programa da un solo dormitorio principal"),
])
def test_campos_sin_efecto_avisan(campos, inicio):
    avisos = _resolver(_entrada(briefs=[{"id": "x", "campos": campos}]))["briefs"][0]["advertencias"]
    assert any(a.startswith(inicio) for a in avisos)


def test_mayores_con_movilidad_no_avisa():
    pedido = {"id": "x", "campos": {"mayores": 1, "movilidad_reducida": 1}}
    avisos = _resolver(_entrada(briefs=[pedido]))["briefs"][0]["advertencias"]
    assert not any(a.startswith("mayores") for a in avisos)


def test_id_de_arquetipo_no_texto_es_falla_y_no_cae():
    arq = copy.deepcopy(_ARQ)
    arq["arquetipos"][7] = arq["arquetipos"]["familia_tipo"]
    arq["por_defecto"] = "otro"
    assert {"arquetipos", "por_defecto"} <= set(_campos_fallidos(arquetipos=arq))


# --- caso de uso, CLI y contrato con m3 ------------------------------------------------------------------------

def _almacen() -> AlmacenMemoria:
    return AlmacenMemoria({r: (RAIZ / r).read_bytes() for r in (ENTRADA, ESQUEMA, ARQUETIPOS)})


def test_aplicacion_escribe_00_con_entradas():
    almacen = _almacen()
    r = aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO)
    assert r.destino == "proyectos/ejemplo/00_brief.yaml"
    assert cargar(almacen.archivos[r.destino]) == r.brief
    assert {k: v["archivo"] for k, v in r.brief["meta"]["entradas"].items()} == ARCHIVOS


def test_aplicacion_sin_io(monkeypatch):
    almacen = _almacen()

    def prohibido(*a, **k):
        raise AssertionError("el caso de uso intentó hacer I/O fuera del almacén")

    for nombre in ("read_bytes", "write_bytes", "read_text", "write_text", "open"):
        monkeypatch.setattr(Path, nombre, prohibido)
    aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO)


def test_aplicacion_perfil_sin_arquetipos():
    almacen = _almacen()
    almacen.archivos[ENTRADA] = almacen.archivos[ENTRADA].replace(b"perfil: california", b"perfil: marte", 1)
    with pytest.raises(ErrorValidacion) as e:
        aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO)
    assert [f.archivo for f in e.value.fallas] == ["datos/perfiles/marte/arquetipos_familia.yaml"]
    assert "proyectos/ejemplo/00_brief.yaml" not in almacen.archivos


def test_aplicacion_perfil_invalido_junta_las_fallas_de_la_entrada():
    almacen = _almacen()
    almacen.archivos[ENTRADA] = (b"meta: {esquema: entrada_brief@1}\nperfil: Marte\nmodo: otro\n"
                                 b"briefs: [{id: x, campos: {adultos: -1}}]\n")
    with pytest.raises(ErrorValidacion) as e:
        aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO)
    assert {f.campo for f in e.value.fallas} == {"perfil", "modo", "briefs[0].campos.adultos"}


def _copia_repo(tmp_path: Path) -> Path:
    shutil.copytree(RAIZ / "datos", tmp_path / "datos")
    (tmp_path / "proyectos/ejemplo/insumos").mkdir(parents=True)
    shutil.copy(RAIZ / ENTRADA, tmp_path / ENTRADA)
    return tmp_path / "proyectos/ejemplo"


def test_cli_igual_que_memoria(tmp_path):
    proyecto = _copia_repo(tmp_path)
    assert cli.main([str(proyecto), "--raiz", str(tmp_path), "--generado", GENERADO]) == 0
    almacen = _almacen()
    r = aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO)
    assert almacen.archivos[r.destino] == (tmp_path / r.destino).read_bytes()


def test_cli_entrada_invalida_sale_con_2(tmp_path, capsys):
    proyecto = _copia_repo(tmp_path)
    (tmp_path / ENTRADA).write_text((RAIZ / ENTRADA).read_text().replace("modo: default", "modo: otro"))
    assert cli.main([str(proyecto), "--raiz", str(tmp_path), "--generado", GENERADO]) == 2
    assert "modo" in capsys.readouterr().err
    assert not (proyecto / "00_brief.yaml").exists()


def test_m3_sobre_salida_de_m0_da_el_mismo_03():
    archivos_m3 = ["proyectos/ejemplo/00_brief.yaml", "proyectos/ejemplo/02_envolvente.yaml",
                   "datos/perfiles/california/catalogo_espacios.yaml", "datos/perfiles/california/factores.yaml"]
    actual = AlmacenMemoria({r: (RAIZ / r).read_bytes() for r in archivos_m3})
    nuevo = AlmacenMemoria(dict(actual.archivos))
    salida_m0 = _almacen()
    aplicacion.ejecutar(salida_m0, "proyectos/ejemplo", GENERADO)
    nuevo.archivos[archivos_m3[0]] = salida_m0.archivos["proyectos/ejemplo/00_brief.yaml"]
    a = m3.ejecutar(actual, "proyectos/ejemplo", GENERADO).programa
    b = m3.ejecutar(nuevo, "proyectos/ejemplo", GENERADO).programa
    assert a["meta"]["entradas"]["brief"] != b["meta"]["entradas"]["brief"]
    for p in (a, b):
        del p["meta"]["entradas"]["brief"]
    assert a == b
