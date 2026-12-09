import pytest

from programa_34.comun.errores import ErrorValidacion
from programa_34.m4_variantes import modelos
from programa_34.m4_variantes.validacion import validar_alternativas, validar_entradas


def test_ejemplo_carga_sin_errores(programa, catalogo, alternativas, archivos):
    validar_entradas(programa, catalogo, alternativas, archivos)
    progs = modelos.programas_viables(programa)
    assert len(progs) == 6
    cat = modelos.catalogo_desde_dict(catalogo, alternativas)
    alt = cat.alternativas
    assert alt.n_max == alternativas["n_max"] == 6 and alt.redondeo_area_hash_m2 == 0.5
    assert alt.max_cambios == alternativas["max_cambios"]
    assert [f.id for f in alt.fusiones] == [f["id"] for f in alternativas["fusiones"]]
    assert len(alt.intercambios) == len(alternativas["intercambios"])
    assert [(r.tipo, r.a_planta) for r in alt.reubicaciones] == [(r["tipo"], r["a_planta"])
                                                                 for r in alternativas["reubicaciones"]]
    assert [(r.de, r.a, r.max_pasos) for r in alt.recorridos] == [(r["de"], r["a"], r["max_pasos"])
                                                                  for r in alternativas["recorridos"]]
    imp = alternativas["implantacion"]
    assert isinstance(alt.implantacion, modelos.Implantacion)
    assert alt.implantacion.frente == imp["frente"]
    assert alt.implantacion.fijas == tuple(imp["fijas"].items())
    assert [(e.nombre, e.une, list(e.valores)) for e in alt.implantacion.ejes] == [
        (k, e["une"], e["valores"]) for k, e in imp["ejes"].items()]
    div = alternativas["diversidad"]
    assert (alt.umbral_diversidad, alt.peso_rasgos, alt.peso_diversidad, alt.iteraciones_wl) == (
        div["umbral"], div["peso_rasgos"], div["peso_diversidad"], div["iteraciones_wl"])
    assert dict(alt.pesos_puntaje) == alternativas["puntaje"]
    # la escalera se reconoce por su `vertical` (una fila por piso), no por su id
    p2 = progs[-1]
    multi = [e for e in p2.espacios if e.varios_pisos]
    assert [e.planta for e in multi] == [1, 2] and len({e.vertical for e in multi}) == 1
    assert all(not e.varios_pisos for e in progs[0].espacios)
    assert set(p2.plantas) == {1, 2}


def test_no_viables_se_ignoran(programa, archivos, catalogo, alternativas):
    programa["programas"][0]["viable"] = False
    programa["programas"][0]["espacios"] = []        # un no viable no se revisa en detalle
    validar_entradas(programa, catalogo, alternativas, archivos)
    assert len(modelos.programas_viables(programa)) == 5


def test_alternativas_mal_formadas(catalogo, alternativas):
    alt = alternativas
    assert alt["meta"]["esquema"] == "alternativas@3"
    alt["n_max"] = 0
    alt["fusiones"][0]["tipos"] = ["inexistente", alt["fusiones"][0]["tipos"][1]]
    alt["fusiones"][1]["id"] = alt["fusiones"][0]["id"]
    alt["intercambios"][0]["a"] = alt["intercambios"][0]["de"]
    alt["implantacion"]["ejes"]["social_hacia"]["valores"] = []
    campos = {f.campo for f in validar_alternativas(alt, "alt.yaml", catalogo["espacios"])}
    assert {"n_max", "fusiones[0].tipos", "fusiones[1].id",
            "intercambios[0]", "implantacion.ejes.social_hacia"} <= campos


def _reubicaciones(alt, valor):
    alt["reubicaciones"] = valor


def _recorridos(alt, valor):
    alt["recorridos"] = valor


def _fijas(alt, valor):
    alt["implantacion"]["fijas"] = valor


def _eje(alt, valor):
    alt["implantacion"]["ejes"]["social_hacia"] = valor


def _fachadas(alt, valor):
    alt["implantacion"]["fachadas"] = valor


def _raiz(campo):
    def poner(alt, valor):
        alt[campo] = valor
    return poner


@pytest.mark.parametrize("poner, valor, campo", [
    # reubicaciones: tipo del catálogo, una vez, a un piso >= 1, y no un tipo que ocupa todas las plantas
    (_reubicaciones, "no es lista", "reubicaciones"),
    (_reubicaciones, [{"tipo": "inexistente", "a_planta": 1}], "reubicaciones[0]"),
    (_reubicaciones, [{"tipo": "lavanderia", "a_planta": 0}], "reubicaciones[0]"),
    (_reubicaciones, [{"tipo": "lavanderia", "a_planta": 2}, {"tipo": "lavanderia", "a_planta": 1}],
     "reubicaciones[1]"),
    (_reubicaciones, [{"tipo": "escalera", "a_planta": 2}], "reubicaciones[0].tipo"),
    # recorridos: dos tipos distintos del catálogo y max_pasos entero >= 1
    (_recorridos, {"de": "garaje"}, "recorridos"),
    (_recorridos, [{"de": "garaje", "a": "garaje", "max_pasos": 2}], "recorridos[0]"),
    (_recorridos, [{"de": "garaje", "a": "inexistente", "max_pasos": 2}], "recorridos[0]"),
    (_recorridos, [{"de": "garaje", "a": "cocina", "max_pasos": 0}], "recorridos[0]"),
    (_recorridos, [{"de": "garaje", "a": "cocina", "max_pasos": 1.5}], "recorridos[0]"),
    # implantación: fachadas, fijas y ejes
    (_fachadas, [], "implantacion.fachadas"),
    (_fachadas, ["via", "via"], "implantacion.fachadas"),
    (_fijas, ["entrada"], "implantacion.fijas"),
    (_fijas, {"entrada": "luna"}, "implantacion.fijas.entrada"),
    (_fijas, {"inexistente": "via"}, "implantacion.fijas.inexistente"),
    (_eje, {"une": "inexistente", "valores": ["via"]}, "implantacion.ejes.social_hacia"),
    (_eje, {"une": "estar", "valores": ["luna"]}, "implantacion.ejes.social_hacia"),
    (_eje, {"une": "estar", "valores": ["via", "via"]}, "implantacion.ejes.social_hacia"),
    (_eje, ["via", "fondo"], "implantacion.ejes.social_hacia"),            # formato de alternativas@1
    # diversidad
    (_raiz("diversidad"), {"umbral": -0.1}, "diversidad"),
    (_raiz("diversidad"), {"peso_rasgos": -1}, "diversidad"),
    (_raiz("diversidad"), {"peso_diversidad": 1.5}, "diversidad"),
    (_raiz("diversidad"), {"iteraciones_wl": 0}, "diversidad"),
    (_raiz("diversidad"), {"iteraciones_wl": 2.5}, "diversidad"),
    (_raiz("diversidad"), "alta", "diversidad"),
    # puntaje: pesos >= 0 de afinidad, privacidad y area que suman 1
    (_raiz("puntaje"), {"afinidad": 0.5, "privacidad": 0.25, "area": 0.5}, "puntaje"),
    (_raiz("puntaje"), {"afinidad": 0.5, "privacidad": 0.25}, "puntaje"),
    (_raiz("puntaje"), {"afinidad": 1.25, "privacidad": -0.25}, "puntaje"),
    (_raiz("puntaje"), {"afinidad": 0.5, "belleza": 0.5}, "puntaje"),
    (_raiz("puntaje"), {}, "puntaje"),
    # parámetros numéricos con rango
    (_raiz("max_cambios"), 0, "max_cambios"),
    (_raiz("descuento_fusion_pct"), 50, "descuento_fusion_pct"),
    (_raiz("proporcion_max_fusion"), 0.5, "proporcion_max_fusion"),
    (_raiz("equivalencia_util_pct"), "tres", "equivalencia_util_pct"),
])
def test_alternativas_2_campos_nuevos_mal_formados(catalogo, alternativas, poner, valor, campo):
    assert validar_alternativas(alternativas, "alt.yaml", catalogo["espacios"]) == []
    poner(alternativas, valor)
    campos = [f.campo for f in validar_alternativas(alternativas, "alt.yaml", catalogo["espacios"])]
    seccion = campo.split(".")[0].split("[")[0]
    # la falla esperada y ninguna fuera de su sección (unas fachadas inválidas invalidan también fijas y ejes)
    assert campo in campos and all(c.startswith(seccion) for c in campos)


def test_puntaje_que_suma_1_con_otros_pesos_es_valido(catalogo, alternativas):
    alternativas["puntaje"] = {"afinidad": 0.2, "privacidad": 0.3, "implantacion": 0.5}
    assert validar_alternativas(alternativas, "alt.yaml", catalogo["espacios"]) == []
    alternativas["puntaje"] = {"afinidad": 1}
    assert validar_alternativas(alternativas, "alt.yaml", catalogo["espacios"]) == []


def test_alternativas_no_es_un_mapa(catalogo):
    fallas = validar_alternativas(["no", "es", "mapa"], "alt.yaml", catalogo["espacios"])
    assert [f.campo for f in fallas] == ["(raíz)"]


def test_junta_todos_los_errores(programa, catalogo, alternativas, archivos):
    p = programa["programas"][3]
    p["espacios"][0]["tipo"] = "desconocido"
    p["espacios"][1]["planta"] = 7
    p["espacios"][3]["id"] = p["espacios"][2]["id"]
    p["relaciones"].append(["fantasma_1", p["espacios"][0]["id"], "directa"])
    del p["plantas"][2]
    alternativas["redondeo_area_hash_m2"] = -1
    with pytest.raises(ErrorValidacion) as exc:
        validar_entradas(programa, catalogo, alternativas, archivos)
    campos = {(f.archivo, f.campo) for f in exc.value.fallas}
    prog = archivos["programa"]
    assert (prog, "programas[3].espacios[0].tipo") in campos
    assert (prog, "programas[3].espacios[1].planta") in campos
    assert (prog, "programas[3].espacios[3].id") in campos
    assert (prog, f"programas[3].relaciones[{len(p['relaciones']) - 1}]") in campos
    assert (prog, "programas[3].plantas") in campos
    assert (archivos["alternativas"], "redondeo_area_hash_m2") in campos
    assert "error(es) de validación" in str(exc.value)


@pytest.mark.parametrize("cual", ["catalogo", "alternativas"])
def test_perfil_distinto(programa, catalogo, alternativas, archivos, cual):
    {"catalogo": catalogo, "alternativas": alternativas}[cual]["perfil"] = "otro"
    with pytest.raises(ErrorValidacion) as exc:
        validar_entradas(programa, catalogo, alternativas, archivos)
    assert any(f.campo == "perfil" and f.archivo == archivos[cual] for f in exc.value.fallas)


def test_alternativas_sin_fusion_universal_es_error(catalogo, alternativas):
    """Sin una fusión de tipos que siempre están en el núcleo, algún programa podría quedar sin variedad (M4-6).

    Las universales del perfil son cocina_comedor, lavanderia_mudroom y suite; se dejan solo las fusiones con sala
    (opcional con hijos) o sala_familiar (solo con hijos), que no entran en todo programa."""
    assert validar_alternativas(alternativas, "alt", catalogo["espacios"]) == []
    alternativas["fusiones"] = [f for f in alternativas["fusiones"] if {"sala", "sala_familiar"} & set(f["tipos"])]
    assert alternativas["fusiones"]
    campos = [x.campo for x in validar_alternativas(alternativas, "alt", catalogo["espacios"])]
    assert campos == ["fusiones"]


def test_programa_4_rechaza_planta_en_lista(programa, catalogo, alternativas, archivos):
    p = next(x for x in programa["programas"] if x["viable"] and x["pisos"] == 2)
    p["espacios"][0]["planta"] = [1, 2]
    with pytest.raises(ErrorValidacion) as e:
        validar_entradas(programa, catalogo, alternativas, archivos)
    assert any(f.campo.endswith(".planta") for f in e.value.fallas)


@pytest.mark.parametrize("campo, valor", [("max_cambios", 2.5), ("max_cambios", 0), ("max_cambios", True),
                                          ("pisos", {"proporcion_min": 1.5}), ("pisos", {"proporcion_objetivo": 0}),
                                          ("pisos", {"otra": 1}), ("puntaje", {"banda": 1.0})])
def test_parametros_invalidos(catalogo, alternativas, campo, valor):
    """max_cambios es un entero; `pisos` (D14) y los componentes del puntaje (D13) se validan."""
    alternativas[campo] = valor
    fallas = validar_alternativas(alternativas, "alternativas.yaml", catalogo["espacios"])
    assert [f.campo for f in fallas] == [campo]


@pytest.mark.parametrize("valor", [["no_existe"], "bano", ["bano", "bano"]])
def test_humedos_invalidos(catalogo, alternativas, valor):
    alternativas["humedos"] = valor
    assert [f.campo for f in validar_alternativas(alternativas, "alternativas.yaml", catalogo["espacios"])] == ["humedos"]


@pytest.mark.parametrize("valor", [0, 1.5, "0.8", None])
def test_factor_util_invalido(programa, catalogo, alternativas, archivos, valor):
    programa["programas"][0]["factor_util"] = valor
    with pytest.raises(ErrorValidacion) as e:
        validar_entradas(programa, catalogo, alternativas, archivos)
    assert [f.campo for f in e.value.fallas] == ["programas[0].factor_util"]
