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

from programa_34.comun.numeros import r1
from programa_34.m4_variantes.modelos import EPS, Espacio, planta_yaml, texto_planta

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
    fusiones: int
    intercambios: int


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
    if len({p.computa_util for p in partes}) > 1:
        detalle = ", ".join(f"{p.id} {'útil' if p.computa_util else 'no útil'}" for p in partes)
        return Descarte(f"mezcla espacios útiles y no útiles ({detalle})")
    if len({p.planta for p in partes}) > 1:
        detalle = ", ".join(f"{p.id} en {texto_planta(p.planta)}" for p in partes)
        return Descarte(f"espacios en pisos distintos ({detalle})")
    ids_partes = {p.id for p in partes}
    nuevo_id = f"{fusion.en}_1"
    if any(e.id == nuevo_id for e in estado.espacios if e.id not in ids_partes):
        return Descarte(f"ya existe un espacio {nuevo_id}")

    relaciones = _relaciones_fusion(estado.relaciones, ids_partes, nuevo_id)
    if isinstance(relaciones, Descarte):
        return relaciones

    area = r1(sum(p.area_m2 for p in partes))
    cubre = tuple(dict.fromkeys(t for p in partes for t in p.tipos_cubiertos))   # unión, en el orden de las partes
    nuevo = Espacio(id=nuevo_id, tipo=fusion.en, zona=fusion.zona, area_m2=area, planta=partes[0].planta,
                    lado_min_m=fusion.lado_min_m, paso=fusion.paso, computa_util=partes[0].computa_util,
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
              "planta": planta_yaml(nuevo.planta), "cubre": list(cubre)}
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

@dataclass(frozen=True)
class _Alternativa:
    id: str
    tipos: frozenset
    es_fusion: bool
    regla: object              # modelos.Fusion o modelos.Intercambio


def _alternativas(catalogo) -> list[_Alternativa]:
    """Las alternativas del catálogo en su orden canónico: fusiones y luego intercambios."""
    alt = catalogo.alternativas
    return ([_Alternativa(f.id, frozenset(f.tipos), True, f) for f in alt.fusiones]
            + [_Alternativa(i.id, frozenset((i.de, i.a)), False, i) for i in alt.intercambios])


def _aplicar(a: _Alternativa, estado: Estado, programa, catalogo) -> Aplicada | Descarte | None:
    """Aplica una alternativa y revisa el estado que deja: útil (fusiones) y dependencias (todas)."""
    if a.es_fusion:
        r = aplicar_fusion(estado, a.regla)
        if isinstance(r, Aplicada) and (motivo := comprobar_util(r.estado, programa)):
            return Descarte(motivo)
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
    por_piso, total = _mover_util(estado, [viejo], [nuevo])
    espacios = tuple(nuevo if e.id == viejo.id else e for e in estado.espacios)
    nuevo_estado = replace(estado, espacios=espacios, util_por_piso=por_piso, util_m2=total)
    motivo = comprobar_util(nuevo_estado, programa)
    if motivo:
        return Descarte(motivo)
    nuevo_estado = replace(nuevo_estado, relaciones=_relaciones_intercambio(estado, viejo, nuevo, espacios, catalogo))
    cambio = {"alternativa": intercambio.id, "intercambiar": viejo.id, "por": nuevo.id, "area_m2": nuevo.area_m2, "planta": nuevo.planta}
    return Aplicada(nuevo_estado, cambio)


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
    """Datos de catálogo del tipo nuevo; el área escala igual que la del reemplazado."""
    tipo_nuevo = catalogo.tipos[intercambio.a]
    factor = viejo.area_m2 / catalogo.tipos[intercambio.de].area(programa.nivel)
    return Espacio(id=f"{intercambio.a}_1", tipo=intercambio.a, zona=tipo_nuevo.zona,
                   area_m2=r1(tipo_nuevo.area(programa.nivel) * factor), planta=viejo.planta,
                   lado_min_m=tipo_nuevo.lado_min_m, paso=tipo_nuevo.paso, computa_util=tipo_nuevo.computa_util,
                   cuenta_como=tipo_nuevo.cuenta_como)


def _relaciones_intercambio(estado: Estado, viejo: Espacio, nuevo: Espacio, espacios: tuple, catalogo) -> tuple:
    """Fuera las del viejo; las del nuevo salen del catálogo, con las unidades del vecino en su mismo piso
    (como en programa@4: entre pisos solo se relacionan las filas de un mismo `vertical`)."""
    relaciones = [(a, b, r) for a, b, r in estado.relaciones if viejo.id not in (a, b)]
    for a, b, rel in catalogo.relaciones_orden:
        if nuevo.tipo not in (a, b):
            continue
        otro = b if a == nuevo.tipo else a
        relaciones += [(nuevo.id, e.id, rel) for e in espacios if e.tipo == otro and e.planta == nuevo.planta]
    return tuple(relaciones)


def _compatibles(combo) -> bool:
    """Las alternativas de una combinación no pueden compartir tipos (D4)."""
    return not any(x.tipos & y.tipos for x, y in combinations(combo, 2))


def _fila_descartada(programa, ids: tuple, motivo: str) -> dict:
    return {"programa": programa.id, "alternativa": "+".join(ids), "motivo": motivo}


def _aplicar_combinacion(inicial: Estado, combo: tuple, programa, catalogo) -> GrafoVariante | str:
    """Aplica primero los intercambios y luego las fusiones; el motivo si alguna falla."""
    estado, cambios = inicial, []
    for a in [a for a in combo if not a.es_fusion] + [a for a in combo if a.es_fusion]:
        r = _aplicar(a, estado, programa, catalogo)
        if not isinstance(r, Aplicada):
            return r.motivo if isinstance(r, Descarte) else f"{a.id} deja de aplicar en la combinación"
        estado = r.estado
        cambios.append(r.cambio)
    n_fus = sum(1 for a in combo if a.es_fusion)
    return GrafoVariante(tuple(a.id for a in combo), tuple(cambios), estado, n_fus, len(combo) - n_fus)


def grafos_de_programa(programa, catalogo) -> tuple[list[GrafoVariante], list[dict]]:
    """Todos los grafos candidatos de un programa en orden canónico, y sus `descartadas`.

    Orden canónico: el base, luego las alternativas solas en el orden del catálogo, luego las
    combinaciones por número de alternativas y, dentro de cada tamaño, en el orden del catálogo.
    """
    inicial = estado_inicial(programa)
    grafos = [GrafoVariante((), (), inicial, 0, 0)]
    descartadas: list[dict] = []
    aplicables = []                       # alternativas que aplican solas
    solas: dict[int, GrafoVariante] = {}  # posición en `aplicables` -> su grafo (no se recalcula)
    for a in _alternativas(catalogo):
        r = _aplicar(a, inicial, programa, catalogo)
        if isinstance(r, Descarte):
            descartadas.append(_fila_descartada(programa, (a.id,), r.motivo))
        elif isinstance(r, Aplicada):
            solas[len(aplicables)] = GrafoVariante((a.id,), (r.cambio,), r.estado, int(a.es_fusion),
                                                   int(not a.es_fusion))
            aplicables.append(a)

    for k in range(1, len(aplicables) + 1):
        for posiciones in combinations(range(len(aplicables)), k):
            combo = tuple(aplicables[i] for i in posiciones)
            if not _compatibles(combo):
                continue
            gv = solas[posiciones[0]] if k == 1 else _aplicar_combinacion(inicial, combo, programa, catalogo)
            if isinstance(gv, str):
                descartadas.append(_fila_descartada(programa, tuple(a.id for a in combo), gv))
            else:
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
