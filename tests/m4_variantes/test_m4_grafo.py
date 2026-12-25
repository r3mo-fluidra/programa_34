import copy
import re

from programa_34.m4_variantes import modelos
from programa_34.m4_variantes.grafo import (area_redondeada, clave_grafo, etiqueta, grafo_de_programa,
                                            isomorfos)
from programa_34.m4_variantes.seleccion import deduplicar_programas

from apoyo_m4 import programa_por_id

PASO = 0.5


def _copia(p: dict, nuevo_id: str, puntaje: float) -> dict:
    q = copy.deepcopy(p)
    q["id"] = nuevo_id
    q["puntaje"] = puntaje
    return q


def _renombrar(p: dict, sufijo: str) -> dict:
    """Cambia todos los ids de espacios (el grafo debe seguir siendo el mismo)."""
    q = copy.deepcopy(p)
    mapa = {e["id"]: e["id"] + sufijo for e in q["espacios"]}
    for e in q["espacios"]:
        e["id"] = mapa[e["id"]]
    q["espacios"].reverse()
    q["relaciones"] = [[mapa[b], mapa[a], r] for a, b, r in reversed(q["relaciones"])]
    return q


def test_redondeo_y_etiqueta(programa):
    assert area_redondeada(18.0, PASO) == 18.0
    assert area_redondeada(18.2, PASO) == 18.0
    assert area_redondeada(18.25, PASO) == 18.5
    assert area_redondeada(18.6, PASO) == 18.5
    p2 = modelos.programa_desde_dict(programa_por_id(programa, "p2-opt"))
    escalera = [e for e in p2.espacios if e.varios_pisos]         # programa@4: una fila por piso
    assert [etiqueta(e, PASO).split("|", 1)[1] for e in escalera] == ["8.5|1", "8.5|2"]  # escalera U 8,6 m² (2026-12-23, noche)
    assert all(etiqueta(e, PASO).count("|") == 2 for e in p2.espacios)


def test_claves_del_ejemplo(programa):
    progs = modelos.programas_viables(programa)
    claves = [clave_grafo(grafo_de_programa(p, PASO)) for p in progs]
    assert all(re.fullmatch(r"[0-9a-f]{12}", k) for k in claves)
    assert len(set(claves)) == 6
    conservados, duplicados = deduplicar_programas(progs, PASO)
    assert duplicados == []
    assert [p.puntaje for p, _, _ in conservados] == sorted((p.puntaje for p in progs), reverse=True)


def test_renombrar_ids_no_cambia_la_clave(programa):
    d = programa_por_id(programa, "p2-max")
    a = modelos.programa_desde_dict(d)
    b = modelos.programa_desde_dict(_renombrar(d, "x"))
    ga, gb = grafo_de_programa(a, PASO), grafo_de_programa(b, PASO)
    assert clave_grafo(ga) == clave_grafo(gb)
    assert isomorfos(ga, gb)


def test_dos_programas_iguales_dejan_uno(programa):
    d = programa_por_id(programa, "p2-opt")
    otro = _renombrar(_copia(d, "otro-p2-opt", d["puntaje"] - 1), "b")
    otro["espacios"][0]["area_m2"] += 0.2          # dentro del redondeo a 0,5 m²
    progs = [modelos.programa_desde_dict(x) for x in (otro, d)]
    conservados, duplicados = deduplicar_programas(progs, PASO)
    assert [p.id for p, _, _ in conservados] == [d["id"]]           # queda el de mayor puntaje
    assert duplicados == [{"programa": "otro-p2-opt", "igual_a": d["id"]}]


def test_empate_de_puntaje_gana_id_menor(programa):
    d = programa_por_id(programa, "p1-min")
    progs = [modelos.programa_desde_dict(_copia(d, i, 100.0)) for i in ("zeta", "alfa")]
    conservados, duplicados = deduplicar_programas(progs, PASO)
    assert [p.id for p, _, _ in conservados] == ["alfa"]
    assert duplicados == [{"programa": "zeta", "igual_a": "alfa"}]


def test_area_fuera_del_redondeo_no_es_duplicado(programa):
    d = programa_por_id(programa, "p2-opt")
    otro = _copia(d, "otro", 1.0)
    otro["espacios"][1]["area_m2"] += 1.0
    progs = [modelos.programa_desde_dict(x) for x in (d, otro)]
    _, duplicados = deduplicar_programas(progs, PASO)
    assert duplicados == []


def test_relacion_distinta_no_es_duplicado(programa):
    d = programa_por_id(programa, "p1-opt")
    otro = _copia(d, "otro", 1.0)
    # E2-D7: sin sala en opt, la primera relación ya es indirecta (era [entrada_1, sala_1, directa]): se cambia
    # por otra distinta de la que tenga
    otro["relaciones"][0][2] = "directa" if d["relaciones"][0][2] == "indirecta" else "indirecta"
    progs = [modelos.programa_desde_dict(x) for x in (d, otro)]
    g1, g2 = (grafo_de_programa(p, PASO) for p in progs)
    assert not isomorfos(g1, g2)
    assert deduplicar_programas(progs, PASO)[1] == []


def test_colision_de_hash_sin_isomorfismo(programa):
    """Con un hash simulado que siempre choca, solo el isomorfismo decide."""
    progs = modelos.programas_viables(programa)
    conservados, duplicados = deduplicar_programas(progs, PASO, clave=lambda g: "000000000000")
    assert len(conservados) == 6 and duplicados == []
    d = programa_por_id(programa, "p1-max")
    progs.append(modelos.programa_desde_dict(_copia(d, "copia", 0.0)))
    _, duplicados = deduplicar_programas(progs, PASO, clave=lambda g: "000000000000")
    assert duplicados == [{"programa": "copia", "igual_a": d["id"]}]
