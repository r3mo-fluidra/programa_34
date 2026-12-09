"""Implantación como parte del grafo (D2): las fachadas del lote son nodos y cada eje une un espacio con una.

`alternativas.implantacion` declara las uniones fijas (`entrada: via`), la fachada de `frente` y los ejes que
varían (`social_hacia: {une: estar, valores: [fondo, via]}`). `une` es un tipo del catálogo o un grupo
(`estar`): se une el mayor espacio que lo cubre en el piso más bajo donde haya uno (un great room cubre la sala
familiar; el dormitorio principal puede estar arriba: su ventana también mira a una fachada). Un eje sin espacio
que unir vale `None` (p. ej. el garaje sin vehículos), así que no multiplica las variantes. Lo de un piso alto no
cuenta para el frente ni para la planaridad del piso 1.

Con el ancho útil del lote (`02_envolvente.yaml`) se descartan las implantaciones que no caben (H2):
- la suma de los lados mínimos de lo que da al `frente` no puede pasar el ancho útil;
- un valor con `holgura_m` (garaje lateral: maniobra) exige ancho útil >= lado del espacio + holgura.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product

from programa_34.m4_variantes.modelos import TOL, Catalogo


@dataclass(frozen=True)
class Opcion:
    """Una implantación posible de un grafo."""

    implantacion: dict           # {eje: valor | None}
    fachadas: tuple              # ((id de espacio, fachada), ...) ordenadas
    preferencia: float | None    # término `implantacion` del puntaje (0 a 1); None si ningún eje aplica


def _espacio_de(espacios, une: str, catalogo: Catalogo):
    """El mayor espacio que cubre el tipo `une` o un tipo del grupo `une`, en el piso más bajo donde haya uno
    (el estar, en el 1; el dormitorio principal, donde esté: su ventana también mira a una fachada, D19)."""
    def cubre(e) -> bool:
        return any(t == une or (t in catalogo.tipos and catalogo.tipos[t].grupo == une) for t in e.tipos_cubiertos)
    candidatos = [e for e in espacios if cubre(e)]
    return max(candidatos, key=lambda e: (-e.planta, e.area_m2, e.id), default=None)


def _cabe(uniones: list, holguras: list, por_id: dict, imp, ancho: float | None) -> bool:
    if ancho is None:
        return True
    if any(por_id[i].lado_min_m + h > ancho + TOL for i, h in holguras):
        return False
    al_frente = {i for i, f in uniones if f == imp.frente and por_id[i].planta == 1}   # lo de arriba vuela
    return sum(por_id[i].lado_min_m for i in al_frente) <= ancho + TOL


def opciones(espacios, catalogo: Catalogo) -> list[Opcion]:
    """Las implantaciones que caben en el lote, en el orden del catálogo (el primer eje varía más lento)."""
    imp = catalogo.alternativas.implantacion
    por_id = {e.id: e for e in espacios}
    fijas = []
    for tipo, fachada in imp.fijas:
        e = _espacio_de(espacios, tipo, catalogo)
        if e is not None:
            fijas.append((e.id, fachada))
    ejes = []
    for eje in imp.ejes:
        e = _espacio_de(espacios, eje.une, catalogo)
        ejes.append((eje, e.id if e is not None else None, eje.valores if e is not None else (None,)))
    salida = []
    for valores in product(*(v for _, _, v in ejes)):
        uniones = list(fijas) + [(eid, val) for (_, eid, _), val in zip(ejes, valores) if eid is not None]
        holguras = [(eid, dict(eje.holgura_m).get(val, 0.0)) for (eje, eid, _), val in zip(ejes, valores)
                    if eid is not None]
        if not _cabe(uniones, holguras, por_id, imp, catalogo.ancho_util_m):
            continue
        prefs = [dict(eje.preferencia).get(val, 1.0) for (eje, eid, _), val in zip(ejes, valores) if eid is not None]
        salida.append(Opcion({eje.nombre: val for (eje, _, _), val in zip(ejes, valores)},
                             tuple(sorted(set(uniones))), sum(prefs) / len(prefs) if prefs else None))
    return salida
