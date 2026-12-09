"""Estado de un grafo candidato y lo que devuelve cada alternativa al aplicarse."""
from __future__ import annotations

from dataclasses import dataclass

from programa_34.m4_variantes.modelos import Catalogo, Espacio, Programa


@dataclass(frozen=True)
class Estado:
    espacios: tuple[Espacio, ...]
    relaciones: tuple[tuple[str, str, str], ...]   # (id_a, id_b, relacion)
    util_por_piso: dict[int, float]                # piso -> útil m²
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


def fila_descartada(programa: Programa, ids: tuple, motivo: str) -> dict:
    """Fila de `descartadas`: las alternativas unidas con `+`; sin ninguna, el programa base."""
    return {"programa": programa.id, "alternativa": "+".join(ids) or "(base)", "motivo": motivo}


def estado_inicial(programa: Programa) -> Estado:
    return Estado(espacios=programa.espacios, relaciones=programa.relaciones,
                  util_por_piso={k: v.util_m2 for k, v in programa.plantas.items()},
                  util_m2=programa.util_m2)


def aporte_util(e: Espacio) -> dict:
    """Útil que aporta un espacio a cada piso (un espacio en varios pisos se reparte por igual)."""
    if not e.computa_util:
        return {}
    return {p: e.area_m2 / len(e.pisos) for p in e.pisos}


def mover_util(estado: Estado, quitar: list, poner: list) -> tuple[dict, float]:
    por_piso = dict(estado.util_por_piso)
    total = estado.util_m2
    for signo, grupo in ((-1, quitar), (1, poner)):
        for e in grupo:
            for p, a in aporte_util(e).items():
                por_piso[p] = por_piso.get(p, 0.0) + signo * a
                total += signo * a
    return por_piso, total


def relaciones_de(nuevos: list, espacios: tuple, catalogo: Catalogo) -> list:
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
