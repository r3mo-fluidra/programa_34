"""Qué alternativas se combinan en una variante, en qué orden se aplican y el orden canónico de los grafos."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations

from programa_34.m4_variantes.alternativas.comprobaciones import (comprobar_dependencias, comprobar_grupos,
                                                                  comprobar_util)
from programa_34.m4_variantes.alternativas.estado import (Aplicada, Descarte, Estado, GrafoVariante, estado_inicial,
                                                          fila_descartada)
from programa_34.m4_variantes.alternativas.fusiones import aplicar_fusion
from programa_34.m4_variantes.alternativas.intercambios import aplicar_intercambio
from programa_34.m4_variantes.alternativas.reubicaciones import aplicar_reubicacion
from programa_34.m4_variantes.modelos import Catalogo, Fusion, Intercambio, Programa, Reubicacion

FUSION, INTERCAMBIO, REUBICACION = "fusion", "intercambio", "reubicacion"
_ORDEN_APLICACION = {INTERCAMBIO: 0, REUBICACION: 1, FUSION: 2}


@dataclass(frozen=True)
class _Alternativa:
    id: str
    tipos: frozenset
    clase: str                 # FUSION | INTERCAMBIO | REUBICACION
    regla: Fusion | Intercambio | Reubicacion


def _alternativas(catalogo: Catalogo) -> list[_Alternativa]:
    """Las alternativas del catálogo en su orden canónico: fusiones, intercambios y reubicaciones."""
    alt = catalogo.alternativas
    return ([_Alternativa(f.id, frozenset(f.tipos), FUSION, f) for f in alt.fusiones]
            + [_Alternativa(i.id, frozenset((i.de, i.a)), INTERCAMBIO, i) for i in alt.intercambios]
            + [_Alternativa(r.id, frozenset((r.tipo,)), REUBICACION, r) for r in alt.reubicaciones])


def _aplicar(a: _Alternativa, estado: Estado, programa: Programa, catalogo: Catalogo) -> Aplicada | Descarte | None:
    """Aplica una alternativa y revisa el estado que deja: útil, dependencias y grupos."""
    alt = catalogo.alternativas
    if a.clase == FUSION:
        r = aplicar_fusion(estado, a.regla, alt.descuento_fusion_pct, alt.proporcion_max_fusion)
        if isinstance(r, Aplicada) and (motivo := comprobar_util(r.estado, programa)):
            return Descarte(motivo)
    elif a.clase == REUBICACION:
        r = aplicar_reubicacion(estado, a.regla, programa, catalogo)
    else:
        r = aplicar_intercambio(estado, a.regla, programa, catalogo)
    if isinstance(r, Aplicada) and (motivo := comprobar_dependencias(r.estado, catalogo)
                                    or comprobar_grupos(r.estado, programa, catalogo)):
        return Descarte(motivo)
    return r


def _compatibles(combo, dependientes: frozenset = frozenset()) -> bool:
    """Las alternativas de una combinación no pueden compartir tipos (D4), salvo una reubicación con una
    alternativa que solo aplica después de ella (`dependientes`): primero se mueve el tipo y después la otra
    lo usa en su piso nuevo."""
    def permitido(x, y) -> bool:
        return (x.clase == REUBICACION and y.id in dependientes) or (y.clase == REUBICACION and x.id in dependientes)
    return not any(x.tipos & y.tipos and not permitido(x, y) for x, y in combinations(combo, 2))


def _aplicar_combinacion(inicial: Estado, combo: tuple, programa: Programa,
                        catalogo: Catalogo) -> GrafoVariante | str | None:
    """Aplica en `_ORDEN_APLICACION`; el motivo si alguna viola una regla, None si alguna deja de aplicar.

    Que una alternativa deje de aplicar tras otra (p. ej. lavanderia@planta2 cuando dorm_principal bajó
    al piso 1) no es una falla: la combinación no tiene sentido y no se reporta.
    """
    estado, cambios = inicial, []
    for a in sorted(combo, key=lambda x: _ORDEN_APLICACION[x.clase]):   # sorted es estable: orden del catálogo
        r = _aplicar(a, estado, programa, catalogo)
        if not isinstance(r, Aplicada):
            return r.motivo if isinstance(r, Descarte) else None
        estado = r.estado
        cambios.append(r.cambio)
    return GrafoVariante(tuple(a.id for a in combo), tuple(cambios), estado)


def grafos_de_programa(programa: Programa, catalogo: Catalogo) -> tuple[list[GrafoVariante], list[dict]]:
    """Todos los grafos candidatos de un programa en orden canónico, y sus `descartadas`.

    Orden canónico: el base, luego las alternativas solas en el orden del catálogo, luego las
    combinaciones por número de alternativas y, dentro de cada tamaño, en el orden del catálogo.
    """
    inicial = estado_inicial(programa)
    grafos = [GrafoVariante((), (), inicial)]
    descartadas: list[dict] = []
    aplicables = []                       # alternativas que aplican solas (o que una reubicación puede habilitar)
    solas: dict[int, GrafoVariante] = {}  # posición en `aplicables` -> su grafo (no se recalcula)
    rechazadas = []                       # (alternativa, fila) descartadas solas
    for a in _alternativas(catalogo):
        r = _aplicar(a, inicial, programa, catalogo)
        if isinstance(r, Descarte):
            rechazadas.append((a, fila_descartada(programa, (a.id,), r.motivo)))
        elif isinstance(r, Aplicada):
            solas[len(aplicables)] = GrafoVariante((a.id,), (r.cambio,), r.estado)
            aplicables.append(a)
    reubicaciones = [a for a in aplicables if a.clase == REUBICACION]
    dependientes = set()                  # descartadas solas que una reubicación aplicable podría habilitar
    for a, fila in rechazadas:
        descartadas.append(fila)
        if a.clase != REUBICACION and any(r.tipos & a.tipos for r in reubicaciones):
            dependientes.add(len(aplicables))
            aplicables.append(a)

    ids_dependientes = frozenset(aplicables[i].id for i in dependientes)

    def habilitada(combo) -> bool:
        return all(any(r.clase == REUBICACION and r.tipos & a.tipos for r in combo)
                   for a in combo if aplicables.index(a) in dependientes)

    for k in range(1, min(len(aplicables), catalogo.alternativas.max_cambios) + 1):
        for posiciones in combinations(range(len(aplicables)), k):
            combo = tuple(aplicables[i] for i in posiciones)
            if not (_compatibles(combo, ids_dependientes) and habilitada(combo)):
                continue
            gv = solas[posiciones[0]] if k == 1 else _aplicar_combinacion(inicial, combo, programa, catalogo)
            if isinstance(gv, str):
                descartadas.append(fila_descartada(programa, tuple(a.id for a in combo), gv))
            elif gv is not None:
                grafos.append(gv)
    return grafos, descartadas
