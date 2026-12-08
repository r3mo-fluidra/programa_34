"""Alternativas del catálogo sobre el grafo de un programa: fusiones, intercambios y reubicaciones.

Cada alternativa se prueba sobre un `Estado` (espacios, relaciones y útil por piso) y da:
- `None`: no aplica (falta algún tipo en el programa); no se reporta;
- un `Descarte(motivo)`: aplicaría, pero viola una regla; va a `descartadas`;
- un `Aplicada(estado, cambio)`: el estado nuevo y la fila de `cambios` que lo describe.

Las alternativas que no comparten tipos se combinan (D4); una reubicación sí se combina con lo que
comparta su tipo (primero se mueve, luego se fusiona). Una variante lleva como mucho `max_cambios`.
Dentro de una combinación se aplican primero los intercambios, luego las reubicaciones y al final las
fusiones, cada grupo en el orden del catálogo,
y `cambios` se escribe en ese mismo orden: así el módulo 5 puede reproducir la variante
aplicando los cambios uno tras otro.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from itertools import combinations

from programa_34.comun.numeros import r1
from programa_34.m4_variantes.modelos import EPS, Espacio, texto_planta

# Precedencia cuando las partes de una fusión tienen relaciones distintas con un mismo vecino (D3).
# indirecta («cercano, con un recinto de por medio») ya cumple negativa («no contiguo»), así que gana sobre ella;
# directa + negativa es un conflicto (la fusión se descarta).
_GANA = ("directa", "indirecta", "negativa")
_EN_CONFLICTO = {"directa", "negativa"}


@dataclass(frozen=True)
class Estado:
    espacios: tuple            # Espacio
    relaciones: tuple          # (id_a, id_b, relacion)
    util_por_piso: dict        # piso -> útil m²
    util_m2: float

    def unidades(self, tipo: str) -> list:
        return [e for e in self.espacios if e.tipo == tipo]

    def tipos_cubiertos(self) -> set:
        """Tipos presentes, contando los que cumple un espacio fusionado (B3)."""
        return {t for e in self.espacios for t in e.tipos_cubiertos}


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


def estado_inicial(programa) -> Estado:
    return Estado(espacios=programa.espacios, relaciones=programa.relaciones,
                  util_por_piso={k: v.util_m2 for k, v in programa.plantas.items()},
                  util_m2=programa.util_m2)


def aporte_util(e: Espacio) -> dict:
    """Útil que aporta un espacio a cada piso (un espacio en varios pisos se reparte por igual)."""
    if not e.computa_util:
        return {}
    return {p: e.area_m2 / len(e.pisos) for p in e.pisos}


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

def _contiguas(partes: list, relaciones: tuple) -> bool:
    """Las partes forman un subgrafo conexo por relaciones `directa` (D3: solo se fusiona lo contiguo)."""
    ids = {p.id for p in partes}
    vecinos = {i: set() for i in ids}
    for a, b, rel in relaciones:
        if rel == "directa" and a in ids and b in ids:
            vecinos[a].add(b)
            vecinos[b].add(a)
    vistos, pila = set(), [partes[0].id]
    while pila:
        x = pila.pop()
        if x not in vistos:
            vistos.add(x)
            pila += vecinos[x] - vistos
    return vistos == ids


def aplicar_fusion(estado: Estado, fusion, descuento_pct: float = 0.0,
                   proporcion_max: float | None = None) -> Aplicada | Descarte | None:
    """Contrae los espacios de `fusion.tipos` en uno solo (D1, D2, D3).

    Área = suma de las partes menos `descuento_pct`. Lado mínimo = el de la fusión o, si el área es grande,
    `sqrt(área / proporcion_max)`: un recinto de 60 m² no puede ser un pasillo de 3,4 m.
    """
    grupos = [estado.unidades(t) for t in fusion.tipos]
    if any(not g for g in grupos):
        return None
    varios = [(t, len(g)) for t, g in zip(fusion.tipos, grupos) if len(g) > 1]
    if varios:
        detalle = ", ".join(f"{t} tiene {n}" for t, n in varios)
        return Descarte(f"cada tipo debe tener exactamente una unidad ({detalle})")
    partes = [g[0] for g in grupos]
    if len({p.computa_util for p in partes}) > 1:
        detalle = ", ".join(f"{p.id} {'útil' if p.computa_util else 'no útil'}" for p in partes)
        return Descarte(f"mezcla espacios útiles y no útiles ({detalle})")
    if len({p.planta for p in partes}) > 1:
        detalle = ", ".join(f"{p.id} en {texto_planta(p.planta)}" for p in partes)
        return Descarte(f"espacios en pisos distintos ({detalle})")
    if not _contiguas(partes, estado.relaciones):
        return Descarte("partes no contiguas (no están unidas por relaciones directa)")
    ids_partes = {p.id for p in partes}
    nuevo_id = f"{fusion.en}_1"
    if any(e.id == nuevo_id for e in estado.espacios if e.id not in ids_partes):
        return Descarte(f"ya existe un espacio {nuevo_id}")

    relaciones = _relaciones_fusion(estado.relaciones, ids_partes, nuevo_id)
    if isinstance(relaciones, Descarte):
        return relaciones

    area = r1(sum(p.area_m2 for p in partes) * (1 - descuento_pct / 100))
    lado = fusion.lado_min_m
    if proporcion_max:
        lado = max(lado, r1(math.sqrt(area / proporcion_max)))
    cubre = tuple(dict.fromkeys(t for p in partes for t in p.tipos_cubiertos))   # unión, en el orden de las partes
    nuevo = Espacio(id=nuevo_id, tipo=fusion.en, zona=fusion.zona, area_m2=area, planta=partes[0].planta,
                    lado_min_m=lado, paso=fusion.paso, computa_util=partes[0].computa_util,
                    cubre=cubre)
    espacios = []
    for e in estado.espacios:
        if e.id == partes[0].id:
            espacios.append(nuevo)
        elif e.id not in ids_partes:
            espacios.append(e)
    por_piso, total = _mover_util(estado, partes, [nuevo])
    nuevo_estado = replace(estado, espacios=tuple(espacios), relaciones=relaciones,
                           util_por_piso=por_piso, util_m2=total)
    cambio = {"alternativa": fusion.id, "fusionar": [p.id for p in partes], "en": nuevo_id, "area_m2": area,
              "planta": nuevo.planta, "cubre": list(cubre)}
    return Aplicada(nuevo_estado, cambio)


def _relaciones_fusion(relaciones: tuple, ids_partes: set, nuevo_id: str) -> tuple | Descarte:
    """Las internas desaparecen; las externas pasan al espacio fusionado (D3: una por vecino)."""
    externas: dict[str, set] = {}          # vecino -> relaciones con las partes (orden de aparición)
    quedan = []
    for a, b, rel in relaciones:
        dentro_a, dentro_b = a in ids_partes, b in ids_partes
        if dentro_a and dentro_b:
            continue
        if not (dentro_a or dentro_b):
            quedan.append((a, b, rel))
            continue
        externas.setdefault(b if dentro_a else a, set()).add(rel)
    nuevas = []
    for vecino, rels in externas.items():
        if _EN_CONFLICTO <= rels:
            return Descarte(f"relaciones en conflicto con {vecino}: directa y negativa")
        nuevas.append((nuevo_id, vecino, next(r for r in _GANA if r in rels)))
    return tuple(quedan + nuevas)


# --------------------------------------------------------------------------- combinaciones

FUSION, INTERCAMBIO, REUBICACION = "fusion", "intercambio", "reubicacion"
_ORDEN_APLICACION = {INTERCAMBIO: 0, REUBICACION: 1, FUSION: 2}


@dataclass(frozen=True)
class _Alternativa:
    id: str
    tipos: frozenset
    clase: str                 # FUSION | INTERCAMBIO | REUBICACION
    regla: object              # modelos.Fusion, modelos.Intercambio o modelos.Reubicacion


def _alternativas(catalogo) -> list[_Alternativa]:
    """Las alternativas del catálogo en su orden canónico: fusiones, intercambios y reubicaciones."""
    alt = catalogo.alternativas
    return ([_Alternativa(f.id, frozenset(f.tipos), FUSION, f) for f in alt.fusiones]
            + [_Alternativa(i.id, frozenset((i.de, i.a)), INTERCAMBIO, i) for i in alt.intercambios]
            + [_Alternativa(r.id, frozenset((r.tipo,)), REUBICACION, r) for r in alt.reubicaciones])


def _aplicar(a: _Alternativa, estado: Estado, programa, catalogo) -> Aplicada | Descarte | None:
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
    viejo = _reemplazable(estado, intercambio, programa, catalogo)
    if viejo is None or isinstance(viejo, Descarte):
        return viejo
    nuevo = _espacio_intercambiado(viejo, intercambio, programa, catalogo)
    espacios = tuple(nuevo if e.id == viejo.id else e for e in estado.espacios)
    repartido = _repartir_sobrante(espacios, viejo, nuevo, catalogo)
    if isinstance(repartido, Descarte):
        return repartido
    espacios, cambiados = repartido
    nuevo = next(e for e in espacios if e.id == nuevo.id)
    quitar = [viejo] + [a for a, _ in cambiados if a.id != nuevo.id]
    poner = [nuevo] + [d for _, d in cambiados if d.id != nuevo.id]
    por_piso, total = _mover_util(estado, quitar, poner)
    nuevo_estado = replace(estado, espacios=espacios, util_por_piso=por_piso, util_m2=total)
    motivo = comprobar_util(nuevo_estado, programa)
    if motivo:
        return Descarte(motivo)
    nuevo_estado = replace(nuevo_estado, relaciones=_relaciones_intercambio(estado, viejo, nuevo, espacios, catalogo))
    cambio = {"alternativa": intercambio.id, "intercambiar": viejo.id, "por": nuevo.id, "area_m2": nuevo.area_m2,
              "planta": nuevo.planta}
    otros = [(a, d) for a, d in cambiados if d.id != nuevo.id]
    if otros:
        cambio["area_a"] = [{"espacio": d.id, "area_m2": r1(d.area_m2 - a.area_m2)} for a, d in otros]
    return Aplicada(nuevo_estado, cambio)


def area_tope(e: Espacio, catalogo) -> float:
    """Área máxima de catálogo de un espacio (un fusionado: la suma de las de sus partes)."""
    return sum(catalogo.tipos[t].area_max_m2 * (e.unidades if t == e.tipo else 1)
               for t in e.tipos_cubiertos if t in catalogo.tipos) or e.area_m2


def _repartir_sobrante(espacios: tuple, viejo: Espacio, nuevo: Espacio, catalogo):
    """D5/H4: el área útil que el nuevo no usa se reparte en el mismo piso sin pasar el máximo de catálogo de nadie:
    primero los del mismo grupo que el viejo (otro estar), luego los de su zona (de mayor a menor) y al final el
    propio nuevo. Si no cabe, Descarte. Devuelve (espacios, [(antes, después), ...])."""
    sobra = r1(viejo.area_m2 - nuevo.area_m2)
    if sobra <= EPS or not viejo.computa_util:
        return espacios, []
    tipo_viejo = catalogo.tipos.get(viejo.tipo)
    grupo = tipo_viejo.grupo if tipo_viejo else None

    def del_grupo(e) -> bool:
        return grupo is not None and any(
            (catalogo.tipos[t].grupo if t in catalogo.tipos else None) == grupo for t in e.tipos_cubiertos)
    vecinos = sorted((e for e in espacios if e.id != nuevo.id and e.planta == viejo.planta and e.computa_util
                      and not e.varios_pisos and e.unidades == 1), key=lambda e: (-e.area_m2, e.id))
    orden = ([e for e in vecinos if del_grupo(e)] + [e for e in vecinos if not del_grupo(e) and e.zona == viejo.zona]
             + [nuevo])
    cambiados = []
    por_id = {e.id: e for e in espacios}
    for e in orden:
        if sobra <= EPS:
            break
        agrega = r1(min(sobra, area_tope(e, catalogo) - e.area_m2))
        if agrega <= EPS:
            continue
        despues = replace(e, area_m2=r1(e.area_m2 + agrega))
        por_id[e.id] = despues
        cambiados.append((e, despues))
        sobra = r1(sobra - agrega)
    if sobra > EPS:
        return Descarte(f"el área que libera {viejo.id} ({r1(viejo.area_m2 - nuevo.area_m2)} m²) no cabe en los "
                        f"espacios del piso {viejo.planta} sin pasar su máximo de catálogo")
    return tuple(por_id[e.id] for e in espacios), cambiados


def _reemplazable(estado: Estado, intercambio, programa, catalogo) -> Espacio | Descarte | None:
    """El espacio que se reemplaza; None si no aplica; Descarte si viola una regla."""
    viejos = estado.unidades(intercambio.de)
    if not viejos:
        return None
    if intercambio.de not in programa.opcionales:
        return Descarte(f"{intercambio.de} lo pide el brief (está en el núcleo del programa)")
    if len(viejos) > 1:
        return Descarte(f"cada tipo debe tener exactamente una unidad ({intercambio.de} tiene {len(viejos)})")
    viejo = viejos[0]
    if estado.unidades(intercambio.a) or intercambio.a in estado.tipos_cubiertos():
        return Descarte(f"el tipo destino {intercambio.a} ya existe en el programa")
    nuevo_id = f"{intercambio.a}_1"
    if any(e.id == nuevo_id for e in estado.espacios):
        return Descarte(f"ya existe un espacio {nuevo_id}")
    if viejo.varios_pisos:
        return Descarte(f"{viejo.id} ocupa varios pisos")
    tipo_nuevo = catalogo.tipos[intercambio.a]
    motivo = _motivo_planta(tipo_nuevo, viejo.planta, estado, programa)
    if motivo:
        return Descarte(motivo)
    presentes = {t for e in estado.espacios if e.id != viejo.id for t in e.tipos_cubiertos}
    faltan = [t for t in tipo_nuevo.requiere if t not in presentes]
    if faltan:
        return Descarte(f"{intercambio.a} requiere {', '.join(faltan)}, que no está en el programa")
    return viejo


def _espacio_intercambiado(viejo: Espacio, intercambio, programa, catalogo) -> Espacio:
    """Datos de catálogo del tipo nuevo; el área escala igual que la del reemplazado, sin salir del rango del
    catálogo ni bajar de lado² (D5: el recinto tiene que caber) ni pasar del área del reemplazado."""
    tipo_nuevo = catalogo.tipos[intercambio.a]
    factor = viejo.area_m2 / catalogo.tipos[intercambio.de].area(programa.nivel)
    piso = max(tipo_nuevo.area_min_m2, tipo_nuevo.lado_min_m ** 2)
    area = min(max(tipo_nuevo.area(programa.nivel) * factor, piso), tipo_nuevo.area_max_m2)
    area = max(min(area, viejo.area_m2), piso)
    return Espacio(id=f"{intercambio.a}_1", tipo=intercambio.a, zona=tipo_nuevo.zona,
                   area_m2=r1(area), planta=viejo.planta,
                   lado_min_m=tipo_nuevo.lado_min_m, paso=tipo_nuevo.paso, computa_util=tipo_nuevo.computa_util,
                   cuenta_como=tipo_nuevo.cuenta_como)


def _relaciones_intercambio(estado: Estado, viejo: Espacio, nuevo: Espacio, espacios: tuple, catalogo) -> tuple:
    """Fuera las del viejo; las del nuevo salen del catálogo, con las unidades del vecino en su mismo piso
    (como en programa@4: entre pisos solo se relacionan las filas de un mismo `vertical`)."""
    relaciones = [(a, b, r) for a, b, r in estado.relaciones if viejo.id not in (a, b)]
    return tuple(relaciones + _relaciones_de([nuevo], espacios, catalogo))


def _relaciones_de(nuevos: list, espacios: tuple, catalogo) -> list:
    """Relaciones del catálogo de los espacios `nuevos` con los del mismo piso (y entre ellos, una vez)."""
    ids_nuevos = {e.id for e in nuevos}
    salida, vistos = [], set()
    for n in nuevos:
        for a, b, rel in catalogo.relaciones_orden:
            if n.tipo not in (a, b):
                continue
            otro = b if a == n.tipo else a
            for e in espacios:
                if e.id == n.id or e.planta != n.planta or otro not in e.tipos_cubiertos:
                    continue
                par = frozenset((n.id, e.id))
                if e.id in ids_nuevos and par in vistos:
                    continue
                vistos.add(par)
                salida.append((n.id, e.id, rel))
    return salida


# --------------------------------------------------------------------------- reubicaciones

def aplicar_reubicacion(estado: Estado, reub, programa, catalogo) -> Aplicada | Descarte | None:
    """Lleva el tipo `reub.tipo` (y lo que va en su misma planta) al piso `reub.a_planta` (D4).

    No aplica si el programa tiene un solo piso, si el tipo no está, si ya está en ese piso o si falta en el
    destino algún tipo de `reub.requiere_en_planta`. Se descarta si
    el tipo es de planta obligatoria (`baja` o `todas`), ocupa varios pisos o no cabe en la capacidad del piso.
    """
    if programa.pisos < 2 or reub.a_planta not in programa.plantas:
        return None
    movidos = [e for e in estado.espacios if reub.tipo in e.tipos_cubiertos]
    if not movidos or all(e.planta == reub.a_planta for e in movidos):
        return None
    tipo = catalogo.tipos.get(reub.tipo)
    if tipo is not None and tipo.planta in ("baja", "todas") and reub.a_planta != 1:
        return Descarte(f"{reub.tipo} tiene planta obligatoria {tipo.planta}")
    en_destino = {t for e in estado.espacios if e.planta == reub.a_planta for t in e.tipos_cubiertos}
    faltan = [t for t in reub.requiere_en_planta if t not in en_destino]
    if faltan:                                  # condición de la regla, no una violación: no aplica
        return None
    arrastra = {t.id for t in catalogo.tipos.values() if t.misma_planta_que == reub.tipo}
    movidos += [e for e in estado.espacios if e not in movidos and set(e.tipos_cubiertos) & arrastra]
    if any(e.varios_pisos for e in movidos):
        return Descarte(f"{reub.tipo} ocupa varios pisos")
    nuevos = [replace(e, planta=reub.a_planta) for e in movidos]
    por_id = {e.id: e for e in nuevos}
    espacios = tuple(por_id.get(e.id, e) for e in estado.espacios)
    por_piso, total = _mover_util(estado, movidos, nuevos)
    ids = set(por_id)
    relaciones = [(a, b, r) for a, b, r in estado.relaciones if a not in ids and b not in ids]
    nuevo_estado = replace(estado, espacios=espacios, util_por_piso=por_piso, util_m2=total,
                           relaciones=tuple(relaciones + _relaciones_de(nuevos, espacios, catalogo)))
    motivo = comprobar_util(nuevo_estado, programa)
    if motivo:
        return Descarte(motivo)
    cambio = {"alternativa": reub.id, "reubicar": [e.id for e in movidos], "a_planta": reub.a_planta}
    return Aplicada(nuevo_estado, cambio)


def _compatibles(combo, dependientes: frozenset = frozenset()) -> bool:
    """Las alternativas de una combinación no pueden compartir tipos (D4), salvo una reubicación con una
    alternativa que solo aplica después de ella (`dependientes`): primero se mueve el tipo y después la otra
    lo usa en su piso nuevo."""
    def permitido(x, y) -> bool:
        return (x.clase == REUBICACION and y.id in dependientes) or (y.clase == REUBICACION and x.id in dependientes)
    return not any(x.tipos & y.tipos and not permitido(x, y) for x, y in combinations(combo, 2))


def _fila_descartada(programa, ids: tuple, motivo: str) -> dict:
    return {"programa": programa.id, "alternativa": "+".join(ids), "motivo": motivo}


def _aplicar_combinacion(inicial: Estado, combo: tuple, programa, catalogo) -> GrafoVariante | str | None:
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


def grafos_de_programa(programa, catalogo) -> tuple[list[GrafoVariante], list[dict]]:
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
            rechazadas.append((a, _fila_descartada(programa, (a.id,), r.motivo)))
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
                descartadas.append(_fila_descartada(programa, tuple(a.id for a in combo), gv))
            elif gv is not None:
                grafos.append(gv)
    return grafos, descartadas


def comprobar_dependencias(estado: Estado, catalogo) -> str | None:
    """Motivo si algún espacio queda sin un tipo de su `requiere` o lejos de su `misma_planta_que` (B3).

    Cuenta los tipos que cumple un espacio fusionado. Los tipos que no están en el catálogo
    (los creados por una fusión) no tienen dependencias propias.
    """
    cubiertos = estado.tipos_cubiertos()
    for e in estado.espacios:
        tipo = catalogo.tipos.get(e.tipo)
        if tipo is None:
            continue
        for r in tipo.requiere:
            if r not in cubiertos:
                return f"{e.id} requiere {r}, que ya no está en el programa"
        ref = tipo.misma_planta_que
        if ref is None:
            continue
        refs = [x for x in estado.espacios if ref in x.tipos_cubiertos]
        if not refs:
            return f"{e.id} va en la planta de {ref}, que ya no está en el programa"
        if any(e.planta not in x.pisos for x in refs):
            return f"{e.id} debe ir en la misma planta que {ref}"
    return None


def comprobar_grupos(estado: Estado, programa, catalogo) -> str | None:
    """Motivo si el estado se queda sin ningún tipo de un grupo que el programa tenía (p. ej. sin estar).

    Cuenta los tipos que cumple un espacio fusionado: un great room sigue siendo un estar."""
    def grupos(tipos) -> set:
        return {catalogo.tipos[t].grupo for t in tipos if t in catalogo.tipos and catalogo.tipos[t].grupo}
    faltan = grupos(e.tipo for e in programa.espacios) - grupos(estado.tipos_cubiertos())
    if faltan:
        return f"el programa se queda sin {', '.join(sorted(faltan))}"
    return None


def comprobar_util(estado: Estado, programa) -> str | None:
    """Motivo si el estado excede la capacidad útil de algún piso o el tope útil del programa."""
    for piso, util in sorted(estado.util_por_piso.items()):
        cap = programa.plantas[piso].capacidad_util_m2
        if util > cap + EPS:
            return f"excede la capacidad útil del piso {piso} ({r1(util)} > {cap} m²)"
    if estado.util_m2 > programa.tope_util_m2 + EPS:
        return f"excede tope_util_m2 ({r1(estado.util_m2)} > {programa.tope_util_m2} m²)"
    return None
