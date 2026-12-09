"""Intercambios (D5, D6): reemplazan un espacio opcional por otro tipo del catálogo en su mismo piso."""
from __future__ import annotations

from dataclasses import replace

from programa_34.comun.numeros import r1
from programa_34.m4_variantes.alternativas.comprobaciones import comprobar_util
from programa_34.m4_variantes.alternativas.estado import Aplicada, Descarte, Estado, mover_util, relaciones_de
from programa_34.m4_variantes.modelos import EPS, Catalogo, Espacio, Intercambio, Programa, TipoCatalogo


def _motivo_planta(nuevo_tipo: TipoCatalogo, piso: int, estado: Estado, programa: Programa) -> str | None:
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


def aplicar_intercambio(estado: Estado, intercambio: Intercambio, programa: Programa,
                        catalogo: Catalogo) -> Aplicada | Descarte | None:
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
    por_piso, total = mover_util(estado, quitar, poner)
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


def area_tope(e: Espacio, catalogo: Catalogo) -> float:
    """Área máxima de catálogo de un espacio (un fusionado: la suma de las de sus partes)."""
    return sum(catalogo.tipos[t].area_max_m2 * (e.unidades if t == e.tipo else 1)
               for t in e.tipos_cubiertos if t in catalogo.tipos) or e.area_m2


def _repartir_sobrante(espacios: tuple, viejo: Espacio, nuevo: Espacio, catalogo: Catalogo):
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


def _reemplazable(estado: Estado, intercambio: Intercambio, programa: Programa,
                  catalogo: Catalogo) -> Espacio | Descarte | None:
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


def _espacio_intercambiado(viejo: Espacio, intercambio: Intercambio, programa: Programa, catalogo: Catalogo) -> Espacio:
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


def _relaciones_intercambio(estado: Estado, viejo: Espacio, nuevo: Espacio, espacios: tuple,
                            catalogo: Catalogo) -> tuple:
    """Fuera las del viejo; las del nuevo salen del catálogo, con las unidades del vecino en su mismo piso
    (como en programa@4: entre pisos solo se relacionan las filas de un mismo `vertical`)."""
    relaciones = [(a, b, r) for a, b, r in estado.relaciones if viejo.id not in (a, b)]
    return tuple(relaciones + relaciones_de([nuevo], espacios, catalogo))
