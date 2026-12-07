import pytest

from programa_34.comun.errores import ErrorValidacion
from programa_34.m4_variantes import modelos
from programa_34.m4_variantes.validacion import validar_catalogo, validar_entradas


def test_ejemplo_carga_sin_errores(programa, catalogo, archivos):
    validar_entradas(programa, catalogo, archivos)
    progs = modelos.programas_viables(programa)
    assert len(progs) == 6
    cat = modelos.catalogo_desde_dict(catalogo)
    alt = cat.alternativas
    assert alt.n_max == 4 and alt.redondeo_area_hash_m2 == 0.5
    assert [f.id for f in alt.fusiones] == [f["id"] for f in catalogo["alternativas"]["fusiones"]]
    assert len(alt.intercambios) == len(catalogo["alternativas"]["intercambios"])
    assert [k for k, _ in alt.implantacion] == list(catalogo["alternativas"]["implantacion"])
    # la escalera se reconoce por su planta en varios pisos, no por su id
    p2 = progs[-1]
    multi = [e for e in p2.espacios if e.varios_pisos]
    assert len(multi) == 1 and multi[0].planta == (1, 2)
    assert all(not e.varios_pisos for e in progs[0].espacios)
    assert set(p2.plantas) == {1, 2}


def test_no_viables_se_ignoran(programa, archivos, catalogo):
    programa["programas"][0]["viable"] = False
    programa["programas"][0]["espacios"] = []        # un no viable no se revisa en detalle
    validar_entradas(programa, catalogo, archivos)
    assert len(modelos.programas_viables(programa)) == 5


def test_alternativas_mal_formadas(catalogo):
    alt = catalogo["alternativas"]
    alt["n_max"] = 0
    alt["fusiones"][0]["tipos"] = ["inexistente", alt["fusiones"][0]["tipos"][1]]
    alt["fusiones"][1]["id"] = alt["fusiones"][0]["id"]
    alt["intercambios"][0]["a"] = alt["intercambios"][0]["de"]
    alt["implantacion"]["social_hacia"] = []
    campos = {f.campo for f in validar_catalogo(catalogo, "cat.yaml")}
    assert {"alternativas.n_max", "alternativas.fusiones[0].tipos", "alternativas.fusiones[1].id",
            "alternativas.intercambios[0]", "alternativas.implantacion.social_hacia"} <= campos


def test_sin_alternativas(catalogo):
    del catalogo["alternativas"]
    fallas = validar_catalogo(catalogo, "cat.yaml")
    assert [f.campo for f in fallas] == ["alternativas"]


def test_junta_todos_los_errores(programa, catalogo, archivos):
    p = programa["programas"][3]
    p["espacios"][0]["tipo"] = "desconocido"
    p["espacios"][1]["planta"] = 7
    p["espacios"][3]["id"] = p["espacios"][2]["id"]
    p["relaciones"].append(["fantasma_1", p["espacios"][0]["id"], "directa"])
    del p["plantas"][2]
    catalogo["alternativas"]["redondeo_area_hash_m2"] = -1
    with pytest.raises(ErrorValidacion) as exc:
        validar_entradas(programa, catalogo, archivos)
    campos = {(f.archivo, f.campo) for f in exc.value.fallas}
    prog = archivos["programa"]
    assert (prog, "programas[3].espacios[0].tipo") in campos
    assert (prog, "programas[3].espacios[1].planta") in campos
    assert (prog, "programas[3].espacios[3].id") in campos
    assert (prog, f"programas[3].relaciones[{len(p['relaciones']) - 1}]") in campos
    assert (prog, "programas[3].plantas") in campos
    assert (archivos["catalogo"], "alternativas.redondeo_area_hash_m2") in campos
    assert "error(es) de validación" in str(exc.value)


def test_perfil_distinto(programa, catalogo, archivos):
    catalogo["perfil"] = "otro"
    with pytest.raises(ErrorValidacion) as exc:
        validar_entradas(programa, catalogo, archivos)
    assert any(f.campo == "perfil" for f in exc.value.fallas)
