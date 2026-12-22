"""Asignación de espacios a plantas con capacidad por piso (crítica 1).

Orden: `todas` → `baja` → `alta` → `misma_planta_que` → `cualquiera`; dentro de cada
grupo, de mayor a menor área mínima (desempate por orden del catálogo).
Al elegir el piso de una pieza se revisa junto con las que van en su misma planta
(`misma_planta_que`), para no dejar al baño principal sin lugar junto a su dormitorio.
`cualquiera` va al piso con mayor suma de relaciones con lo ya ubicado; desempata el
espacio libre (más es mejor) y luego el número de piso menor. Siempre dentro de la capacidad.

Capacidad útil libre de un piso = (huella del piso − área no útil del piso) × (1 − reserva) × factor − útil ya ubicado.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from programa_34.m3_programa.capacidad import capacidad_util_m2
from programa_34.m3_programa.modelos import EPS, Catalogo, por_piso


@dataclass
class Asignacion:
    ok: bool
    motivo: str | None = None
    piso_de: dict = field(default_factory=dict)      # tipo -> piso (int) o tupla de pisos (todas)
    util_m2: dict = field(default_factory=dict)      # piso -> útil ocupado (con áreas de asignación)
    no_util_m2: dict = field(default_factory=dict)   # piso -> área no útil

    def tipos_en(self, piso: int) -> list[str]:
        return [t for t, p in self.piso_de.items() if p == piso or (isinstance(p, tuple) and piso in p)]


class _NoCabe(Exception):
    """Corta la asignación con el motivo `plantas: ...`."""


def _orden(piezas: list) -> list:
    return sorted(piezas, key=lambda p: -p.area_min_m2 * p.cantidad)   # sorted es estable


class _Asignador:
    """Estado de una asignación: qué hay en cada piso y cuánto queda libre."""

    def __init__(self, catalogo: Catalogo, piezas: dict, pisos: int, huella_m2: dict, factor: float,
                 reserva_pct: float = 0.0):
        self.catalogo = catalogo
        self.piezas = piezas
        self.pisos = pisos
        self.huella_m2 = huella_m2
        self.factor = factor
        self.reserva_pct = reserva_pct
        self.asig = Asignacion(ok=True, util_m2=por_piso(pisos), no_util_m2=por_piso(pisos))
        self.seguidores: dict[str, list] = {}
        for q in self.con_referencia():
            self.seguidores.setdefault(q.misma_planta_que, []).append(q)

    # --- medidas -------------------------------------------------------------------------
    def con_referencia(self) -> list:
        """Piezas que van en la planta de otra que está presente."""
        return [p for p in self.piezas.values() if not p.en_todas and p.misma_planta_que in self.piezas]

    def libre(self, i: int) -> float:
        """Capacidad útil que le queda al piso i."""
        a = self.asig
        return capacidad_util_m2(self.huella_m2[i], a.no_util_m2[i], self.factor, self.reserva_pct) - a.util_m2[i]

    def necesidad(self, p) -> float:
        """Capacidad útil que consume la pieza: lo no útil quita huella, que vale área × (1 − reserva) × factor."""
        area = p.area_asignacion_m2 * p.cantidad
        return area if p.computa_util else capacidad_util_m2(area, 0.0, self.factor, self.reserva_pct)

    def necesidad_bloque(self, p) -> float:
        """La pieza más las que van en su misma planta (transitivo): se revisan juntas."""
        return self.necesidad(p) + sum(self.necesidad_bloque(q) for q in self.seguidores.get(p.tipo, []))

    def cabe(self, p, i: int, bloque: bool = True) -> bool:
        return (self.necesidad_bloque(p) if bloque else self.necesidad(p)) <= self.libre(i) + EPS

    # --- cambios -------------------------------------------------------------------------
    def poner(self, p, i: int) -> None:
        area = p.area_asignacion_m2 * p.cantidad
        if p.computa_util:
            self.asig.util_m2[i] += area
        else:
            self.asig.no_util_m2[i] += area
        self.asig.piso_de[p.tipo] = i

    def no_cabe(self, p, pisos_probados, detalle: str) -> _NoCabe:
        libres = ", ".join(f"piso {i}: {self.libre(i):.1f}" for i in pisos_probados)
        return _NoCabe(f"plantas: {p.tipo} ({self.necesidad(p):.1f} m²) no cabe{detalle} (libre {libres} m²)")

    # --- grupos --------------------------------------------------------------------------
    def en_todas(self, p) -> None:
        for i in range(1, self.pisos + 1):
            if not self.cabe(p, i, bloque=False):
                raise self.no_cabe(p, [i], f" en el piso {i}")
        for i in range(1, self.pisos + 1):
            self.asig.util_m2[i] += p.area_asignacion_m2 * p.cantidad
        self.asig.piso_de[p.tipo] = tuple(range(1, self.pisos + 1))

    def en_baja(self, p) -> None:
        if not self.cabe(p, 1):
            raise self.no_cabe(p, [1], " en el piso 1")
        self.poner(p, 1)

    def en_alta(self, p) -> None:
        for i in range(self.pisos, 0, -1):          # intenta el piso superior y baja si no cabe
            if self.cabe(p, i):
                self.poner(p, i)
                return
        raise self.no_cabe(p, list(range(self.pisos, 0, -1)), " en ningún piso")

    def en_cualquiera(self, p) -> None:
        candidatos = []
        for i in range(1, self.pisos + 1):
            if self.cabe(p, i):
                afinidad = sum(self.catalogo.valor(p.tipo, t) for t in self.asig.tipos_en(i))
                candidatos.append((-afinidad, -self.libre(i), i))
        if not candidatos:
            raise self.no_cabe(p, list(range(1, self.pisos + 1)), " en ningún piso")
        self.poner(p, min(candidatos)[2])

    def junto_a_referencia(self, p) -> bool:
        """Pone la pieza en la planta de su referencia. False si la referencia aún no tiene planta."""
        ref = self.asig.piso_de.get(p.misma_planta_que)
        if ref is None:
            return False
        if isinstance(ref, tuple):                   # referencia en todas las plantas: cualquiera
            self.en_cualquiera(p)
            return True
        if not self.cabe(p, ref, bloque=False):
            raise self.no_cabe(p, [ref], f" en el piso {ref} de {p.misma_planta_que}")
        self.poner(p, ref)
        return True

    # --- recorrido -----------------------------------------------------------------------
    def asignar(self) -> Asignacion:
        lista = list(self.piezas.values())
        misma = self.con_referencia()
        resto = [p for p in lista if not p.en_todas and p not in misma]
        baja = _orden([p for p in resto if p.planta == "baja" or (self.pisos == 1 and p.planta == "alta")])
        alta = _orden([p for p in resto if p.planta == "alta" and self.pisos > 1])
        cualquiera = _orden([p for p in resto if p not in baja and p not in alta])
        try:
            for p in _orden([p for p in lista if p.en_todas]):
                self.en_todas(p)
            for p in baja:
                self.en_baja(p)
            for p in alta:
                self.en_alta(p)
            diferidos = [p for p in _orden(misma) if not self.junto_a_referencia(p)]
            for p in cualquiera:
                self.en_cualquiera(p)
            for p in diferidos:                      # su referencia era de `cualquiera`
                self.junto_a_referencia(p)
        except _NoCabe as e:
            self.asig.ok = False
            self.asig.motivo = str(e)
        return self.asig


def asignar(catalogo: Catalogo, piezas: dict, pisos: int, huella_m2: dict, factor: float,
            reserva_pct: float = 0.0) -> Asignacion:
    """Asigna cada pieza a un piso con su área de asignación.

    `huella_m2[piso]` = huella del piso (antes de restar lo no útil); `reserva_pct`, la de `factores`.
    """
    return _Asignador(catalogo, piezas, pisos, huella_m2, factor, reserva_pct).asignar()
