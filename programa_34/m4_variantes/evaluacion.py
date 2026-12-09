"""Evaluación de cada grafo candidato con networkx: reglas duras (D8), puntaje (D7) y huella para la diversidad (D6).

Dos lecturas del mismo programa:
- **Grafo de puertas** (`directa`): lo que la planta tiene que dibujar como contacto. Sobre él se miden la
  planaridad por piso (D1: un grafo de adyacencias no planar no se puede dibujar) y los recorridos.
- **Grafo de requisitos ponderado** (`directa` = 1 paso, `indirecta` = 2): `indirecta` significa «cercano»
  (D1), con un recinto de paso de por medio que dibuja el módulo 5. Sobre él se miden la conexidad de cada
  piso y las distancias (afinidad). La escalera une los pisos (sus filas comparten `vertical`).

Las fachadas del lote (implantación, D2) se agregan como un nodo exterior en el piso 1 para la planaridad.

Puntaje (D7, D13): afinidad (relaciones del catálogo cumplidas como distancia), privacidad (gradiente de
profundidad desde el acceso), zonificación (cada zona de un piso agrupada), equilibrio (proporción entre pisos,
D14) e implantación. El área dentro del rango del catálogo (`banda`) y la proporción mínima y máxima entre pisos
son reglas duras.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

import networkx as nx

from programa_34.m4_variantes.grafo import topologia
from programa_34.m4_variantes.modelos import TOL, Catalogo

EXTERIOR = "__exterior__"
TOL_AREA_M2 = 0.05                       # las áreas de salida van a 0,1 m²: media décima de margen
PASOS = {"directa": 1, "indirecta": 2}   # peso de cada relación positiva; también la distancia que la cumple
_INALCANZABLE = 10**6


@dataclass(frozen=True)
class Evaluacion:
    """Lo que se sabe de un grafo candidato sin su implantación."""

    fallas: tuple                # ((regla, motivo), ...): vacío = cumple
    componentes: tuple           # ((componente, 0 a 1 o None si no se puede medir), ...) sin la implantación
    huella_wl: Counter           # multiconjunto de subárboles Weisfeiler-Lehman (sin áreas)
    excesos: tuple = ()          # ((regla, cuánto se pasa), ...) de las fallas medibles (banda y pisos)

    @property
    def fallas_dict(self) -> dict:
        return dict(self.fallas)


# --------------------------------------------------------------------------- grafos

def grafo_puertas(espacios, relaciones) -> nx.Graph:
    g = nx.Graph()
    for e in espacios:
        g.add_node(e.id, planta=e.planta)
    g.add_edges_from((a, b) for a, b, rel in relaciones if rel == "directa")
    return g


def grafo_ponderado(espacios, relaciones) -> nx.Graph:
    """Grafo de requisitos con peso: directa 1 paso, indirecta 2 (un recinto de paso de por medio)."""
    g = nx.Graph()
    for e in espacios:
        g.add_node(e.id, planta=e.planta)
    g.add_edges_from((a, b, {"pasos": PASOS[rel]}) for a, b, rel in relaciones if rel in PASOS)
    return g


def _por_piso(g: nx.Graph, piso: int) -> nx.Graph:
    return g.subgraph([n for n, d in g.nodes(data=True) if d.get("planta") == piso])


def _cubren(espacios, tipo: str) -> list:
    return [e.id for e in espacios if tipo in e.tipos_cubiertos]


# --------------------------------------------------------------------------- reglas duras

def _es_habitable(e, catalogo: Catalogo) -> bool:
    return any(catalogo.tipos[t].habitable for t in e.tipos_cubiertos if t in catalogo.tipos)


def fallas_estructurales(espacios, relaciones, catalogo: Catalogo | None = None) -> dict:
    """Reglas que no dependen de la implantación: planaridad, conexidad y (con catálogo) un habitable por piso.

    La clave lleva el piso (`planaridad piso 2`): que el 03 ya rompa una regla en un piso no tapa que una
    variante la rompa en otro (`fallas_nuevas` compara por clave)."""
    fallas = {}
    puertas = grafo_puertas(espacios, relaciones)
    requisitos = grafo_ponderado(espacios, relaciones)
    for piso in sorted({e.planta for e in espacios}):
        if not nx.check_planarity(_por_piso(puertas, piso))[0]:
            fallas[f"planaridad piso {piso}"] = f"las relaciones directa del piso {piso} no forman un grafo planar"
        sub = _por_piso(requisitos, piso)
        if len(sub) > 1 and not nx.is_connected(sub):
            aislados = sorted(min(c) for c in nx.connected_components(sub))[1:]
            fallas[f"conexidad piso {piso}"] = f"el piso {piso} queda partido (sin relación con {', '.join(aislados)})"
        if catalogo is not None and not any(_es_habitable(e, catalogo) for e in espacios if e.planta == piso):
            fallas[f"piso habitable {piso}"] = f"el piso {piso} queda sin ningún espacio habitable"
    return fallas


def huella_por_piso(espacios) -> dict:
    """m² que ocupa cada piso: todos sus espacios, útiles o no (el garaje sostiene el piso de arriba)."""
    huella: dict = {}
    for e in espacios:
        huella[e.planta] = huella.get(e.planta, 0.0) + e.area_m2
    return huella


def proporciones(espacios) -> dict:
    """piso -> huella del piso / huella del piso de abajo, desde el piso 2 (D14)."""
    h = huella_por_piso(espacios)
    return {p: h[p] / h[p - 1] for p in sorted(h) if p - 1 in h and h[p - 1] > 0}


def excesos_de_pisos(espacios, proporcion_min: float) -> dict:
    """regla -> cuánto se pasa la proporción del límite (redondeado a milésimas), de las reglas de pisos rotas."""
    excesos = {}
    for piso, r in proporciones(espacios).items():
        if r > 1 + TOL:
            excesos[f"proporcion max piso {piso}"] = round(r - 1, 3)
        elif r < proporcion_min - TOL:
            excesos[f"proporcion min piso {piso}"] = round(proporcion_min - r, 3)
    return excesos


def fallas_de_pisos(espacios, proporcion_min: float) -> dict:
    """D14: el piso de arriba se apoya en el de abajo (no lo pasa) y no queda como un cuarto suelto encima
    (ocupa al menos `proporcion_min` del de abajo). La clave lleva el sentido (`max` o `min`): un 03 que ya rompe
    una regla en un sentido no tapa una variante que la rompe en el otro."""
    fallas = {}
    h = huella_por_piso(espacios)
    for piso, r in proporciones(espacios).items():
        if r > 1 + TOL:
            fallas[f"proporcion max piso {piso}"] = (f"el piso {piso} ({h[piso]:.1f} m²) es mayor que el piso "
                                                     f"{piso - 1} ({h[piso - 1]:.1f} m²)")
        elif r < proporcion_min - TOL:
            fallas[f"proporcion min piso {piso}"] = (f"el piso {piso} ocupa {r:.2f} del piso {piso - 1}; "
                                                     f"el mínimo es {proporcion_min:.2f}")
    return fallas


def _fuera_de_banda(espacios, catalogo: Catalogo):
    """(espacio, sentido, m² fuera, mínimo, máximo) de cada espacio fuera del rango del catálogo."""
    for e in espacios:
        tipos = [t for t in e.tipos_cubiertos if t in catalogo.tipos]
        if e.unidades != 1 or e.varios_pisos or not tipos:
            continue
        lo = sum(catalogo.tipos[t].area_min_m2 for t in tipos)
        hi = sum(catalogo.tipos[t].area_max_m2 for t in tipos)
        if e.area_m2 < lo - TOL_AREA_M2:
            yield e, "min", lo - e.area_m2, lo, hi
        elif e.area_m2 > hi + TOL_AREA_M2:
            yield e, "max", e.area_m2 - hi, lo, hi


def fallas_de_banda(espacios, catalogo: Catalogo) -> dict:
    """D13: cada espacio de una unidad (que no ocupa varios pisos) con el área dentro del rango del catálogo;
    un espacio fusionado, contra la suma de los rangos de sus partes. La clave lleva el sentido (`min` o `max`)."""
    return {f"banda {sentido} {e.id}": (f"{e.id} tiene {e.area_m2:.1f} m², fuera del rango del catálogo "
                                        f"[{lo:.1f}, {hi:.1f}]")
            for e, sentido, _, lo, hi in _fuera_de_banda(espacios, catalogo)}


def excesos_de_banda(espacios, catalogo: Catalogo) -> dict:
    """regla -> m² fuera del rango (redondeado a 0,1 m², la precisión de la salida)."""
    return {f"banda {sentido} {e.id}": round(fuera, 1) for e, sentido, fuera, _, _ in _fuera_de_banda(espacios, catalogo)}


def planar_con_fachadas(espacios, relaciones, en_fachada: frozenset) -> bool:
    """El piso 1 sigue siendo planar con un nodo exterior unido a los espacios que dan a una fachada."""
    g = _por_piso(grafo_puertas(espacios, relaciones), 1).copy()
    g.add_edges_from((EXTERIOR, n) for n in en_fachada if n in g)
    return nx.check_planarity(g)[0]


def fallas_de_recorridos(espacios, relaciones, recorridos) -> dict:
    """Cada recorrido obligatorio (de -> a en `max_pasos` o menos por puertas), si los dos tipos están."""
    fallas = {}
    puertas = grafo_puertas(espacios, relaciones)
    for r in recorridos:
        origen, destino = _cubren(espacios, r.de), _cubren(espacios, r.a)
        if not origen or not destino:
            continue
        pasos = _pasos_min(puertas, origen, destino)
        if pasos > r.max_pasos:
            hay = pasos if pasos < _INALCANZABLE else "ningún"
            fallas[f"recorrido {r.de}->{r.a}"] = f"{r.de} -> {r.a} en {hay} paso(s); se exigen {r.max_pasos} o menos"
    return fallas


def _pasos_min(g: nx.Graph, origen: list, destino: list) -> int:
    if set(origen) & set(destino):
        return 0
    largos = nx.multi_source_dijkstra_path_length(g, set(origen))
    return min((largos[d] for d in destino if d in largos), default=_INALCANZABLE)


# --------------------------------------------------------------------------- puntaje

def distancias(espacios, relaciones) -> dict:
    """Pasos entre todo par de espacios en el grafo ponderado (se calcula una vez por grafo)."""
    return dict(nx.all_pairs_dijkstra_path_length(grafo_ponderado(espacios, relaciones), weight="pasos"))


def afinidad(espacios, relaciones, catalogo: Catalogo, largos: dict | None = None) -> float | None:
    """Fracción ponderada (por |valor_relacion|) de las relaciones del catálogo entre espacios distintos que se
    cumplen como distancia en el grafo ponderado: directa a 1 paso, indirecta a 2 o menos, negativa a 2 o más.

    Dentro de un piso, las relaciones del 03 ya están como aristas: lo que mide son las relaciones entre pisos
    (una reubicación las acerca o aleja) y las que una fusión resuelve con un vecino. Los pares internos de una
    fusión (un mismo espacio) no cuentan: fusionar no se premia por sí mismo (H3). None si no hay relaciones.
    """
    largos = largos if largos is not None else distancias(espacios, relaciones)
    cubren: dict = {}
    for e in espacios:
        for t in e.tipos_cubiertos:
            cubren.setdefault(t, []).append(e.id)
    total = cumple = 0.0
    for a, b, rel in catalogo.relaciones_orden:
        peso = abs(catalogo.valor_relacion.get(rel, 0))
        if not peso or a not in cubren or b not in cubren:
            continue
        for u in cubren[a]:
            otros = [v for v in cubren[b] if v != u]
            if not otros:
                continue                                   # par interno de una fusión
            d = min(largos.get(u, {}).get(v, _INALCANZABLE) for v in otros)
            ok = d >= 2 if rel == "negativa" else d <= PASOS.get(rel, 0)
            total += peso
            cumple += peso if ok else 0.0
    return cumple / total if total else None


def _profundidades(espacios, relaciones, accesos: tuple) -> dict:
    """Pasos desde el acceso por el grafo de requisitos (directa 1, indirecta 2), entre pisos por la escalera."""
    origen = {i for t in accesos for i in _cubren(espacios, t)}
    if not origen:
        return {}
    return nx.multi_source_dijkstra_path_length(grafo_ponderado(espacios, relaciones), origen, weight="pasos")


def referencia_social(espacios, relaciones, accesos: tuple) -> tuple:
    """((pasos desde el acceso, área), ...) de los espacios sociales (sin el acceso): la vara contra la que se mide
    lo privado. Se toma del programa del 03 (D17), así una fusión social no mueve la privacidad."""
    prof = _profundidades(espacios, relaciones, accesos)
    origen = {i for i, d in prof.items() if d == 0}
    return tuple((prof.get(e.id, _INALCANZABLE), e.area_m2) for e in espacios
                 if e.zona == "social" and e.id not in origen)


def privacidad(espacios, relaciones, accesos: tuple, sociales: tuple | None = None) -> float | None:
    """Gradiente de profundidad (sintaxis espacial, D13): fracción de los pares (social, privado), ponderados por
    el área de los dos, en que el privado queda más profundo que el social, medido en pasos desde el acceso
    (empate = medio). Un dormitorio principal que baja al piso 1 queda más cerca del acceso y baja el puntaje.
    `sociales` = `referencia_social` del programa del 03 (D17): lo social se mide una vez, antes de las
    alternativas, para que fusionar la cocina con el estar no cambie la privacidad de los dormitorios; sin ella,
    la del propio grafo. `accesos` = tipos que la implantación fija a una fachada (el código no conoce el id del
    vestíbulo). None si no hay acceso, espacios privados o espacios sociales (además del acceso)."""
    prof = _profundidades(espacios, relaciones, accesos)
    if not prof:
        return None
    if sociales is None:
        sociales = referencia_social(espacios, relaciones, accesos)
    privados = [(prof.get(e.id, _INALCANZABLE), e.area_m2) for e in espacios if e.zona == "privado"]
    total = sum(a for _, a in sociales) * sum(a for _, a in privados)
    if not total:
        return None
    gana = sum(a_s * a_p * (1.0 if p > s else 0.5 if p == s else 0.0) for s, a_s in sociales for p, a_p in privados)
    return gana / total


ZONAS_AGRUPADAS = ("social", "servicio", "privado")   # circulación une las zonas, no se agrupa


def zonificacion(espacios, relaciones) -> float | None:
    """Zonas claras (D13): en cada piso y zona con 2 espacios o más, la fracción de su área que queda en el mayor
    grupo conexo de la zona (por relaciones directa o indirecta entre espacios de la misma zona); suma de todas
    las zonas. Una lavandería que sube sola a los dormitorios queda suelta del servicio. Por área, una fusión
    (que conserva el área) no cambia el valor por sí misma. None si no hay ninguna zona medible."""
    g = grafo_ponderado(espacios, relaciones)
    area = {e.id: e.area_m2 for e in espacios}
    medida = agrupada = 0.0
    for piso in sorted({e.planta for e in espacios}):
        for zona in ZONAS_AGRUPADAS:
            ids = [e.id for e in espacios if e.planta == piso and e.zona == zona]
            if len(ids) < 2:
                continue
            medida += sum(area[i] for i in ids)
            agrupada += max(sum(area[i] for i in c) for c in nx.connected_components(g.subgraph(ids)))
    return agrupada / medida if medida else None


def equilibrio(espacios, objetivo: float) -> float | None:
    """D14: cercanía de la proporción entre pisos (huella de arriba / huella de abajo) a `objetivo`:
    1 - |proporción - objetivo| / objetivo, sin bajar de 0; promedio de los pisos. None con un piso."""
    rs = proporciones(espacios)
    if not rs:
        return None
    return sum(max(0.0, 1 - abs(r - objetivo) / objetivo) for r in rs.values()) / len(rs)


def puntaje(componentes: dict, pesos: tuple) -> float:
    """0 a 100: suma ponderada de los componentes medibles, renormalizada sin los que valen None."""
    medibles = [(peso, componentes[k]) for k, peso in pesos if componentes.get(k) is not None]
    total = sum(p for p, _ in medibles)
    return 100 * sum(p * v for p, v in medibles) / total if total else 0.0


# --------------------------------------------------------------------------- diversidad

def huella_wl(espacios, relaciones, iteraciones: int) -> Counter:
    """Subárboles Weisfeiler-Lehman (etiqueta tipo|planta, sin áreas) de todo el grafo de requisitos."""
    hashes = nx.weisfeiler_lehman_subgraph_hashes(topologia(espacios, relaciones), node_attr="etiqueta",
                                                  edge_attr="relacion", iterations=iteraciones,
                                                  include_initial_labels=True)
    return Counter(h for lista in hashes.values() for h in lista)


def distancia_wl(a: Counter, b: Counter) -> float:
    """1 - Jaccard de multiconjuntos: 0 = mismos subárboles, 1 = nada en común."""
    if len(a) > len(b):
        a, b = b, a
    comun = sum(min(n, b[k]) for k, n in a.items() if k in b)
    union = a.total() + b.total() - comun
    return 1 - comun / union if union else 0.0


# --------------------------------------------------------------------------- todo junto

def evaluar(estado, catalogo: Catalogo, sociales: tuple | None = None) -> Evaluacion:
    """Reglas duras sin implantación, componentes del puntaje y huella WL de un grafo candidato.
    `sociales`: `referencia_social` del programa del 03 (D17); sin ella, la del propio grafo."""
    alt = catalogo.alternativas
    espacios, relaciones = estado.espacios, estado.relaciones
    fallas = fallas_estructurales(espacios, relaciones, catalogo)
    fallas.update(fallas_de_recorridos(espacios, relaciones, alt.recorridos))
    fallas.update(fallas_de_banda(espacios, catalogo))
    fallas.update(fallas_de_pisos(espacios, alt.proporcion_min_pisos))
    accesos = tuple(t for t, _ in alt.implantacion.fijas)
    componentes = {"afinidad": afinidad(espacios, relaciones, catalogo),
                   "privacidad": privacidad(espacios, relaciones, accesos, sociales),
                   "zonificacion": zonificacion(espacios, relaciones),
                   "equilibrio": equilibrio(espacios, alt.proporcion_objetivo_pisos)}
    excesos = {**excesos_de_banda(espacios, catalogo), **excesos_de_pisos(espacios, alt.proporcion_min_pisos)}
    return Evaluacion(tuple(fallas.items()), tuple(componentes.items()),
                      huella_wl(espacios, relaciones, alt.iteraciones_wl), tuple(sorted(excesos.items())))


def fallas_nuevas(ev: Evaluacion, base: Evaluacion) -> dict:
    """Las reglas que el candidato rompe y el programa base cumplía, y las medibles (banda y pisos) que el base
    ya rompía y el candidato empeora. Una regla que el 03 ya rompe, sin empeorar, no descarta sus variantes:
    se avisa una vez en `advertencias`."""
    previas = base.fallas_dict
    exceso, exceso_base = dict(ev.excesos), dict(base.excesos)
    nuevas = {}
    for k, v in ev.fallas:
        if k not in previas:
            nuevas[k] = v
        elif k in exceso and k in exceso_base and exceso[k] > exceso_base[k] + TOL:
            nuevas[k] = f"{v}; empeora la falla que ya tenía el programa base"
    return nuevas
