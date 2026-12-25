"""Módulo 7: filtro, puntaje, ranking, factores medidos y diagnóstico (07_evaluacion.yaml, evaluacion@1)."""
import copy
import shutil
from pathlib import Path

import pytest

from programa_34.comun.almacen import AlmacenMemoria
from programa_34.comun.errores import ErrorValidacion
from programa_34.comun.numeros import INDICE_NIVEL
from programa_34.comun.yaml_io import cargar
from programa_34.m7_evaluacion import __main__ as cli
from programa_34.m7_evaluacion import aplicacion
from programa_34.m7_evaluacion.evaluacion import evaluar

RAIZ = Path(__file__).resolve().parents[2]
GENERADO = "2026-12-22T00:00:00Z"
P = "proyectos/ejemplo/"
PERFIL = "datos/perfiles/california/"
ARCHIVOS = {"aberturas": P + "06_aberturas.yaml", "plantas": P + "05_plantas.yaml", "variantes": P + "04_variantes.yaml",
            "programa": P + "03_programa.yaml", "envolvente": P + "02_envolvente.yaml", "brief": P + "00_brief.yaml",
            "pesos": PERFIL + "pesos_evaluacion.yaml", "factores": PERFIL + "factores.yaml",
            "catalogo": PERFIL + "catalogo_espacios.yaml", "alternativas": PERFIL + "alternativas.yaml"}
_DATOS = {k: cargar((RAIZ / v).read_bytes()) for k, v in ARCHIVOS.items()}


def _datos(**cambios) -> dict:
    d = copy.deepcopy(_DATOS)
    d.update(cambios)
    return d


def _evaluar(datos=None) -> dict:
    return evaluar(datos or _datos(), GENERADO, {}, ARCHIVOS)


# E2-D7: el ejemplo ya no tiene familia_tipo-p2-max-v1-d1; se toma la primera de 2 pisos y nivel max del 05
_P2_MAX = next(p["id"] for p in _DATOS["plantas"]["plantas"] if len(p["pisos"]) == 2 and "-max-" in p["id"])


def _fila(ev, planta) -> dict:
    return next(f for f in ev["ranking"] if f["planta"] == planta)


def _codigos(ev, planta) -> set:
    return {x["codigo"] for x in _fila(ev, planta)["fallas"]}


@pytest.fixture(scope="module")
def ejemplo():
    return _evaluar()


# --- el ejemplo ------------------------------------------------------------------------------------------------

def test_ejemplo_resumen(ejemplo):
    # plan m4/m5, paso A: el m5 ya rechaza lo que el 06 rechazaba (circulación partida, satélite de paso, dormitorio
    # sin baño): ninguna planta cae por fallas duras del 06; blandas: lo que el 05 midió (mobiliario)
    # E2-D7: 12 plantas (antes 14); sin lavandería arriba (usuario, 2026-12-23, noche): 15
    # vestier 4,0/5,5/7,5 (V2, usuario 2026-12-24): el 05 deja 12 plantas (eran 15)
    assert ejemplo["resumen"] == {"plantas": 12, "pasan": 12, "no_pasan": 0, "grupos_sin_planta": 0}
    assert all((f["score"] is not None) == f["pasa"] for f in ejemplo["ranking"])
    por_planta = {f["planta"]: sorted({(x["codigo"], x["severidad"]) for x in f["fallas"]}) for f in ejemplo["ranking"]
                  if f["fallas"]}
    b, d = "blanda", "dura"
    assert por_planta == {                                  # lote de San Diego (2026-12-23): sin p2-max-v2-d1
        "familia_tipo-p2-min-v3-d1": [("bajo_mobiliario", b)],   # vestier V2 (2026-12-24): las p1-min ya no fallan
    }
    assert d == "dura"


def test_ejemplo_ranking_por_brief_y_nivel(ejemplo):
    claves = [(f["brief"], INDICE_NIVEL[f["nivel"]], not f["pasa"], -(f["score"] or 0)) for f in ejemplo["ranking"]]
    assert claves == sorted(claves)
    assert [(m["nivel"], m["planta"]) for m in ejemplo["mejores"]] == [         # lote de San Diego (2026-12-23)
        ("min", "familia_tipo-p1-min-v4-d1"), ("opt", "familia_tipo-p1-opt-v3-d1"), ("max", "familia_tipo-p2-max-v4-d1")]  # vestier V2 (2026-12-24): eran p1-min-v5 y p1-opt-v4  # sin lavandería arriba (2026-12-23, noche): eran p1-min-v4 y p2-max-v5
    for m in ejemplo["mejores"]:
        assert m["score"] == max(f["score"] for f in ejemplo["ranking"]
                                 if f["pasa"] and f["nivel"] == m["nivel"] and f["brief"] == m["brief"])


def test_ejemplo_metricas_entre_0_y_1(ejemplo):
    pesos = _DATOS["pesos"]["pesos"]
    for f in ejemplo["ranking"]:
        assert all(0 <= f["metricas"][k] <= 1 for k in pesos)
        if f["pasa"]:
            esperado = sum(f["metricas"][k] * w for k, w in pesos.items()) / sum(pesos.values())
            assert f["score"] == pytest.approx(max(0, esperado - _resta(f["fallas"])), abs=0.001)


def test_ejemplo_factores_medidos_y_propuesta(ejemplo):
    medidos = {m["pisos"]: m for m in ejemplo["factores_medidos"]}
    # solo las que pasan con circulación <= circulacion_alerta_pct (lote de San Diego (2026-12-23): en el ejemplo,
    # dos de 1 piso y una de 2; era una y cuatro)
    alerta = _DATOS["pesos"]["normalizacion"]["circulacion_alerta_pct"]
    usables = [f for f in ejemplo["ranking"] if f["pasa"] and f["metricas"]["circulacion_pct"] <= alerta]
    assert sum(m["plantas_usadas"] for m in medidos.values()) == len(usables) == 4  # escalera U 8,6 m² (2026-12-23, noche): era 3
    altas = len(ejemplo["ranking"]) - len(usables)
    assert ejemplo["advertencias"] and ejemplo["advertencias"][0].startswith(f"{altas} plantas con circulación")
    alfa = _DATOS["factores"]["recalibracion"]["alfa"]
    for c in ejemplo["factores_propuestos"]["cambios"]:
        antes = _DATOS["factores"]["factores"][c["pisos"]][c["campo"]]
        assert c["antes"] == antes and c["medido"] == medidos[c["pisos"]][c["campo"]]
        assert c["despues"] == pytest.approx((1 - alfa) * antes + alfa * c["medido"], abs=0.001)


def test_salida_del_ejemplo_esta_al_dia(ejemplo):
    actual = cargar((RAIZ / P / "07_evaluacion.yaml").read_bytes())
    for d in (actual,):
        d["meta"].pop("entradas")
    esperado = copy.deepcopy(ejemplo)
    esperado["meta"].pop("entradas")
    assert actual == esperado


# --- filtro duro -----------------------------------------------------------------------------------------------

def test_falla_del_06_no_pasa():
    # p. ej. una ventana en un muro medianero: el 06 la deja en fallas y el 07 la filtra
    ab = copy.deepcopy(_DATOS["aberturas"])
    # lote de San Diego (2026-12-23): era p2-max-v4-d1 (ya no existe); la mejor de opt, que pasa sin fallas
    pid = "familia_tipo-p1-opt-v3-d1"   # vestier V2 (2026-12-24): era p1-opt-v4-d1
    assert pid == next(m for m in _evaluar()["mejores"] if m["nivel"] == "opt")["planta"]
    next(p for p in ab["plantas"] if p["id"] == pid)["fallas"].append(
        {"regla": "egreso", "recinto": "dorm_1", "detalle": "x"})
    ev = _evaluar(_datos(aberturas=ab))
    assert not _fila(ev, pid)["pasa"] and _codigos(ev, pid) == {"egreso"}
    assert next(m for m in ev["mejores"] if m["nivel"] == "opt")["planta"] != pid


@pytest.mark.parametrize("campo, valor, codigo", [
    ("huella_max_m2", 150.0, "huella_max"),
    ("area_construible_m2", 200.0, "indice_construccion"),
    ("poligonos_por_piso_m", {1: [[1.52, 6.1], [8, 6.1], [8, 25.91], [1.52, 25.91]],
                              2: [[1.52, 6.1], [8, 6.1], [8, 25.91], [1.52, 25.91]]}, "retiros"),
])
def test_norma_del_02(campo, valor, codigo):
    env = copy.deepcopy(_DATOS["envolvente"])
    env[campo] = valor
    ev = _evaluar(_datos(envolvente=env))
    assert codigo in _codigos(ev, _P2_MAX)                                  # E2-D7: planta por propiedad


def test_garaje_no_cuenta_en_el_indice():
    env = copy.deepcopy(_DATOS["envolvente"])
    pid = "familia_tipo-p2-max-v3-d1"    # cabe en 278,7 m² sin el garaje, no con él (E2-D7: antes p2-opt-v5-d1)
    assert "indice_construccion" not in _codigos(_evaluar(), pid)
    env["reglas_computo"]["parqueadero_cuenta_ic"] = True
    assert "indice_construccion" in _codigos(_evaluar(_datos(envolvente=env)), pid)


def _planta05(plantas, pid):
    return next(p for p in plantas["plantas"] if p["id"] == pid)


def test_area_y_lado_minimos():
    plantas = copy.deepcopy(_DATOS["plantas"])
    pid = _P2_MAX                                                             # E2-D7
    dorm = next(r for q in _planta05(plantas, pid)["pisos"].values() for r in q["recintos"] if r["tipo"] == "dorm")
    dorm["rect_m"] = dorm["rect_m"][:2] + [2.0, 3.0]
    ev = _evaluar(_datos(plantas=plantas))
    fallas = [(x["codigo"], x["recinto"]) for x in _fila(ev, pid)["fallas"]]
    assert ("area_min", dorm["id"]) in fallas and ("lado_min", dorm["id"]) in fallas


def test_escalera():
    plantas = copy.deepcopy(_DATOS["plantas"])
    pid = _P2_MAX                                                             # E2-D7
    p = _planta05(plantas, pid)
    quitar = {r["id"] for r in p["pisos"][2]["recintos"] if r["tipo"] == "escalera"}
    p["pisos"][2]["recintos"] = [r for r in p["pisos"][2]["recintos"] if r["id"] not in quitar]
    p["adyacencias"] = [a for a in p["adyacencias"] if not {a[0], a[1]} & quitar]
    assert "escalera" in _codigos(_evaluar(_datos(plantas=plantas)), pid)
    plantas = copy.deepcopy(_DATOS["plantas"])
    esc = [r for q in _planta05(plantas, pid)["pisos"].values() for r in q["recintos"] if r["tipo"] == "escalera"]
    for r in esc:
        r["rect_m"] = r["rect_m"][:2] + [1.2, 4.8]
    assert "escalera" in _codigos(_evaluar(_datos(plantas=plantas)), pid)       # 1,2 < 2 tramos × 0,91


def test_movilidad_reducida_pide_dormitorio_y_bano_abajo():
    brief = copy.deepcopy(_DATOS["brief"])
    brief["briefs"][0]["campos"]["movilidad_reducida"] = 1
    ev = _evaluar(_datos(brief=brief))
    dorm, bano = {"dorm", "dorm_principal", "dorm_huespedes"}, {"bano", "bano_principal", "bano_vestier"}
    vistas = 0
    for f in ev["ranking"]:
        if f["pisos"] == 2:
            abajo = {r["tipo"] for r in _planta05(_DATOS["plantas"], f["planta"])["pisos"][1]["recintos"]}
            # sin lavandería arriba (2026-12-23, noche) sale una planta con la suite principal abajo: esa cumple
            if abajo & dorm and abajo & bano:
                continue
            vistas += 1
            assert "accesibilidad" in {x["codigo"] for x in f["fallas"]}, f["planta"]
    assert vistas and ev["resumen"]["pasan"] > 0


# --- diagnóstico -----------------------------------------------------------------------------------------------

def test_diagnostico_cuando_nada_pasa():
    env = copy.deepcopy(_DATOS["envolvente"])
    env["huella_max_m2"] = 50.0
    ev = _evaluar(_datos(envolvente=env))
    assert ev["resumen"]["pasan"] == 0 and ev["mejores"] == [] and ev["factores_medidos"] == []
    assert ev["factores_propuestos"]["cambios"] == []
    d = {x["nivel"]: x for x in ev["diagnostico"]}
    assert set(d) == {"min", "opt", "max"} and all(x["volver_a"] == 5 for x in d.values())
    assert d["opt"]["fallas_por_codigo"]["huella_max"] == d["opt"]["plantas"]


def test_diagnostico_grupo_sin_plantas_vuelve_al_4():
    plantas = copy.deepcopy(_DATOS["plantas"])
    plantas["plantas"] = [p for p in plantas["plantas"] if "-min-" not in p["id"]]
    ev = _evaluar(_datos(plantas=plantas))
    d = next(x for x in ev["diagnostico"] if x["nivel"] == "min")
    assert d["plantas"] == 0 and d["sin_planta_05"] > 0 and d["volver_a"] == 4


# --- validación, vigencia, caso de uso y CLI ---------------------------------------------------------------------

@pytest.mark.parametrize("ruta, valor, campo", [
    (("pesos", "relaciones"), -1, "pesos.relaciones"),
    (("pesos",), {"relaciones": 1}, "pesos"),
    (("normalizacion", "eficiencia"), [0.9, 0.6], "normalizacion.eficiencia"),
    (("escalera", "tramos"), 3, "escalera.tramos"),
    (("perfil",), "otro", "perfil"),
])
def test_pesos_invalidos(ruta, valor, campo):
    pesos = copy.deepcopy(_DATOS["pesos"])
    d = pesos
    for k in ruta[:-1]:
        d = d[k]
    d[ruta[-1]] = valor
    with pytest.raises(ErrorValidacion) as e:
        _evaluar(_datos(pesos=pesos))
    assert campo in [f.campo for f in e.value.fallas]


def test_planta_sin_fila_en_el_06():
    ab = copy.deepcopy(_DATOS["aberturas"])
    ab["plantas"] = ab["plantas"][1:]
    with pytest.raises(ErrorValidacion) as e:
        _evaluar(_datos(aberturas=ab))
    assert "volver a correr el módulo 6" in str(e.value)


def _almacen() -> AlmacenMemoria:
    return AlmacenMemoria({r: (RAIZ / r).read_bytes() for r in ARCHIVOS.values()})


def test_aplicacion_no_escribe_en_datos():
    almacen = _almacen()
    antes = dict(almacen.archivos)
    r = aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO)
    assert r.destino == P + "07_evaluacion.yaml"
    assert set(almacen.archivos) - set(antes) == {r.destino}
    assert all(almacen.archivos[k] == v for k, v in antes.items())
    assert set(r.evaluacion["meta"]["entradas"]) == set(ARCHIVOS)


@pytest.mark.parametrize("cambiado, registra", [
    ("brief", "programa"), ("programa", "variantes"), ("variantes", "plantas"), ("plantas", "aberturas"),
    ("envolvente", "aberturas")])
def test_vigencia_en_cadena(cambiado, registra):
    almacen = _almacen()
    almacen.archivos[ARCHIVOS[cambiado]] += b"# cambio\n"
    with pytest.raises(ErrorValidacion) as e:
        aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO)
    assert (ARCHIVOS[registra], f"meta.entradas.{cambiado}.sha256_12") in [(f.archivo, f.campo) for f in e.value.fallas]
    r = aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO, aceptar_desactualizado=True)
    assert r.advertencias and r.evaluacion["advertencias"] == r.advertencias


def test_aplicacion_sin_io(monkeypatch):
    almacen = _almacen()

    def prohibido(*a, **k):
        raise AssertionError("el caso de uso intentó hacer I/O fuera del almacén")

    for nombre in ("read_bytes", "write_bytes", "read_text", "write_text", "open"):
        monkeypatch.setattr(Path, nombre, prohibido)
    aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO)


def _copia_repo(tmp_path: Path) -> Path:
    for r in ARCHIVOS.values():
        (tmp_path / r).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(RAIZ / r, tmp_path / r)
    return tmp_path / "proyectos/ejemplo"


def test_cli_igual_que_memoria(tmp_path):
    proyecto = _copia_repo(tmp_path)
    assert cli.main([str(proyecto), "--raiz", str(tmp_path), "--generado", GENERADO]) == 0
    almacen = _almacen()
    r = aplicacion.ejecutar(almacen, "proyectos/ejemplo", GENERADO)
    assert almacen.archivos[r.destino] == (tmp_path / r.destino).read_bytes()


def test_cli_sin_06_sale_con_2(tmp_path, capsys):
    proyecto = _copia_repo(tmp_path)
    (tmp_path / ARCHIVOS["aberturas"]).unlink()
    assert cli.main([str(proyecto), "--raiz", str(tmp_path), "--generado", GENERADO]) == 2
    assert "06_aberturas.yaml" in capsys.readouterr().err


def test_sobretamano_castiga_y_la_cocina_no_es_habitable(ejemplo):
    # ajuste_area = 1 - exceso / exceso_max_pct (sin premio por quedar corto); cocina fuera de R312 (habitables)
    n = _DATOS["pesos"]["normalizacion"]
    for f in ejemplo["ranking"]:
        m = f["metricas"]
        assert m["ajuste_area"] == pytest.approx(max(0, 1 - max(0, m["construida_exceso_pct"]) / n["exceso_max_pct"]),
                                                 abs=0.001)
    assert "cocina" not in _DATOS["pesos"]["minimos"]["habitables"]


def test_pisos_max_y_huella_de_todos_los_pisos():
    datos = copy.deepcopy(_DATOS)
    datos["envolvente"]["pisos_max"] = 1
    ev = _evaluar(datos)
    pid = _P2_MAX                                                             # E2-D7
    assert "pisos_max" in _codigos(ev, pid)
    # el piso 2 se sale de la huella del piso 1: cuenta la proyección de los dos
    datos = copy.deepcopy(_DATOS)
    planta = next(p for p in datos["plantas"]["plantas"] if p["id"] == pid)
    p2 = planta["pisos"][2]
    x, y, w, h = planta["pisos"][1]["huella_m"]
    datos["envolvente"]["huella_max_m2"] = round(w * h + 1, 1)
    p2["huella_m"] = [x + w - 1, y, p2["huella_m"][2], p2["huella_m"][3]]
    assert "huella_max" in _codigos(_evaluar(datos), pid)


def test_severidad_dura_y_blanda():
    pid = _P2_MAX   # una planta que pasa sin fallas (lote de San Diego (2026-12-23): era p2-max-v4-d1)
    datos = copy.deepcopy(_DATOS)
    sev = datos["pesos"]["severidad"]
    base = _fila(_evaluar(datos), pid)["score"]
    # un lado del catálogo que no se cumple es blando: pasa y pierde el descuento
    variante = next(v for v in datos["variantes"]["variantes"]
                    if v["id"] == next(p["variante"] for p in datos["plantas"]["plantas"] if p["id"] == pid))
    variante["espacios"][0]["lado_min_m"] = 99
    fila = _fila(_evaluar(datos), pid)
    assert fila["pasa"] and [x["codigo"] for x in fila["fallas"]] == ["lado_catalogo"]
    assert fila["score"] == pytest.approx(base - sev["descuento_blanda"], abs=0.0011)
    # si se quita de blandas, es dura
    sev["blandas"] = []
    fila = _fila(_evaluar(datos), pid)
    assert not fila["pasa"] and fila["score"] is None and fila["fallas"][0]["severidad"] == "dura"


# --- ronda 3 (críticos de código, normativa y arquitectura) ----------------------------------------------------

def _resta(fallas) -> float:
    """Descuento de las blandas: cada cruce según su recorrido (con tope), las demás descuento_blanda."""
    sev = _DATOS["pesos"]["severidad"]
    cr = sev["cruces"]
    cruces = sum(cr["descuento"].get(x["recorrido"], sev["descuento_blanda"]) for x in fallas
                 if x["severidad"] == "blanda" and x["codigo"] == "cruce_recorrido")
    otras = sum(1 for x in fallas if x["severidad"] == "blanda" and x["codigo"] != "cruce_recorrido")
    return min(cruces, cr["tope"]) + sev["descuento_blanda"] * otras


def test_puntaje_exacto_de_una_planta(ejemplo):
    """score = Σ métrica × peso / Σ pesos − descuentos de las blandas, con piso en 0."""
    w = _DATOS["pesos"]["pesos"]
    for f in ejemplo["ranking"]:
        if not f["pasa"]:
            continue
        esperado = max(0.0, sum(f["metricas"][k] * w[k] for k in w) / sum(w.values()) - _resta(f["fallas"]))
        assert f["score"] == pytest.approx(esperado, abs=0.0011), f["planta"]


def test_codigos_emitidos_estan_en_el_registro(ejemplo):
    """Lo que emiten el 06 y el 07 está en comun/codigos_falla.py, y una regla desconocida del 06 es un error."""
    from programa_34.comun.codigos_falla import TODOS
    assert {x["codigo"] for f in ejemplo["ranking"] for x in f["fallas"]} <= set(TODOS)
    aberturas = copy.deepcopy(_DATOS["aberturas"])
    aberturas["plantas"][0]["fallas"].append({"regla": "inventada", "recinto": "x", "detalle": "x"})
    with pytest.raises(ErrorValidacion):
        _evaluar(_datos(aberturas=aberturas))


@pytest.mark.parametrize("ruta, valor", [
    (("minimos", "habitables"), ["dormm"]),
    (("accesibilidad", "dormitorios"), ["dorm_princpal"]),
    (("severidad", "dura_por_tipo"), ["escalra"]),
    (("severidad", "cruces", "dura_en"), ["bano_x"]),
])
def test_errata_en_una_lista_de_tipos_es_error(ruta, valor):
    pesos = copy.deepcopy(_DATOS["pesos"])
    d = pesos
    for k in ruta[:-1]:
        d = d[k]
    d[ruta[-1]] = valor
    with pytest.raises(ErrorValidacion) as e:
        _evaluar(_datos(pesos=pesos))
    assert ".".join(ruta) in [f.campo for f in e.value.fallas]


def test_habitables_cubren_los_del_catalogo():
    cat = _DATOS["catalogo"]["espacios"]
    assert {t for t, e in cat.items() if e.get("habitable") and t != "cocina"} <= set(
        _DATOS["pesos"]["minimos"]["habitables"])


@pytest.mark.parametrize("cambio", [
    lambda d: d["plantas"]["plantas"][0]["medido"].update(circulacion_pct=float("nan")),
    lambda d: d["plantas"]["plantas"][0]["medido"].update(circulacion_pct=-50),
    lambda d: d["plantas"]["plantas"][0].update(evaluacion=[1]),
    lambda d: d["variantes"]["variantes"][0].update(evaluacion=[1]),
    lambda d: d["brief"]["briefs"][0]["campos"].update(movilidad_reducida="si"),
    lambda d: d["plantas"]["plantas"][0]["medido"].update(construida_exceso_pct=float("inf")),
])
def test_entradas_raras_son_error_de_validacion(cambio):
    d = _datos()
    cambio(d)
    with pytest.raises(ErrorValidacion):
        _evaluar(d)


def test_fecha_imposible_es_error():
    with pytest.raises(ErrorValidacion):
        evaluar(_datos(), "2026-13-45T99:99:99Z", {}, ARCHIVOS)


def test_negativa_solo_con_abertura_y_nombra_la_pareja():
    """Una relación negativa del 04 cuenta solo si el 06 abrió algo entre los dos; el recinto nombra la pareja."""
    pid = _P2_MAX   # lote de San Diego (2026-12-23): era p2-max-v5-d1
    aberturas = copy.deepcopy(_DATOS["aberturas"])
    p6 = next(p for p in aberturas["plantas"] if p["id"] == pid)
    variantes = copy.deepcopy(_DATOS["variantes"])
    vid = _planta05(_DATOS["plantas"], pid)["variante"]
    v = next(x for x in variantes["variantes"] if x["id"] == vid)
    a, b = p6["aberturas"][0]["entre"]
    if b == "exterior":
        a, b = next(x["entre"] for x in p6["aberturas"] if "exterior" not in x["entre"])
    v["relaciones"].append([a, b, "negativa"])
    fila = _fila(_evaluar(_datos(aberturas=aberturas, variantes=variantes)), pid)
    assert ("negativa_adyacente", "|".join(sorted((a, b)))) in {(x["codigo"], x["recinto"]) for x in fila["fallas"]}


def test_blanda_con_errata_es_error_de_validacion():
    pesos = copy.deepcopy(_DATOS["pesos"])
    pesos["severidad"]["blandas"] = ["lado_catalgo"]
    with pytest.raises(ErrorValidacion) as e:
        _evaluar(_datos(pesos=pesos))
    assert "severidad.blandas" in [f.campo for f in e.value.fallas]


def test_lado_de_escalera_bajo_el_catalogo_es_dura():
    datos = copy.deepcopy(_DATOS)
    pid = _P2_MAX   # lote de San Diego (2026-12-23): era p2-max-v4-d1
    planta = _planta05(datos["plantas"], pid)
    variante = next(v for v in datos["variantes"]["variantes"] if v["id"] == planta["variante"])
    esc = next(r["id"] for q in planta["pisos"].values() for r in q["recintos"] if r["tipo"] == "escalera")
    for e in variante["espacios"]:
        if e["id"] == esc:
            e["lado_min_m"] = 9.0
    fila = _fila(_evaluar(datos), pid)
    assert not fila["pasa"] and ("lado_catalogo", "dura") in {(x["codigo"], x["severidad"]) for x in fila["fallas"]}


def test_escalera_corta_y_pasillo_angosto_no_pasan():
    pid = _P2_MAX   # lote de San Diego (2026-12-23): era p2-max-v4-d1
    plantas = copy.deepcopy(_DATOS["plantas"])
    for q in _planta05(plantas, pid)["pisos"].values():
        for r in q["recintos"]:
            if r["tipo"] == "escalera":
                r["rect_m"] = r["rect_m"][:2] + [2.4, 2.0]
    assert "escalera" in _codigos(_evaluar(_datos(plantas=plantas)), pid)
    plantas = copy.deepcopy(_DATOS["plantas"])
    q = next(iter(_planta05(plantas, pid)["pisos"].values()))
    t = q["circulacion"]["rects_m"][0]
    q["circulacion"]["rects_m"][0] = t[:2] + ([0.8, t[3]] if t[2] <= t[3] else [t[2], 0.8])
    assert "pasillo" in _codigos(_evaluar(_datos(plantas=plantas)), pid)


@pytest.mark.parametrize("ruta, valor", [
    (("plantas", "medido", "circulacion_pct"), "x"),
    (("plantas", "evaluacion", "puntaje"), "a"),
    (("variantes", "espacios"), 5),
    (("brief", "campos"), [1]),
    (("variantes", "espacios", 0, "lado_min_m"), "2"),
    (("programa", "pisos"), "2"),
])
def test_campos_leidos_mal_formados_son_error_de_validacion(ruta, valor):
    datos = copy.deepcopy(_DATOS)
    lista = {"plantas": ("plantas", "plantas"), "variantes": ("variantes", "variantes"),
             "programa": ("programa", "programas"), "brief": ("brief", "briefs")}[ruta[0]]
    x = datos[lista[0]][lista[1]][0]
    for k in ruta[1:-1]:
        x = x[k]
    x[ruta[-1]] = valor
    with pytest.raises(ErrorValidacion):
        _evaluar(datos)


def test_generado_mal_formado_es_error():
    with pytest.raises(ErrorValidacion):
        evaluar(_datos(), "x", {}, ARCHIVOS)


def test_circulacion_sin_dato_avisa():
    plantas = copy.deepcopy(_DATOS["plantas"])
    plantas["plantas"][0]["medido"]["circulacion_pct"] = None
    ev = _evaluar(_datos(plantas=plantas))
    assert any("sin circulacion_pct" in a for a in ev["advertencias"])


def test_minimos_de_norma_a_luz_libre():
    """Un dormitorio de 2,24 m a ejes deja 2,12 m libres (< 7 ft): lado_min; sin muro_interior_m pasaría."""
    plantas = copy.deepcopy(_DATOS["plantas"])
    pid = _P2_MAX   # lote de San Diego (2026-12-23): era p2-max-v4-d1
    dorm = next(r for q in _planta05(plantas, pid)["pisos"].values() for r in q["recintos"] if r["tipo"] == "dorm")
    dorm["rect_m"] = dorm["rect_m"][:2] + [2.24, 4.0]
    fallas = [(x["codigo"], x["recinto"]) for x in _fila(_evaluar(_datos(plantas=plantas)), pid)["fallas"]]
    assert ("lado_min", dorm["id"]) in fallas
    pesos = copy.deepcopy(_DATOS["pesos"])
    pesos["muro_interior_m"] = 0
    fallas = [(x["codigo"], x["recinto"]) for x in _fila(_evaluar(_datos(plantas=plantas, pesos=pesos)), pid)["fallas"]]
    assert ("lado_min", dorm["id"]) not in fallas


def test_muro_interior_fuera_de_rango_es_error():
    pesos = copy.deepcopy(_DATOS["pesos"])
    pesos["muro_interior_m"] = 2
    with pytest.raises(ErrorValidacion) as e:
        _evaluar(_datos(pesos=pesos))
    assert "muro_interior_m" in [f.campo for f in e.value.fallas]


# --- ronda 4 (decisiones 17, 18 y 19) --------------------------------------------------------------------------

def test_alertas_del_mejor(ejemplo):
    alertas = {m["nivel"]: m["alertas"] for m in ejemplo["mejores"]}
    # E2-D7: en el ejemplo nuevo el mejor con alerta de circulación es el de min (el de opt ya no la tiene)
    assert any("circulación" in a for a in alertas["min"]) and alertas["max"] == []


def test_circulacion_sobre_el_tope_duro_no_pasa():
    plantas = copy.deepcopy(_DATOS["plantas"])
    pid = _P2_MAX   # lote de San Diego (2026-12-23): era p2-max-v5-d1
    _planta05(plantas, pid)["medido"]["circulacion_pct"] = 46.0
    fila = _fila(_evaluar(_datos(plantas=plantas)), pid)
    assert not fila["pasa"] and "circulacion_excesiva" in {x["codigo"] for x in fila["fallas"]}


def test_cruzar_un_dormitorio_es_dura_y_los_cruces_tienen_tope():
    aberturas = copy.deepcopy(_DATOS["aberturas"])
    pid = _P2_MAX   # lote de San Diego (2026-12-23): era p2-max-v5-d1
    p6 = next(p for p in aberturas["plantas"] if p["id"] == pid)
    dorm = next(r["id"] for q in _planta05(_DATOS["plantas"], pid)["pisos"].values() for r in q["recintos"]
                if r["tipo"] == "dorm")
    p6["recorridos"].append({"recorrido": "familia", "hacia": "x", "largo_m": 1.0, "pasa_por": [], "cruza": [dorm]})
    assert not _fila(_evaluar(_datos(aberturas=aberturas)), pid)["pasa"]
    base = _fila(_evaluar(), pid)["score"]
    aberturas = copy.deepcopy(_DATOS["aberturas"])
    p6 = next(p for p in aberturas["plantas"] if p["id"] == pid)
    p6["recorridos"] += [{"recorrido": "visitas", "hacia": "x", "largo_m": 1.0, "pasa_por": [],
                          "cruza": ["garaje_1"]}] * 4                          # 4 × 0,06 = 0,24, tope 0,10
    assert _fila(_evaluar(_datos(aberturas=aberturas)), pid)["score"] == pytest.approx(base - 0.10, abs=0.0011)


def test_pesos_sin_fachadas_siguen_validos():
    pesos = copy.deepcopy(_DATOS["pesos"])
    del pesos["pesos"]["fachadas"]
    assert _evaluar(_datos(pesos=pesos))["resumen"]["plantas"] == 12   # vestier V2 (2026-12-24)             # sin lavandería arriba: antes 12
