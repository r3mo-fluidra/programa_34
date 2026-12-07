"""Qué espacios existen en cada caso: núcleo, opcionales y elegibles por nivel.

El código no conoce ids: todo sale de los atributos del catálogo.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from programa_34.m3_programa.modelos import Brief, Catalogo, Espacio


def cantidad(esp: Espacio, campos: dict) -> int:
    c = esp.cantidad
    if isinstance(c, dict):
        valor = int(campos.get(c["campo"], 0))
        return max(c["min"], min(c["max"], valor))
    return int(c)


def esta_activa(esp: Espacio, campos: dict) -> bool:
    a = esp.activa
    if isinstance(a, dict):
        return campos.get(a["campo"], 0) >= a["min"]
    return bool(a)


def existe(esp: Espacio, pisos: int) -> bool:
    return esp.existe_desde_pisos is None or pisos >= esp.existe_desde_pisos


def es_nucleo(esp: Espacio, pisos: int) -> bool:
    if esp.nucleo:
        return True
    return esp.nucleo_desde_pisos is not None and pisos >= esp.nucleo_desde_pisos


def planta_efectiva(esp: Espacio, campos: dict) -> str | None:
    """Planta del catálogo, cambiada por `planta_si` cuando el campo del brief coincide."""
    ps = esp.planta_si
    if ps and campos.get(ps["campo"]) == ps["valor"]:
        return ps["planta"]
    return esp.planta


@dataclass
class Seleccion:
    """Espacios posibles de un caso (brief × pisos): tipo -> cantidad."""
    nucleo: dict = field(default_factory=dict)
    opcionales: dict = field(default_factory=dict)
    advertencias: list = field(default_factory=list)


def _clausura(catalogo: Catalogo, tipos: set[str]) -> set[str]:
    resultado = set(tipos)
    pila = list(tipos)
    while pila:
        t = pila.pop()
        for r in catalogo.espacios[t].requiere:
            if r not in resultado:
                resultado.add(r)
                pila.append(r)
    return resultado


def armar(catalogo: Catalogo, brief: Brief, pisos: int) -> Seleccion:
    """Núcleo (con forzar y sus dependencias, sin excluir) y opcionales posibles."""
    campos = brief.campos
    sel = Seleccion()
    posibles: dict[str, int] = {}
    nucleo: set[str] = set()
    for t in catalogo.orden_topologico:
        e = catalogo.espacios[t]
        if not existe(e, pisos):
            continue
        n = cantidad(e, campos)
        posibles[t] = n
        if es_nucleo(e, pisos) and esta_activa(e, campos) and n > 0:
            nucleo.add(t)

    # forzar pasa por encima de activa (y de cantidad 0), no de existe_desde_pisos
    forzados = set()
    for t in brief.forzar:
        if t not in posibles:
            sel.advertencias.append(f"forzar: {t} no existe con {pisos} piso(s)")
            continue
        forzados.add(t)
    for t in sorted(_clausura(catalogo, forzados)):
        if t not in posibles:
            sel.advertencias.append(f"forzar: {t} (dependencia) no existe con {pisos} piso(s)")
            continue
        nucleo.add(t)
        posibles[t] = max(1, posibles[t])

    # el núcleo arrastra lo que requiere
    for t in sorted(_clausura(catalogo, nucleo) - nucleo):
        if t in posibles:
            nucleo.add(t)
            posibles[t] = max(1, posibles[t])

    # excluir: quita el tipo y todo lo que dependa de él
    excluidos = set(brief.excluir)
    cambio = True
    while cambio:
        cambio = False
        for t in catalogo.orden_topologico:
            if t not in excluidos and any(r in excluidos for r in catalogo.espacios[t].requiere):
                excluidos.add(t)
                cambio = True
    for t in catalogo.orden_topologico:
        if t in excluidos and t in nucleo:
            motivo = "excluido en el brief" if t in brief.excluir else "requiere un tipo excluido"
            sel.advertencias.append(f"nucleo excluido: {t} ({motivo})")

    for t in catalogo.orden_topologico:
        if t not in posibles or t in excluidos:
            continue
        if t in nucleo:
            sel.nucleo[t] = posibles[t]
        elif esta_activa(catalogo.espacios[t], campos) and posibles[t] > 0:
            sel.opcionales[t] = posibles[t]
    return sel


def elegibles(catalogo: Catalogo, sel: Seleccion, nivel: str) -> list[str]:
    """Opcionales del nivel: prioridad >= umbral_prioridad[nivel] (null = ninguno)."""
    umbral = catalogo.umbral_prioridad.get(nivel)
    if umbral is None:
        return []
    return [t for t in sel.opcionales if catalogo.espacios[t].prioridad >= umbral]


def dependencias_cumplibles(catalogo: Catalogo, nucleo: set[str], candidatos: list[str]) -> list[str]:
    """Quita los candidatos cuyas dependencias no pueden quedar presentes."""
    vigentes = list(candidatos)
    cambio = True
    while cambio:
        cambio = False
        disponibles = set(nucleo) | set(vigentes)
        for t in list(vigentes):
            if any(r not in disponibles for r in catalogo.espacios[t].requiere):
                vigentes.remove(t)
                cambio = True
    return vigentes


@dataclass(frozen=True)
class Pieza:
    """Un tipo de espacio dentro de un caso, listo para asignar y repartir."""
    tipo: str
    cantidad: int
    area_min_m2: float      # por unidad (en `todas`: por piso)
    area_nivel_m2: float    # por unidad, objetivo del nivel
    planta: str | None
    misma_planta_que: str | None
    computa_util: bool
    en_todas: bool

    @property
    def fija(self) -> bool:
        """No participa en el reparto: ocupa todas las plantas o no computa útil."""
        return self.en_todas or not self.computa_util

    def area_ocupada_m2(self) -> float:
        """Área por unidad que ocupa en la asignación: no útil y `todas` con su área fija."""
        if not self.computa_util:
            return self.area_nivel_m2
        return self.area_min_m2


def piezas(catalogo: Catalogo, brief: Brief, tipos: dict, nivel: str) -> dict:
    """tipo -> Pieza para los tipos dados (tipo -> cantidad), en orden topológico."""
    resultado = {}
    for t in catalogo.orden_topologico:
        if t not in tipos:
            continue
        e = catalogo.espacios[t]
        amin = e.area("min")
        if e.en_todas:
            anivel = amin                 # la escalera se queda en su mínimo por piso
        elif not e.computa_util:
            anivel = e.area(nivel)        # el garaje toma el área de su nivel
        else:
            anivel = e.area(nivel)
        resultado[t] = Pieza(tipo=t, cantidad=tipos[t], area_min_m2=amin, area_nivel_m2=anivel,
                             planta=planta_efectiva(e, brief.campos), misma_planta_que=e.misma_planta_que,
                             computa_util=e.computa_util, en_todas=e.en_todas)
    return resultado
