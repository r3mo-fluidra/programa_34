"""Meta v1 (doc/meta_v1.md) como pruebas: la meta se cumple cuando todo este archivo pasa.

Corre los módulos 3 y 4 en memoria sobre las entradas del repo (no lee los 03/04 versionados) y,
para M3-5 y M4-6, sobre una muestra de briefs que barre los campos del brief.
"""
import copy
import itertools
from functools import lru_cache
from pathlib import Path

import pytest

from programa_34.comun.meta import entradas_desde
from programa_34.comun.yaml_io import cargar
from programa_34.m3_programa.motor import generar_programa
from programa_34.m4_variantes.motor import generar_variantes

RAIZ = Path(__file__).resolve().parents[2]
RUTAS = {
    "brief": "proyectos/ejemplo/00_brief.yaml",
    "envolvente": "proyectos/ejemplo/02_envolvente.yaml",
    "catalogo": "datos/perfiles/california/catalogo_espacios.yaml",
    "factores": "datos/perfiles/california/factores.yaml",
    "alternativas": "datos/perfiles/california/alternativas.yaml",
}
CRUDOS = {k: (RAIZ / v).read_bytes() for k, v in RUTAS.items()}
DATOS = {k: cargar(v) for k, v in CRUDOS.items()}

POSITIVAS = {"directa", "indirecta"}
ESTARES = {"sala", "sala_familiar", "loft"}           # espacios de estar del perfil california
ALMACENAJE_Y_TRANSICION = ("despensa", "closet_abrigos", "closet_blancos", "mudroom")

# M3-4. Banda de mercado (California) para el área ÓPTIMA de cada tipo, y rango aceptable para
# cualquier área que salga en un programa. Independiente del catálogo (fuente: crítica arquitectónica
# del 2026-12-08). Garaje: por plaza. Escalera: por planta.
BANDA_OPT = {
    "entrada": (3.5, 6), "sala": (16, 22), "sala_familiar": (19, 26), "comedor": (11, 14),
    "cocina": (13, 18), "despensa": (2, 3), "lavanderia": (4, 6), "mudroom": (3, 5),
    "cuarto_maquinas": (1.5, 2), "dorm_principal": (17, 22), "bano_principal": (8, 11), "vestier": (4.5, 7),
    "dorm": (11.5, 14), "bano": (4.5, 5.5), "medio_bano": (2, 2.8), "escalera": (5.5, 7),
    "garaje": (19, 22.5), "estudio": (9, 12), "dorm_huespedes": (11, 13), "loft": (12, 18),
    "closet_abrigos": (0.8, 1.2), "closet_blancos": (0.8, 1.2),
}
RANGO = {
    "entrada": (2.5, 8), "sala": (14, 30), "sala_familiar": (16, 35), "comedor": (9, 18), "cocina": (9, 22),
    "despensa": (1, 5), "lavanderia": (3, 7.5), "mudroom": (2.5, 6), "cuarto_maquinas": (1, 3),
    "dorm_principal": (13, 28), "bano_principal": (5, 14), "vestier": (2.5, 9), "dorm": (9.3, 16),
    "bano": (3.7, 7), "medio_bano": (1.8, 3.5), "escalera": (4.5, 9), "garaje": (18, 28), "estudio": (8, 14),
    "dorm_huespedes": (10, 16), "loft": (9, 25), "closet_abrigos": (0.5, 1.5), "closet_blancos": (0.5, 1.5),
}


def correr(brief: dict) -> tuple[dict, dict]:
    """(03, 04) en memoria para un brief (dict completo de 00_brief.yaml)."""
    ent3 = entradas_desde({k: RUTAS[k] for k in ("brief", "envolvente", "catalogo", "factores")}, CRUDOS)
    p3 = generar_programa(brief, DATOS["envolvente"], DATOS["catalogo"], DATOS["factores"], "meta", ent3)
    ent4 = {"programa": {"archivo": "03_programa.yaml", "sha256_12": "0" * 12},
            **entradas_desde({k: RUTAS[k] for k in ("catalogo", "alternativas")}, CRUDOS)}
    return p3, generar_variantes(p3, DATOS["catalogo"], DATOS["alternativas"], "meta", ent4)


@lru_cache(maxsize=None)
def ejemplo() -> tuple[dict, dict]:
    return correr(DATOS["brief"])


def _brief_con(campos: dict, bid: str) -> dict:
    b = copy.deepcopy(DATOS["brief"])
    base = copy.deepcopy(b["briefs"][0])
    base["campos"].update(campos)
    base["id"] = bid
    base["origen"] = {k: "default" for k in base["campos"]}
    b["briefs"] = [base]
    return b


# Muestra de briefs: barrido completo de los campos que cambian el programa (192 combinaciones).
EJES = {"adultos": [1, 2], "hijos": [0, 1, 3], "mayores": [0, 1], "vehiculos": [0, 1, 2, 3],
        "teletrabajo": [0, 1], "visitas": [0, 1], "movilidad_reducida": [0]}


@lru_cache(maxsize=None)
def barrido() -> tuple:
    salidas = []
    for vals in itertools.product(*EJES.values()):
        campos = dict(zip(EJES, vals))
        salidas.append((campos, *correr(_brief_con(campos, "b" + "".join(map(str, vals))))))
    return tuple(salidas)


def viables(p3: dict) -> list[dict]:
    return [p for p in p3["programas"] if p["viable"]]


def _todos_los_programas():
    yield from viables(ejemplo()[0])
    for _, p3, _ in barrido():
        yield from viables(p3)


def _area(e: dict) -> float:
    return e["area_m2"] / e["unidades"]


# --- m3 -----------------------------------------------------------------------------------

def test_m3_1_garaje_unico_por_grupo_de_plazas():
    for campos, p3, _ in barrido():
        for p in viables(p3):
            garajes = [e for e in p["espacios"] if e.get("cuenta_como") == "parqueadero"]
            if campos["vehiculos"] == 0:
                assert not garajes, p["id"]
                continue
            assert len(garajes) == 1, (p["id"], [g["id"] for g in garajes])
            assert garajes[0]["unidades"] == campos["vehiculos"], p["id"]


def test_m3_1_lo_no_util_baja_a_su_minimo_si_el_lote_limita():
    """Cuando limita la huella, el garaje (ocupa huella) cede área antes que lo útil. Con el FAR o el tope del
    brief el garaje no compite con lo útil, y achicarlo no ganaría nada (v1.1: el reintento exige ganancia)."""
    minimo = DATOS["catalogo"]["espacios"]["garaje"]["area_m2"][0]
    limitados = [p for p in _todos_los_programas()
                 if p["alcance_banda_pct"] < 100 and any("limitado por la huella" in a for a in p["advertencias"])]
    assert limitados, "el ejemplo debe tener al menos un programa limitado por el lote"
    for p in limitados:
        for g in (e for e in p["espacios"] if e.get("cuenta_como") == "parqueadero"):
            assert g["area_m2"] == pytest.approx(minimo * g["unidades"]), p["id"]


def test_m3_2_forma_uniforme_y_escalera_por_planta():
    for p in _todos_los_programas():
        claves = {tuple(e) for e in p["espacios"]}
        assert len(claves) == 1, (p["id"], claves)
        for e in p["espacios"]:
            assert isinstance(e["planta"], int), (p["id"], e["id"])
        verticales = {}
        for e in p["espacios"]:
            if e["vertical"] is not None:
                verticales.setdefault(e["vertical"], []).append(e["planta"])
        for v, plantas in verticales.items():
            assert sorted(plantas) == list(range(1, p["pisos"] + 1)), (p["id"], v)
        assert bool(verticales) == (p["pisos"] > 1), p["id"]


def test_m3_3_advertencia_de_alcance_con_causa_y_m2():
    for p in _todos_los_programas():
        avisos = [a for a in p["advertencias"] if a.startswith("alcance")]
        if p["alcance_banda_pct"] < 100:
            assert len(avisos) == 1, p["id"]
            assert any(c in avisos[0] for c in ("huella", "FAR", "tope del brief")), avisos[0]
            assert "m²" in avisos[0], avisos[0]
        else:
            assert not avisos, p["id"]


def test_m3_4_area_optima_del_catalogo_en_la_banda_de_mercado():
    fuera = {}
    for t, e in DATOS["catalogo"]["espacios"].items():
        lo, hi = BANDA_OPT[t]
        if not lo <= e["area_m2"][1] <= hi:
            fuera[t] = (e["area_m2"][1], (lo, hi))
    assert not fuera, fuera


def test_m3_4_areas_de_salida_en_el_rango_aceptable():
    for p in _todos_los_programas():
        for e in p["espacios"]:
            lo, hi = RANGO[e["tipo"]]
            assert lo - 1e-9 <= _area(e) <= hi + 1e-9, (p["id"], e["id"], _area(e))


def _componentes(nodos: set, aristas: list) -> int:
    padre = {n: n for n in nodos}

    def raiz(n):
        while padre[n] != n:
            padre[n] = padre[padre[n]]
            n = padre[n]
        return n
    for a, b in aristas:
        padre[raiz(a)] = raiz(b)
    return len({raiz(n) for n in nodos})


def _revisar_relaciones(pid: str, espacios: list, relaciones: list, pisos: int) -> None:
    planta = {e["id"]: e["planta"] for e in espacios}
    vertical = {e["id"]: e["vertical"] for e in espacios}
    pares = [frozenset(r[:2]) for r in relaciones]
    assert len(pares) == len(set(pares)), (pid, "pares repetidos")
    for a, b, rel in relaciones:
        if planta[a] != planta[b]:
            assert vertical[a] is not None and vertical[a] == vertical[b], (pid, a, b, rel)
    for piso in range(1, pisos + 1):
        nodos = {i for i, pl in planta.items() if pl == piso}
        aristas = [(a, b) for a, b, rel in relaciones if rel in POSITIVAS and a in nodos and b in nodos]
        assert _componentes(nodos, aristas) == 1, (pid, piso, "el grafo positivo de la planta no es conexo")


def test_m3_5_relaciones_conexas_por_planta_y_solo_la_escalera_entre_plantas():
    for p in _todos_los_programas():
        _revisar_relaciones(p["id"], p["espacios"], p["relaciones"], p["pisos"])


def test_m3_6_cocina_en_zona_social():
    assert DATOS["catalogo"]["espacios"]["cocina"]["zona"] == "social"


def test_m3_7_jerarquia_social():
    for campos, p3, _ in barrido():
        for p in viables(p3):
            tipos = {e["tipo"] for e in p["espacios"]}
            estares = tipos & ESTARES
            assert estares, (p["id"], "sin estar")
            assert ("sala_familiar" if campos["hijos"] >= 1 else "sala") in tipos, p["id"]
            if p["construida_m2"] < 200:
                assert len(estares) <= 2, (p["id"], estares)


def test_m3_8_almacenaje_y_mudroom_en_el_nucleo():
    for p in _todos_los_programas():
        tipos = {e["tipo"] for e in p["espacios"]}
        assert set(ALMACENAJE_Y_TRANSICION) <= tipos, (p["id"], set(ALMACENAJE_Y_TRANSICION) - tipos)


# --- m4 -----------------------------------------------------------------------------------

def _por_programa(p4: dict) -> dict:
    por = {}
    for v in p4["variantes"]:
        por.setdefault(v["programa"], []).append(v)
    return por


def _firma(v: dict) -> frozenset:
    return frozenset(c["alternativa"] for c in v["cambios"])


def test_m4_1_al_menos_tres_distribuciones_por_programa_del_ejemplo():
    p3, p4 = ejemplo()
    por = _por_programa(p4)
    for p in viables(p3):
        vs = por[p["id"]]
        assert len({v["clave_grafo"] for v in vs}) >= 3, p["id"]
        assert len({_firma(v) for v in vs}) == len({v["clave_grafo"] for v in vs}), p["id"]


def _ids_alternativas() -> set:
    a = DATOS["alternativas"]
    return {f["id"] for f in a["fusiones"]} | {f"{x['de']}->{x['a']}" for x in a["intercambios"]}


def test_m4_2_cada_alternativa_se_usa_en_el_ejemplo():
    usadas = {c["alternativa"] for v in ejemplo()[1]["variantes"] for c in v["cambios"]}
    assert _ids_alternativas() <= usadas, _ids_alternativas() - usadas


def test_m4_3_cada_variante_es_autocontenida():
    p3, p4 = ejemplo()
    pisos = {p["id"]: p["pisos"] for p in viables(p3)}
    for v in p4["variantes"]:
        ids = {e["id"] for e in v["espacios"]}
        assert len(ids) == len(v["espacios"]), v["id"]
        for a, b, _ in v["relaciones"]:
            assert a in ids and b in ids, (v["id"], a, b)
        for c in v["cambios"]:
            if "fusionar" in c:
                assert c["en"] in ids and not set(c["fusionar"]) & ids, (v["id"], c)
            else:
                assert c["por"] in ids and c["intercambiar"] not in ids, (v["id"], c)
        _revisar_relaciones(v["id"], v["espacios"], v["relaciones"], pisos[v["programa"]])


def test_m4_4_sin_campos_redundantes():
    for v in ejemplo()[1]["variantes"]:
        assert not set(v.get("rasgos", {})) & set(v["implantacion"]), v["id"]


def test_m4_5_fusiones_son_tipologias_reales():
    fus = {f["id"]: set(f["tipos"]) for f in DATOS["alternativas"]["fusiones"]}
    assert fus["great_room"] == {"cocina", "comedor", "sala_familiar"}
    assert fus["cocina_comedor"] == {"cocina", "comedor"}
    assert fus["planta_abierta"] == {"cocina", "comedor", "sala"}


def test_m4_6_toda_programa_viable_recibe_al_menos_dos_distribuciones():
    sin_variedad = []
    for campos, p3, p4 in barrido():
        por = _por_programa(p4)
        for p in viables(p3):
            if len({v["clave_grafo"] for v in por.get(p["id"], [])}) < 2:
                sin_variedad.append(p["id"])
    assert not sin_variedad, sin_variedad[:10]


# --- meta v1.1 (segunda crítica del 2026-12-08) --------------------------------------------

def _cubiertos(v: dict) -> set:
    """Tipos que cumple una variante: los suyos y los que absorbió cada fusión."""
    tipos = {e["tipo"] for e in v["espacios"]}
    return tipos | {t for c in v["cambios"] if "cubre" in c for t in c["cubre"]}


def test_m3_9_lo_que_pide_el_brief_esta_en_todos_los_niveles():
    for campos, p3, _ in barrido():
        for p in viables(p3):
            tipos = {e["tipo"] for e in p["espacios"]}
            if campos["teletrabajo"] >= 1:
                assert "estudio" in tipos, p["id"]
            if campos["visitas"] >= 1:
                assert "dorm_huespedes" in tipos, p["id"]


def test_m3_10_banos_cocina_y_garaje_coherentes():
    cat = DATOS["catalogo"]["espacios"]
    assert cat["cocina"]["paso"] == "atravesable"
    assert cat["estudio"]["lado_min_m"] >= cat["dorm_huespedes"]["lado_min_m"]   # el cuarto flex es convertible
    for p in _todos_los_programas():
        tipos = [e["tipo"] for e in p["espacios"]]
        if p["pisos"] == 1:
            assert "medio_bano" not in tipos, p["id"]
        for g in (e for e in p["espacios"] if e.get("cuenta_como") == "parqueadero"):
            ancho = cat["garaje"]["lado_min_m"] * g["unidades"]               # plazas lado a lado
            assert g["lado_min_m"] == pytest.approx(min(ancho, g["area_m2"] / ancho), abs=0.051), p["id"]


def test_m4_7_cada_variante_conserva_un_estar_y_lo_que_pide_el_brief():
    for _, p3, p4 in [(None, *ejemplo()), *barrido()]:
        programas = {p["id"]: p for p in viables(p3)}
        for v in p4["variantes"]:
            p = programas[v["programa"]]
            cubiertos = _cubiertos(v)
            assert cubiertos & ESTARES, (v["id"], "sin estar")
            nucleo = {e["tipo"] for e in p["espacios"]} - set(p["opcionales_elegidos"])
            assert nucleo <= cubiertos, (v["id"], nucleo - cubiertos)


def test_m4_8_hay_variedad_fuera_de_la_zona_social():
    p3, p4 = ejemplo()
    zonas = {}
    for v in p4["variantes"]:
        por_id = {e["id"]: e["zona"] for e in v["espacios"]}
        for c in v["cambios"]:
            nuevo = c.get("en") or c.get("por")
            if por_id[nuevo] != "social":
                zonas.setdefault(v["programa"], set()).add(por_id[nuevo])
    sin = [p["id"] for p in viables(p3) if p["id"] not in zonas]
    assert not sin, sin


def test_m4_6_sin_variedad_no_depende_de_n_max():
    alt = copy.deepcopy(DATOS["alternativas"])
    alt["n_max"] = 1
    p3, _ = ejemplo()
    ent4 = {"programa": {"archivo": "03_programa.yaml", "sha256_12": "0" * 12},
            **entradas_desde({k: RUTAS[k] for k in ("catalogo", "alternativas")}, CRUDOS)}
    p4 = generar_variantes(p3, DATOS["catalogo"], alt, "meta", ent4)
    assert not [a for a in p4["advertencias"] if "sin variedad" in a]
