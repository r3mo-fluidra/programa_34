"""Meta v1 (doc/meta_v1.md) como pruebas: la meta se cumple cuando todo este archivo pasa.

Corre los módulos 3 y 4 en memoria sobre las entradas del repo (no lee los 03/04 versionados) y,
para M3-5 y M4-6, sobre una muestra de briefs que barre los campos del brief.
"""
import copy
import itertools
import os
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
    "dorm": (11.5, 14), "bano": (4.5, 5.5), "medio_bano": (2, 2.8), "escalera": (5.5, 9),   # U con descanso: 2,4 × 3,6 m = 8,6 m² (2026-12-23, noche); era 7 (recta)
   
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


def correr3(brief: dict) -> dict:
    """03 en memoria para un brief (dict completo de 00_brief.yaml)."""
    ent3 = entradas_desde({k: RUTAS[k] for k in ("brief", "envolvente", "catalogo", "factores")}, CRUDOS)
    return generar_programa(brief, DATOS["envolvente"], DATOS["catalogo"], DATOS["factores"], "meta", ent3)


def correr4(p3: dict) -> dict:
    ent4 = {"programa": {"archivo": "03_programa.yaml", "sha256_12": "0" * 12},
            **entradas_desde({k: RUTAS[k] for k in ("envolvente", "catalogo", "alternativas")}, CRUDOS)}
    return generar_variantes(p3, DATOS["catalogo"], DATOS["alternativas"], "meta", ent4,
                             envolvente=DATOS["envolvente"])


def correr(brief: dict) -> tuple[dict, dict]:
    """(03, 04) en memoria para un brief."""
    p3 = correr3(brief)
    return p3, correr4(p3)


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
    """(campos, 03) de todo el barrido: el módulo 3 es rápido."""
    salidas = []
    for vals in itertools.product(*EJES.values()):
        campos = dict(zip(EJES, vals))
        salidas.append((campos, correr3(_brief_con(campos, "b" + "".join(map(str, vals))))))
    return tuple(salidas)


# El módulo 4 se barre sobre una muestra (32 de 192: con y sin hijos y autos, 2 adultos); META_BARRIDO=completo la amplía.
_MUESTRA_M4 = {"hijos": {0, 3}, "vehiculos": {0, 2}, "adultos": {2}}


@lru_cache(maxsize=None)
def barrido4() -> tuple:
    """(campos, 03, 04) del barrido del módulo 4."""
    completo = os.environ.get("META_BARRIDO") == "completo"
    return tuple((c, p3, correr4(p3)) for c, p3 in barrido()
                 if completo or all(c[k] in v for k, v in _MUESTRA_M4.items()))


def viables(p3: dict) -> list[dict]:
    return [p for p in p3["programas"] if p["viable"]]


def _todos_los_programas():
    yield from viables(ejemplo()[0])
    for _, p3 in barrido():
        yield from viables(p3)


def _area(e: dict) -> float:
    return e["area_m2"] / e["unidades"]


# --- m3 -----------------------------------------------------------------------------------

def test_m3_1_garaje_unico_por_grupo_de_plazas():
    for campos, p3 in barrido():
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
    for campos, p3 in barrido():
        for p in viables(p3):
            tipos = {e["tipo"] for e in p["espacios"]}
            estares = tipos & ESTARES
            assert estares, (p["id"], "sin estar")
            assert ("sala_familiar" if campos["hijos"] >= 1 else "sala") in tipos, p["id"]
            if p["construida_m2"] < 200:
                assert len(estares) <= 2, (p["id"], estares)


def test_m3_8_almacenaje_y_mudroom_en_el_nucleo():
    """M3-8 revisada por E2-D7 (doc/e1_e2_referencias.md): los closets y el mudroom siguen en el núcleo; la
    despensa sale del núcleo y es un opcional de prioridad alta, que no está en min y entra desde opt."""
    nucleo = tuple(t for t in ALMACENAJE_Y_TRANSICION if t != "despensa")
    despensa = DATOS["catalogo"]["espacios"]["despensa"]
    umbral = DATOS["catalogo"]["parametros"]["umbral_prioridad"]
    assert despensa["nucleo"] is False and despensa["prioridad"] >= umbral["opt"]
    for p in _todos_los_programas():
        tipos = {e["tipo"] for e in p["espacios"]}
        assert set(nucleo) <= tipos, (p["id"], set(nucleo) - tipos)
        # E2-D7: la despensa entra como opcional elegido, solo desde opt
        assert ("despensa" in tipos) == (p["nivel"] != "min"), p["id"]
        assert ("despensa" in tipos) == ("despensa" in (p["opcionales_elegidos"] or [])), p["id"]


# --- m4 -----------------------------------------------------------------------------------

def _por_programa(p4: dict) -> dict:
    por = {}
    for v in p4["variantes"]:
        por.setdefault(v["programa"], []).append(v)
    return por


def _firma(v: dict) -> tuple:
    """Decisiones de la variante: alternativas aplicadas e implantación."""
    return frozenset(c["alternativa"] for c in v["cambios"]), tuple(sorted(v["implantacion"].items(), key=str))


def _final(v: dict, i: str) -> str:
    """Id con el que queda un espacio en la variante: si una fusión posterior lo absorbió, el de la fusión."""
    for c in v["cambios"]:
        if "fusionar" in c and i in c["fusionar"]:
            i = c["en"]
    return i


def con_variantes(p3: dict, p4: dict) -> list[dict]:
    """Programas viables que generan variantes: los (casi) duplicados de otro no generan (D9)."""
    dup = {d["programa"] for d in p4["duplicados"] if "programa" in d}
    return [p for p in viables(p3) if p["id"] not in dup]


def test_m4_1_al_menos_tres_distribuciones_por_programa_del_ejemplo():
    p3, p4 = ejemplo()
    por = _por_programa(p4)
    for p in con_variantes(p3, p4):
        vs = por[p["id"]]
        assert len({v["clave_grafo"] for v in vs}) >= 3, p["id"]
        assert len({_firma(v) for v in vs}) == len(vs) == len({v["clave_grafo"] for v in vs}), p["id"]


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
            elif "reubicar" in c:
                assert {_final(v, i) for i in c["reubicar"]} <= ids, (v["id"], c)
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


@pytest.mark.lento
def test_m4_6_toda_programa_viable_recibe_al_menos_dos_distribuciones():
    sin_variedad = []
    for campos, p3, p4 in barrido4():
        por = _por_programa(p4)
        for p in con_variantes(p3, p4):
            if len({v["clave_grafo"] for v in por.get(p["id"], [])}) < 2:
                sin_variedad.append(p["id"])
    assert not sin_variedad, sin_variedad[:10]


# --- meta v1.1 (segunda crítica del 2026-12-08) --------------------------------------------

def _cubiertos(v: dict) -> set:
    """Tipos que cumple una variante: los suyos y los que absorbió cada fusión."""
    tipos = {e["tipo"] for e in v["espacios"]}
    return tipos | {t for c in v["cambios"] if "cubre" in c for t in c["cubre"]}


def test_m3_9_lo_que_pide_el_brief_esta_en_todos_los_niveles():
    for campos, p3 in barrido():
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


@pytest.mark.lento
def test_m4_7_cada_variante_conserva_un_estar_y_lo_que_pide_el_brief():
    for _, p3, p4 in [(None, *ejemplo()), *barrido4()]:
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
            for nuevo in c.get("reubicar") or [c.get("en") or c.get("por")]:
                nuevo = _final(v, nuevo)
                if por_id[nuevo] != "social":
                    zonas.setdefault(v["programa"], set()).add(por_id[nuevo])
    sin = [p["id"] for p in con_variantes(p3, p4) if p["id"] not in zonas]
    assert not sin, sin


def test_m4_6_sin_variedad_no_depende_de_n_max():
    alt = copy.deepcopy(DATOS["alternativas"])
    alt["n_max"] = 1
    p3, _ = ejemplo()
    ent4 = {"programa": {"archivo": "03_programa.yaml", "sha256_12": "0" * 12},
            **entradas_desde({k: RUTAS[k] for k in ("catalogo", "alternativas")}, CRUDOS)}
    p4 = generar_variantes(p3, DATOS["catalogo"], alt, "meta", ent4)
    assert not [a for a in p4["advertencias"] if "sin variedad" in a]


# --- meta v2 del módulo 4 (decisiones D1–D11, 2026-12-08) -------------------------------

def _todas_las_variantes():
    p3, p4 = ejemplo()
    yield p3, p4
    for _, q3, q4 in barrido4():
        yield q3, q4


class _E:
    """Fila de espacio del 04 con la interfaz que usa programa_34.m4_variantes.evaluacion."""

    def __init__(self, d: dict, cubre=()):
        self.id, self.tipo, self.zona, self.planta = d["id"], d["tipo"], d["zona"], d["planta"]
        self.tipos_cubiertos = tuple(cubre) or (d["tipo"],)


def _espacios(v: dict) -> list:
    cubre = {c["en"]: c["cubre"] for c in v["cambios"] if "en" in c}
    return [_E(e, cubre.get(e["id"], ())) for e in v["espacios"]]


def _bfs(origenes: set, vecinos: dict) -> dict:
    """Pasos mínimos desde `origenes` (BFS propio: no usa el código del módulo 4)."""
    dist, frente = dict.fromkeys(origenes, 0), list(origenes)
    while frente:
        sig = []
        for n in frente:
            for m in vecinos.get(n, ()):
                if m not in dist:
                    dist[m] = dist[n] + 1
                    sig.append(m)
        frente = sig
    return dist


def _vecinos(aristas) -> dict:
    v: dict = {}
    for a, b in aristas:
        v.setdefault(a, set()).add(b)
        v.setdefault(b, set()).add(a)
    return v


def _cubre(v: dict) -> dict:
    """id final -> tipos que cubre (una fusión cubre los de sus partes)."""
    cubre = {e["id"]: {e["tipo"]} for e in v["espacios"]}
    for c in v["cambios"]:
        if "en" in c:
            cubre[c["en"]] = set(c["cubre"])
    return cubre


@pytest.mark.lento
def test_m4_9_reglas_duras_planaridad_conexidad_y_recorrido():
    """D1/D8 con un oráculo propio (no llama a m4_variantes.evaluacion): en cada piso las relaciones directa
    (puertas) cumplen Euler (A <= 3V - 6) y son planares, también con el exterior unido a las fachadas del
    piso 1; el piso es conexo por relaciones positivas, y el garaje llega a la cocina en 2 puertas o menos."""
    import networkx as nx
    for _, p4 in _todas_las_variantes():
        for v in p4["variantes"]:
            planta = {e["id"]: e["planta"] for e in v["espacios"]}
            for piso in set(planta.values()):
                nodos = {i for i, x in planta.items() if x == piso}
                del_piso = [(a, b, t) for a, b, t in v["relaciones"] if a in nodos and b in nodos]
                puertas = [(a, b) for a, b, t in del_piso if t == "directa"]
                if piso == 1:
                    puertas += [("EXTERIOR", i) for i, _ in v["fachadas"]]
                n = len({x for ab in puertas for x in ab})
                assert n < 3 or len(set(map(frozenset, puertas))) <= 3 * n - 6, (v["id"], piso)
                assert nx.check_planarity(nx.Graph(puertas))[0], (v["id"], piso)
                positivas = _vecinos((a, b) for a, b, t in del_piso if t in POSITIVAS)
                assert set(_bfs({min(nodos)}, positivas)) == nodos, (v["id"], piso)
            cubre = _cubre(v)
            garaje = {i for i, t in cubre.items() if "garaje" in t}
            cocina = {i for i, t in cubre.items() if "cocina" in t}
            if garaje and cocina:
                dist = _bfs(garaje, _vecinos((a, b) for a, b, t in v["relaciones"] if t == "directa"))
                assert min(dist.get(i, 99) for i in cocina) <= 2, v["id"]


@pytest.mark.lento
def test_m4_16_ningun_piso_queda_sin_habitable():
    """Una reubicación no deja un piso solo con escalera, baños o closets: cada piso conserva un habitable."""
    tipos = DATOS["catalogo"]["espacios"]
    for _, p4 in _todas_las_variantes():
        for v in p4["variantes"]:
            cubre = _cubre(v)
            for piso in {e["planta"] for e in v["espacios"]}:
                assert any(tipos.get(t, {}).get("habitable") for e in v["espacios"] if e["planta"] == piso
                           for t in cubre[e["id"]]), (v["id"], piso)


@pytest.mark.lento
def test_m4_17_la_implantacion_cabe_en_el_ancho_del_lote():
    """H2: lo que da al frente cabe en el ancho útil del 02 y un valor con holgura (garaje lateral: maniobra)
    solo aparece si lado + holgura <= ancho útil. En el ejemplo (12,2 m, garaje de 2 autos) nunca va lateral;
    con 1 auto (3,6 + 7,3 m) sí cabe."""
    imp, tipos = DATOS["alternativas"]["implantacion"], DATOS["catalogo"]["espacios"]
    ancho = DATOS["envolvente"]["ancho_util_m"]
    for _, p4 in _todas_las_variantes():
        for v in p4["variantes"]:
            lado = {e["id"]: e["lado_min_m"] for e in v["espacios"]}
            assert sum(lado[i] for i, f in v["fachadas"] if f == imp["frente"]) <= ancho + 1e-6, v["id"]
            cubre = _cubre(v)
            for eje, d in imp["ejes"].items():
                valor = v["implantacion"].get(eje)
                holgura = (d.get("holgura_m") or {}).get(valor)
                if holgura is None:
                    continue
                unidos = [i for i, f in v["fachadas"] if f == valor
                          and any(t == d["une"] or tipos.get(t, {}).get("grupo") == d["une"] for t in cubre[i])]
                assert unidos and all(lado[i] + holgura <= ancho + 1e-6 for i in unidos), (v["id"], eje)
    assert all(v["implantacion"].get("garaje") in (None, "via") for v in ejemplo()[1]["variantes"])


@pytest.mark.lento
def test_m4_18_el_area_liberada_no_pasa_el_maximo_del_catalogo():
    """H4: el área que libera un intercambio se reparte sin que ningún receptor pase la suma de los máximos de
    catálogo de los tipos que cubre (antes se concentraba en un solo espacio: 39 m² de sala familiar)."""
    tipos = DATOS["catalogo"]["espacios"]
    vistos = 0
    for _, p4 in _todas_las_variantes():
        for v in p4["variantes"]:
            cubre, por_id = _cubre(v), {e["id"]: e for e in v["espacios"]}
            for c in v["cambios"]:
                for r in c.get("area_a", []):
                    vistos += 1
                    i = _final(v, r["espacio"])
                    tope = sum(tipos[t]["area_m2"][2] for t in cubre[i] if t in tipos)
                    assert por_id[i]["area_m2"] / por_id[i]["unidades"] <= tope + 0.05, (v["id"], i)
    assert vistos


@pytest.mark.lento
def test_m4_10_geometria_y_area_conservada():
    """D5: todo recinto cabe (área >= lado²), una fusión no es un pasillo (lado >= sqrt(área/2)) y la variante
    conserva el útil del programa (sin descuento por fusión)."""
    for p3, p4 in _todas_las_variantes():
        util = {p["id"]: p["util_m2"] for p in viables(p3)}
        for v in p4["variantes"]:
            for e in v["espacios"]:
                if e["unidades"] == 1:
                    assert e["area_m2"] >= e["lado_min_m"] ** 2 - 0.05, (v["id"], e["id"])
            for c in v["cambios"]:
                if "en" in c:
                    e = next(x for x in v["espacios"] if x["id"] == c["en"])
                    assert e["lado_min_m"] >= (e["area_m2"] / 2) ** 0.5 - 0.05, (v["id"], e["id"])
            total = sum(e["area_m2"] for e in v["espacios"] if e["computa_util"])
            assert total == pytest.approx(util[v["programa"]], abs=0.5), v["id"]


def test_m4_11_diversidad_minima_entre_variantes_de_un_programa():
    """D6/D11: dos variantes de un programa quedan a distancia >= umbral (WL + rasgos)."""
    from programa_34.m4_variantes import evaluacion as ev
    div = DATOS["alternativas"]["diversidad"]
    p3, p4 = ejemplo()
    for vs in _por_programa(p4).values():
        huellas = [ev.huella_wl(_espacios(v), [tuple(r) for r in v["relaciones"]], div["iteraciones_wl"]) for v in vs]
        for (a, ha), (b, hb) in itertools.combinations(zip(vs, huellas), 2):
            fa, fb = _firma(a), _firma(b)
            rasgos = len(fa[0] ^ fb[0]) + sum(1 for x, y in zip(fa[1], fb[1]) if x != y)
            d = ev.distancia_wl(ha, hb) + div["peso_rasgos"] * rasgos
            assert d >= div["umbral"] - 1e-6, (a["id"], b["id"], d)


def test_m4_12_puntaje_y_orden():
    """D7/D13/D16: cada variante lleva su evaluación (0 a 100); la v1 de cada programa es el programa sin cambios y
    la v2 la alternativa de mayor puntaje."""
    for vs in _por_programa(ejemplo()[1]).values():
        pts = [v["evaluacion"]["puntaje"] for v in vs]
        assert all(0 <= x <= 100 for x in pts)
        assert vs[0]["cambios"] == [], vs[0]["id"]
        assert all(v["cambios"] for v in vs[1:])
        if len(vs) > 1:
            assert pts[1] == max(pts[1:]), [v["id"] for v in vs]
        for v in vs:
            assert set(v["evaluacion"]) == {"puntaje", "afinidad", "privacidad", "zonificacion", "equilibrio",
                                            "implantacion"}, v["id"]


def test_m4_13_implantacion_en_el_grafo():
    """D2: la entrada da a la vía, cada programa del ejemplo prueba más de una implantación y la clave del grafo
    cambia con ella."""
    p3, p4 = ejemplo()
    for p in con_variantes(p3, p4):
        vs = _por_programa(p4)[p["id"]]
        for v in vs:
            entrada = next(e["id"] for e in v["espacios"] if e["tipo"] == "entrada")
            assert [entrada, "via"] in v["fachadas"], v["id"]
        assert len({tuple(sorted(v["implantacion"].items())) for v in vs}) >= 2, p["id"]


def test_m4_14_reubicaciones_entre_pisos():
    """D4: en el ejemplo, los programas de 2 pisos reciben al menos una variante con una reubicación, y lo
    reubicado queda en su piso destino con lo que va en su misma planta."""
    p3, p4 = ejemplo()
    for p in con_variantes(p3, p4):
        if p["pisos"] < 2:
            continue
        vs = _por_programa(p4)[p["id"]]
        con = [(v, c) for v in vs for c in v["cambios"] if "reubicar" in c]
        # sin lavandería arriba (usuario, 2026-12-23, noche): si ninguna reubicación cabe, tiene que quedar
        # descartada con su motivo (el p2-max: el principal abajo excede el piso 1)
        descartadas = [d for d in p4["descartadas"] if d["programa"] == p["id"] and "@planta" in d["alternativa"]]
        assert con or descartadas, p["id"]
        for v, c in con:
            plantas = {e["id"]: e["planta"] for e in v["espacios"]}
            assert all(plantas[_final(v, i)] == c["a_planta"] for i in c["reubicar"]), (v["id"], c)


def test_m4_15_programas_casi_iguales_no_repiten_variantes():
    """D9: un programa con la misma topología y útil a menos del umbral que otro se reporta y no genera.

    E2-D7: en el ejemplo p1-opt ya no es casi igual a p1-max (opt sin sala, con despensa); el caso se arma con una
    copia de p1-max con 1 m² menos de sala (útil a 0,8 %, bajo equivalencia_util_pct)."""
    p3 = copy.deepcopy(ejemplo()[0])
    base = next(p for p in p3["programas"] if p["id"] == "familia_tipo-p1-max")
    copia = copy.deepcopy(base)
    copia["id"], copia["puntaje"] = "familia_tipo-p1-casi", base["puntaje"] - 1
    sala = next(e for e in copia["espacios"] if e["tipo"] == "sala")
    sala["area_m2"] = round(sala["area_m2"] - 1.0, 1)
    copia["util_m2"] = round(copia["util_m2"] - 1.0, 1)
    copia["plantas"][sala["planta"]]["util_m2"] = round(copia["plantas"][sala["planta"]]["util_m2"] - 1.0, 1)
    p3["programas"].append(copia)
    p4 = correr4(p3)
    casi = [d for d in p4["duplicados"] if d.get("casi_igual")]
    assert any(d["programa"] == copia["id"] and d["igual_a"] == base["id"]
               and d["diferencia_util_pct"] <= DATOS["alternativas"]["equivalencia_util_pct"] for d in casi), casi
    assert not [v for v in p4["variantes"] if v["programa"] in {d["programa"] for d in casi}]



# --- Módulo 4 v3: D13 a D16 (oráculos propios, sin llamar a evaluacion.py) ------------------------------------

@pytest.mark.lento
def test_m4_19_area_en_rango_y_proporcion_entre_pisos():
    """D13/D14: todo espacio de una unidad (que no ocupa varios pisos) queda en el rango del catálogo (lo fusionado,
    contra la suma de sus partes), y en cada variante el piso de arriba se apoya en el de abajo: su huella (todos
    sus espacios, también el garaje) no pasa la del de abajo ni baja de `pisos.proporcion_min`, salvo que el
    programa del 03 ya rompa la regla."""
    tipos = DATOS["catalogo"]["espacios"]
    minimo = DATOS["alternativas"]["pisos"]["proporcion_min"]

    def proporciones(espacios):
        h: dict = {}
        for e in espacios:
            h[e["planta"]] = h.get(e["planta"], 0) + e["area_m2"]
        return {p: h[p] / h[p - 1] for p in h if p - 1 in h}

    for p3, p4 in _todas_las_variantes():
        base = {p["id"]: proporciones(p["espacios"]) for p in viables(p3)}
        for v in p4["variantes"]:
            cubre = _cubre(v)
            for e in v["espacios"]:
                if e["unidades"] != 1 or e["vertical"] is not None:
                    continue
                lo = sum(tipos[t]["area_m2"][0] for t in cubre[e["id"]] if t in tipos)
                hi = sum(tipos[t]["area_m2"][2] for t in cubre[e["id"]] if t in tipos)
                assert lo - 0.05 <= e["area_m2"] <= hi + 0.05, (v["id"], e["id"], e["area_m2"], lo, hi)
            previas = base[v["programa"]]
            for piso, r in proporciones(v["espacios"]).items():
                if minimo <= previas.get(piso, 1) <= 1:
                    assert minimo - 1e-6 <= r <= 1 + 1e-6, (v["id"], piso, round(r, 3))


def test_m4_20_el_puntaje_discrimina():
    """D13: en el ejemplo, privacidad, zonificación y equilibrio toman más de un valor, y cada programa con 3
    variantes o más tiene al menos 3 puntajes distintos (antes casi todo empataba en 100)."""
    p3, p4 = ejemplo()
    for k in ("privacidad", "zonificacion", "equilibrio"):
        assert len({v["evaluacion"][k] for v in p4["variantes"]} - {None}) >= 2, k
    for pid, vs in _por_programa(p4).items():
        if len(vs) >= 3:
            assert len({v["evaluacion"]["puntaje"] for v in vs}) >= 3, pid


def test_m4_21_la_fusion_conserva_las_negativas():
    """D15: si una parte de una fusión tenía `negativa` con un vecino en el 03 (y ninguna `directa`), el
    fusionado sigue en `negativa` con él: el medio baño no abre al great room."""
    p3, p4 = ejemplo()
    programas = {p["id"]: p for p in viables(p3)}
    for v in p4["variantes"]:
        rel = {frozenset((a, b)): r for a, b, r in v["relaciones"]}
        for c in v["cambios"]:
            if "fusionar" not in c:
                continue
            originales: dict = {}
            for a, b, r in programas[v["programa"]]["relaciones"]:
                for parte, otro in ((a, b), (b, a)):
                    if parte in c["fusionar"] and otro not in c["fusionar"]:
                        originales.setdefault(otro, set()).add(r)
            for vecino, rs in originales.items():
                fin = _final(v, vecino)
                if "negativa" in rs and "directa" not in rs and fin != c["en"]:
                    assert rel.get(frozenset((c["en"], fin))) == "negativa", (v["id"], c["en"], vecino)


@pytest.mark.lento
def test_m4_22_privacidad_mide_lo_privado():
    """D17: lo social se mide en el 03, así que una variante cuyos únicos cambios son fusiones sociales (great room,
    planta abierta...) tiene la misma privacidad que la v1, el programa sin cambios."""
    sociales = {f["id"] for f in DATOS["alternativas"]["fusiones"] if f["zona"] == "social"}
    for _, p4 in _todas_las_variantes():
        for vs in _por_programa(p4).values():
            assert vs[0]["cambios"] == []
            for v in vs[1:]:
                if all(c["alternativa"] in sociales for c in v["cambios"]):
                    assert v["evaluacion"]["privacidad"] == vs[0]["evaluacion"]["privacidad"], v["id"]


def test_m4_23_datos_para_el_modulo_5():
    """D19: cada variante trae `pisos` (útil, no útil, muros y circulación, construida) que suma lo del 03,
    `apilar` (húmedos de un piso sobre los del de abajo) y la orientación del dormitorio principal."""
    p3, p4 = ejemplo()
    humedos = set(DATOS["alternativas"]["humedos"])
    programas = {p["id"]: p for p in viables(p3)}
    for v in p4["variantes"]:
        p = programas[v["programa"]]
        assert sum(x["construida_m2"] for x in v["pisos"].values()) == pytest.approx(p["construida_m2"], abs=0.3)
        assert set(v["pisos"]) == set(range(1, p["pisos"] + 1))
        cubre = _cubre(v)
        planta = {e["id"]: e["planta"] for e in v["espacios"]}
        arriba = {e["id"] for e in v["espacios"] if e["planta"] > 1 and e["vertical"] is None
                  and cubre[e["id"]] & humedos}
        assert {f["arriba"] for f in v["apilar"]} == arriba, v["id"]
        for f in v["apilar"]:
            assert f["abajo"] and all(planta[a] == planta[f["arriba"]] - 1 and cubre[a] & humedos for a in f["abajo"])
        principal = next(e["id"] for e in v["espacios"] if e["tipo"] == "dorm_principal")
        assert any(i == principal and f != "via" for i, f in v["fachadas"]), v["id"]
