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
    assert alt.n_max == 4 and alt.redondeo_area_hash_m2 == 0.5
    assert [f.id for f in alt.fusiones] == [f["id"] for f in alternativas["fusiones"]]
    assert len(alt.intercambios) == len(alternativas["intercambios"])
    assert [k for k, _ in alt.implantacion] == list(alternativas["implantacion"])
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
    alt["n_max"] = 0
    alt["fusiones"][0]["tipos"] = ["inexistente", alt["fusiones"][0]["tipos"][1]]
    alt["fusiones"][1]["id"] = alt["fusiones"][0]["id"]
    alt["intercambios"][0]["a"] = alt["intercambios"][0]["de"]
    alt["implantacion"]["social_hacia"] = []
    campos = {f.campo for f in validar_alternativas(alt, "alt.yaml", catalogo["espacios"])}
    assert {"n_max", "fusiones[0].tipos", "fusiones[1].id",
            "intercambios[0]", "implantacion.social_hacia"} <= campos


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
