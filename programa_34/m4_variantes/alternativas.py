"""Alternativas del catálogo sobre el grafo de un programa: fusiones e intercambios.

Cada alternativa se prueba sobre un `Estado` (espacios, relaciones y útil por piso) y da:
- `None`: no aplica (falta algún tipo en el programa); no se reporta;
- un `Descarte(motivo)`: aplicaría, pero viola una regla; va a `descartadas`;
- un `Aplicada(estado, cambio)`: el estado nuevo y la fila de `cambios` que lo describe.

Las alternativas que no comparten tipos se combinan (D4). Dentro de una combinación se
aplican primero los intercambios y luego las fusiones, cada grupo en el orden del catálogo,
y `cambios` se escribe en ese mismo orden: así el módulo 5 puede reproducir la variante
aplicando los cambios uno tras otro.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from itertools import combinations

from programa_34.m4_variantes.modelos import EPS, Espacio, r1

# Precedencia cuando las partes de una fusión tienen relaciones distintas con un mismo vecino (D3).
_GANA = ("directa", "negativa", "indirecta")
_EN_CONFLICTO = {"directa", "negativa"}


@dataclass(frozen=True)
class Estado:
    espacios: tuple            # Espacio
    relaciones: tuple          # (id_a, id_b, relacion)
    util_por_piso: dict        # piso -> útil m²
    util_m2: float

    def unidades(self, tipo: str) -> list:
        return [e for e in self.espacios if e.tipo == tipo]

    def tipos(self) -> set:
        return {e.tipo for e in self.espacios}


@dataclass(frozen=True)
class Descarte:
    motivo: str


@dataclass(frozen=True)
class Aplicada:
    estado: Estado
    cambio: dict


@dataclass(frozen=True)
class GrafoVariante:
    """Un grafo candidato de un programa: qué alternativas lleva y cómo quedó."""

    alternativas: tuple        # ids de las alternativas aplicadas, en el orden del catálogo
    cambios: tuple             # filas de `cambios`
    estado: Estado
    fusiones: int
    intercambios: int


def estado_inicial(programa) -> Estado:
    return Estado(espacios=programa.espacios, relaciones=programa.relaciones,
                  util_por_piso={k: v.util_m2 for k, v in programa.plantas.items()},
                  util_m2=programa.util_m2)


def _planta_yaml(planta):
    return list(planta) if isinstance(planta, tuple) else planta


def _texto_planta(planta) -> str:
    return "-".join(map(str, planta)) if isinstance(planta, tuple) else str(planta)


def aporte_util(e: Espacio) -> dict:
    """Útil que aporta un espacio a cada piso (un espacio en varios pisos se reparte por igual)."""
    if not e.computa_util:
        return {}
    pisos = e.planta if isinstance(e.planta, tuple) else (e.planta,)
    return {p: e.area_m2 / len(pisos) for p in pisos}


def _mover_util(estado: Estado, quitar: list, poner: list) -> tuple[dict, float]:
    por_piso = dict(estado.util_por_piso)
    total = estado.util_m2
    for signo, grupo in ((-1, quitar), (1, poner)):
        for e in grupo:
            for p, a in aporte_util(e).items():
                por_piso[p] = por_piso.get(p, 0.0) + signo * a
                total += signo * a
    return por_piso, total


# --------------------------------------------------------------------------- fusiones

def aplicar_fusion(estado: Estado, fusion) -> Aplicada | Descarte | None:
    """Contrae los espacios de `fusion.tipos` en uno solo (D1, D2, D3)."""
    grupos = [estado.unidades(t) for t in fusion.tipos]
    if any(not g for g in grupos):
        return None
    varios = [(t, len(g)) for t, g in zip(fusion.tipos, grupos) if len(g) > 1]
    if varios:
        detalle = ", ".join(f"{t} tiene {n}" for t, n in varios)
        return Descarte(f"cada tipo debe tener exactamente una unidad ({detalle})")
    partes = [g[0] for g in grupos]
    if len({p.planta for p in partes}) > 1:
        detalle = ", ".join(f"{p.id} en {_texto_planta(p.planta)}" for p in partes)
        return Descarte(f"espacios en pisos distintos ({detalle})")
    ids_partes = {p.id for p in partes}
    nuevo_id = f"{fusion.en}_1"
    if any(e.id == nuevo_id for e in estado.espacios if e.id not in ids_partes):
        return Descarte(f"ya existe un espacio {nuevo_id}")

    # Relaciones: las internas desaparecen; las externas pasan al espacio fusionado.
    externas: dict[str, set] = {}
    orden_vecinos: list[str] = []
    quedan = []
    for a, b, rel in estado.relaciones:
        dentro_a, dentro_b = a in ids_partes, b in ids_partes
        if dentro_a and dentro_b:
            continue
        if not (dentro_a or dentro_b):
            quedan.append((a, b, rel))
            continue
        vecino = b if dentro_a else a
        if vecino not in externas:
            externas[vecino] = set()
            orden_vecinos.append(vecino)
        externas[vecino].add(rel)
    nuevas = []
    for vecino in orden_vecinos:
        rels = externas[vecino]
        if _EN_CONFLICTO <= rels:
            return Descarte(f"relaciones en conflicto con {vecino}: directa y negativa")
        gana = next(r for r in _GANA if r in rels)
        nuevas.append((nuevo_id, vecino, gana))

    area = r1(sum(p.area_m2 for p in partes))
    nuevo = Espacio(id=nuevo_id, tipo=fusion.en, zona=fusion.zona, area_m2=area, planta=partes[0].planta,
                    lado_min_m=fusion.lado_min_m, paso=fusion.paso,
                    computa_util=any(p.computa_util for p in partes))
    espacios = []
    for e in estado.espacios:
        if e.id == partes[0].id:
            espacios.append(nuevo)
        elif e.id not in ids_partes:
            espacios.append(e)
    por_piso, total = _mover_util(estado, partes, [nuevo])
    nuevo_estado = replace(estado, espacios=tuple(espacios), relaciones=tuple(quedan + nuevas),
                           util_por_piso=por_piso, util_m2=total)
    cambio = {"fusionar": [p.id for p in partes], "en": nuevo_id, "area_m2": area,
              "planta": _planta_yaml(nuevo.planta)}
    return Aplicada(nuevo_estado, cambio)


# --------------------------------------------------------------------------- combinaciones

@dataclass(frozen=True)
class _Alternativa:
    id: str
    tipos: frozenset
    es_fusion: bool
    aplicar: object            # Callable[[Estado], Aplicada | Descarte | None]


def _alternativas(programa, catalogo) -> list[_Alternativa]:
    """Las alternativas del catálogo en su orden canónico: fusiones y luego intercambios."""
    alt = catalogo.alternativas
    lista = [_Alternativa(f.id, frozenset(f.tipos), True, lambda est, f=f: aplicar_fusion(est, f))
             for f in alt.fusiones]
    for i in alt.intercambios:
        lista.append(_Alternativa(i.id, frozenset((i.de, i.a)), False,
                                  lambda est, i=i: aplicar_intercambio(est, i, programa, catalogo)))
    return lista


def _motivo_planta(nuevo_tipo, piso: int, estado: Estado, programa) -> str | None:
    """Revisa la restricción `planta` (o `misma_planta_que`) del tipo nuevo en el piso del viejo.

    `alta` es preferida en el módulo 3: con un solo piso todo va en el 1, así que solo se
    exige un piso superior cuando el programa tiene 2 pisos o más.
    """
    restriccion = nuevo_tipo.planta
    if nuevo_tipo.misma_planta_que is not None:
        ref = estado.unidades(nuevo_tipo.misma_planta_que)
        if not ref:
            return f"{nuevo_tipo.id} va en la planta de {nuevo_tipo.misma_planta_que}, que no está en el programa"
        if any(e.planta != piso for e in ref):
            return f"{nuevo_tipo.id} debe ir en la misma planta que {nuevo_tipo.misma_planta_que}"
        return None
    if restriccion == "todas":
        return f"{nuevo_tipo.id} ocupa todas las plantas y no puede reemplazar a un espacio de un piso"
    if restriccion == "baja" and piso != 1:
        return f"{nuevo_tipo.id} debe ir en planta baja (el reemplazado está en el piso {piso})"
    if restriccion == "alta" and programa.pisos >= 2 and piso == 1:
        return f"{nuevo_tipo.id} debe ir en planta alta (el reemplazado está en el piso 1)"
    return None


def aplicar_intercambio(estado: Estado, intercambio, programa, catalogo) -> Aplicada | Descarte | None:
    """Reemplaza el espacio del tipo `de` por uno del tipo `a`, en su misma planta (D6, D6b)."""
    viejos = estado.unidades(intercambio.de)
    if not viejos:
        return None
    if len(viejos) > 1:
        return Descarte(f"cada tipo debe tener exactamente una unidad ({intercambio.de} tiene {len(viejos)})")
    viejo = viejos[0]
    if estado.unidades(intercambio.a):
        return Descarte(f"el tipo destino {intercambio.a} ya existe en el programa")
    if viejo.varios_pisos:
        return Descarte(f"{viejo.id} ocupa varios pisos")
    tipo_nuevo = catalogo.tipos[intercambio.a]
    tipo_viejo = catalogo.tipos[intercambio.de]
    motivo = _motivo_planta(tipo_nuevo, viejo.planta, estado, programa)
    if motivo:
        return Descarte(motivo)
    presentes = {e.tipo for e in estado.espacios if e.id != viejo.id}
    faltan = [t for t in tipo_nuevo.requiere if t not in presentes]
    if faltan:
        return Descarte(f"{intercambio.a} requiere {', '.join(faltan)}, que no está en el programa")

    factor = viejo.area_m2 / tipo_viejo.area(programa.nivel)
    area = r1(tipo_nuevo.area(programa.nivel) * factor)
    nuevo = Espacio(id=f"{intercambio.a}_1", tipo=intercambio.a, zona=tipo_nuevo.zona, area_m2=area,
                    planta=viejo.planta, lado_min_m=tipo_nuevo.lado_min_m, paso=tipo_nuevo.paso,
                    computa_util=tipo_nuevo.computa_util)
    por_piso, total = _mover_util(estado, [viejo], [nuevo])
    espacios = tuple(nuevo if e.id == viejo.id else e for e in estado.espacios)
    nuevo_estado = replace(estado, espacios=espacios, util_por_piso=por_piso, util_m2=total)
    motivo = comprobar_util(nuevo_estado, programa)
    if motivo:
        return Descarte(motivo)

    # Relaciones: fuera las del viejo; las del nuevo salen del catálogo, con todas las unidades del vecino.
    relaciones = [(a, b, r) for a, b, r in estado.relaciones if viejo.id not in (a, b)]
    for a, b, rel in catalogo.relaciones_orden:
        if intercambio.a not in (a, b):
            continue
        otro = b if a == intercambio.a else a
        for e in espacios:
            if e.tipo == otro:
                relaciones.append((nuevo.id, e.id, rel))
    nuevo_estado = replace(nuevo_estado, relaciones=tuple(relaciones))
    cambio = {"intercambiar": viejo.id, "por": nuevo.id, "area_m2": area, "planta": nuevo.planta}
    return Aplicada(nuevo_estado, cambio)


def grafos_de_programa(programa, catalogo) -> tuple[list[GrafoVariante], list[dict]]:
    """Todos los grafos candidatos de un programa en orden canónico, y sus `descartadas`.

    Orden canónico: el base, luego las alternativas solas en el orden del catálogo, luego las
    combinaciones por número de alternativas y, dentro de cada tamaño, en el orden del catálogo.
    """
    inicial = estado_inicial(programa)
    grafos = [GrafoVariante((), (), inicial, 0, 0)]
    descartadas: list[dict] = []
    alternativas = _alternativas(programa, catalogo)
    aplicables = []
    for a in alternativas:
        r = a.aplicar(inicial)
        if isinstance(r, Descarte):
            descartadas.append({"programa": programa.id, "alternativa": a.id, "motivo": r.motivo})
        elif isinstance(r, Aplicada):
            aplicables.append(a)

    for k in range(1, len(aplicables) + 1):
        for combo in combinations(aplicables, k):
            if any(x.tipos & y.tipos for x, y in combinations(combo, 2)):
                continue
            orden = [a for a in combo if not a.es_fusion] + [a for a in combo if a.es_fusion]
            estado, cambios, motivo = inicial, [], None
            for a in orden:
                r = a.aplicar(estado)
                if not isinstance(r, Aplicada):
                    motivo = r.motivo if isinstance(r, Descarte) else f"{a.id} deja de aplicar en la combinación"
                    break
                estado = r.estado
                cambios.append(r.cambio)
            ids = tuple(a.id for a in combo)
            if motivo is not None:
                descartadas.append({"programa": programa.id, "alternativa": "+".join(ids), "motivo": motivo})
                continue
            n_fus = sum(1 for a in combo if a.es_fusion)
            grafos.append(GrafoVariante(ids, tuple(cambios), estado, n_fus, len(combo) - n_fus))
    return grafos, descartadas


def comprobar_util(estado: Estado, programa) -> str | None:
    """Motivo si el estado excede la capacidad útil de algún piso o el tope útil del programa."""
    for piso, util in sorted(estado.util_por_piso.items()):
        cap = programa.plantas[piso].capacidad_util_m2
        if util > cap + EPS:
            return f"excede la capacidad útil del piso {piso} ({r1(util)} > {cap} m²)"
    if estado.util_m2 > programa.tope_util_m2 + EPS:
        return f"excede tope_util_m2 ({r1(estado.util_m2)} > {programa.tope_util_m2} m²)"
    return None
