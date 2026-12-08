"""Selección de opcionales: mochila con dependencias y capacidad por piso (crítica 5).

Puntaje = Σ prioridad × cantidad + peso_afinidad × Σ valor de relación por par de tipos
presentes. Con `max_opcionales_completa` candidatos o menos se usa búsqueda completa;
con más, búsqueda en haz de ancho `ancho_haz` (con 1 equivale al método voraz).
El desempate es estable: a igual puntaje gana la lista de ids ordenada menor.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from typing import Callable

from programa_34.m3_programa.modelos import Catalogo


@dataclass(frozen=True)
class ResultadoMochila:
    elegidos: tuple            # tipos opcionales elegidos, en el orden de `candidatos`
    puntaje: float
    metodo: str                # completa | haz
    asignacion: object         # lo que devolvió `factible` para la mejor selección


def puntaje(catalogo: Catalogo, tipos: dict) -> float:
    """tipos = {tipo: cantidad} de todo lo presente (núcleo + opcionales)."""
    prioridades = sum(catalogo.espacios[t].prioridad * n for t, n in tipos.items())
    ids = sorted(tipos)
    relaciones = sum(catalogo.valor(a, b) for a, b in combinations(ids, 2))
    return prioridades + catalogo.peso_afinidad * relaciones


def seleccionar(catalogo: Catalogo, nucleo: dict, candidatos: dict,
                factible: Callable[[dict], object | None],
                metodo: str | None = None, ancho_haz: int | None = None) -> ResultadoMochila | None:
    """Elige el subconjunto de `candidatos` de mayor puntaje que cumple dependencias y es factible.

    `factible(tipos)` recibe {tipo: cantidad} (núcleo + elegidos) y devuelve un objeto
    (por ejemplo la asignación de plantas) o None si no cabe. Devuelve None si ni el
    núcleo solo es factible.
    """
    orden = list(candidatos)
    if metodo is None:
        metodo = "completa" if len(orden) <= catalogo.max_opcionales_completa else "haz"
    ancho = ancho_haz if ancho_haz is not None else catalogo.ancho_haz
    cache: dict[frozenset, object | None] = {}

    def tipos_de(estado: frozenset) -> dict:
        d = dict(nucleo)
        for t in orden:
            if t in estado:
                d[t] = candidatos[t]
        return d

    def evaluar(estado: frozenset):
        if estado not in cache:
            cache[estado] = factible(tipos_de(estado))
        return cache[estado]

    def dependencias_ok(estado: frozenset) -> bool:
        presentes = set(nucleo) | estado
        return all(r in presentes for t in estado for r in catalogo.espacios[t].requiere)

    claves: dict[frozenset, tuple] = {}

    def clave(estado: frozenset) -> tuple:
        """(−puntaje, ids ordenados): orden total, menor es mejor. Se calcula una vez por estado."""
        if estado not in claves:
            claves[estado] = (-round(puntaje(catalogo, tipos_de(estado)), 9), tuple(sorted(estado)))
        return claves[estado]

    vacio = frozenset()
    if evaluar(vacio) is None:
        return None
    mejor = vacio

    if metodo == "completa":
        # El mejor es el de menor clave entre los factibles. Se recorren de mejor a peor y se
        # evalúa (lo caro) hasta el primero factible; el vacío es factible, así que corta ahí.
        n = len(orden)
        estados = (frozenset(orden[i] for i in range(n) if mascara >> i & 1) for mascara in range(1, 1 << n))
        tope = clave(vacio)
        for estado in sorted((e for e in estados if dependencias_ok(e) and clave(e) < tope), key=clave):
            if evaluar(estado) is not None:
                mejor = estado
                break
    elif metodo == "haz":
        frontera = [vacio]
        vistos = {vacio}
        while frontera:
            nuevos = []
            for estado in frontera:
                for t in orden:
                    if t in estado:
                        continue
                    sig = estado | {t}
                    if sig in vistos:
                        continue
                    vistos.add(sig)
                    if dependencias_ok(sig) and evaluar(sig) is not None:
                        nuevos.append(sig)
            nuevos.sort(key=clave)
            frontera = nuevos[:ancho]
            if frontera and clave(frontera[0]) < clave(mejor):   # clave memorizada: no se recalcula
                mejor = frontera[0]
    else:
        raise ValueError(f"metodo desconocido: {metodo}")

    elegidos = tuple(t for t in orden if t in mejor)
    return ResultadoMochila(elegidos=elegidos, puntaje=puntaje(catalogo, tipos_de(mejor)),
                            metodo=metodo, asignacion=evaluar(mejor))
