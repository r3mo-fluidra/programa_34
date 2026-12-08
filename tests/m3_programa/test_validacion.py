import pytest

from programa_34.comun.errores import ErrorValidacion
from programa_34.m3_programa import modelos
from programa_34.m3_programa.validacion import validar_catalogo, validar_entradas


def test_ejemplo_carga_sin_errores(brief, envolvente, catalogo, factores, archivos):
    validar_entradas(brief, envolvente, catalogo, factores, archivos)
    cat = modelos.catalogo_desde_dict(catalogo)
    assert len(cat.espacios) == len(catalogo["espacios"])
    # el orden topológico pone cada tipo después de lo que requiere
    orden = cat.orden_topologico
    assert orden.index("dorm_principal") < orden.index("bano_principal")
    assert orden.index("cocina") < orden.index("despensa")


def _mensajes(fallas):
    return "\n".join(str(f) for f in fallas)


def test_ciclo_en_requiere(catalogo):
    catalogo["espacios"]["cocina"]["requiere"] = ["despensa"]   # despensa ya requiere cocina
    fallas = validar_catalogo(catalogo, "cat.yaml")
    texto = _mensajes(fallas)
    assert "sin ciclos" in texto
    assert "cocina" in texto and "despensa" in texto


def test_min_mayor_que_opt(catalogo):
    catalogo["espacios"]["sala"]["area_m2"] = [20.0, 18.0, 26.0]
    fallas = validar_catalogo(catalogo, "cat.yaml")
    assert any(f.campo == "espacios.sala.area_m2" and "min <= opt <= max" in f.esperado for f in fallas)


def test_habitable_bajo_norma(catalogo):
    catalogo["espacios"]["dorm"]["area_m2"] = [5.0, 11.0, 14.0]
    catalogo["espacios"]["dorm"]["lado_min_m"] = 2.0
    fallas = validar_catalogo(catalogo, "cat.yaml")
    campos = {f.campo for f in fallas}
    assert "espacios.dorm.area_m2[0]" in campos
    assert "espacios.dorm.lado_min_m" in campos
    assert all(f.archivo == "cat.yaml" for f in fallas)


def test_junta_todos_los_errores(brief, envolvente, catalogo, factores, archivos):
    catalogo["espacios"]["sala"]["paso"] = "volando"
    catalogo["espacios"]["cocina"]["planta"] = "sotano"
    brief["briefs"][0]["forzar"] = ["estudio"]
    brief["briefs"][0]["excluir"] = ["estudio", "inexistente"]
    del factores["factores"][2]
    with pytest.raises(ErrorValidacion) as exc:
        validar_entradas(brief, envolvente, catalogo, factores, archivos)
    campos = {(f.archivo, f.campo) for f in exc.value.fallas}
    assert (archivos["catalogo"], "espacios.sala.paso") in campos
    assert (archivos["catalogo"], "espacios.cocina.planta") in campos
    assert (archivos["brief"], "briefs[0].forzar / excluir") in campos
    assert (archivos["brief"], "briefs[0].excluir") in campos
    assert (archivos["factores"], "factores.2") in campos
    assert "error(es) de validación" in str(exc.value)


@pytest.mark.parametrize("cual", ["brief", "envolvente", "catalogo", "factores"])
@pytest.mark.parametrize("meta", ["viejo@1", "sin_meta"])
def test_esquema_de_cada_entrada(brief, envolvente, catalogo, factores, archivos, cual, meta):
    """H3: un archivo de otra versión de esquema (o sin `meta`) se rechaza con su campo."""
    d = {"brief": brief, "envolvente": envolvente, "catalogo": catalogo, "factores": factores}[cual]
    if meta == "sin_meta":
        del d["meta"]
    else:
        d["meta"]["esquema"] = meta
    with pytest.raises(ErrorValidacion) as e:
        validar_entradas(brief, envolvente, catalogo, factores, archivos)
    assert [(f.archivo, f.campo.split(".")[0]) for f in e.value.fallas] == [(archivos[cual], "meta")]


@pytest.mark.parametrize("cual", ["catalogo", "factores"])
def test_perfil_ausente_o_distinto(brief, envolvente, catalogo, factores, archivos, cual):
    """NUEVO-6: catálogo y factores deben declarar el mismo perfil que el brief (igual que en el módulo 4)."""
    d = {"catalogo": catalogo, "factores": factores}[cual]
    del d["perfil"]
    with pytest.raises(ErrorValidacion) as e:
        validar_entradas(brief, envolvente, catalogo, factores, archivos)
    assert any(f.archivo == archivos[cual] and f.campo == "perfil" for f in e.value.fallas)
