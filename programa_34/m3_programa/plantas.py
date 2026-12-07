"""Asignación de espacios a plantas con capacidad por piso (crítica 1).

Orden: `todas` → `baja` → `alta` → `misma_planta_que` → `cualquiera`; dentro de cada
grupo, de mayor a menor área mínima (desempate por orden del catálogo).
Al elegir el piso de una pieza se revisa junto con las que van en su misma planta
(`misma_planta_que`), para no dejar al baño principal sin lugar junto a su dormitorio.
`cualquiera` va al piso con mayor suma de relaciones con lo ya ubicado; desempata el
espacio libre (más es mejor) y luego el número de piso menor. Siempre dentro de la capacidad.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from programa_34.m3_programa.modelos import Catalogo

_EPS = 1e-9


@dataclass
class Asignacion:
    ok: bool
    motivo: str | None = None
    piso_de: dict = field(default_factory=dict)      # tipo -> piso (int) o tupla de pisos (todas)
    util_m2: dict = field(default_factory=dict)      # piso -> útil ocupado (con áreas de asignación)
    no_util_m2: dict = field(default_factory=dict)   # piso -> área no útil

    def tipos_en(self, piso: int) -> list[str]:
        return [t for t, p in self.piso_de.items() if p == piso or (isinstance(p, tuple) and piso in p)]


def _orden(piezas: list) -> list:
    return sorted(piezas, key=lambda p: -p.area_min_m2 * p.cantidad)   # sorted es estable


def asignar(catalogo: Catalogo, piezas: dict, pisos: int, capacidad_bruta_m2: dict,
            factor: float) -> Asignacion:
    """Asigna cada pieza a un piso usando su área de asignación.

    `capacidad_bruta_m2[piso]` = huella del piso × factor, antes de restar lo no útil;
    una pieza no útil consume área × factor de esa capacidad.
    """
    lista = list(piezas.values())

    def lista_misma():
        return [p for p in lista if not p.en_todas and p.misma_planta_que in piezas]

    asig = Asignacion(ok=True, util_m2={i: 0.0 for i in range(1, pisos + 1)},
                      no_util_m2={i: 0.0 for i in range(1, pisos + 1)})
    usado = {i: 0.0 for i in range(1, pisos + 1)}

    def libre(i: int) -> float:
        return capacidad_bruta_m2[i] - usado[i]

    def necesidad(p) -> float:
        area = p.area_ocupada_m2() * p.cantidad
        return area * factor if not p.computa_util else area

    seguidores: dict[str, list] = {}
    for q in lista_misma():
        seguidores.setdefault(q.misma_planta_que, []).append(q)

    def necesidad_bloque(p) -> float:
        """La pieza más las que van en su misma planta (transitivo): se revisan juntas."""
        total = necesidad(p)
        for q in seguidores.get(p.tipo, []):
            total += necesidad_bloque(q)
        return total

    def poner(p, i: int) -> None:
        usado[i] += necesidad(p)
        if p.computa_util:
            asig.util_m2[i] += p.area_ocupada_m2() * p.cantidad
        else:
            asig.no_util_m2[i] += p.area_ocupada_m2() * p.cantidad
        asig.piso_de[p.tipo] = i

    def fallar(p, pisos_probados, detalle="") -> Asignacion:
        libres = ", ".join(f"piso {i}: {libre(i):.1f}" for i in pisos_probados)
        asig.ok = False
        asig.motivo = (f"plantas: {p.tipo} ({necesidad(p):.1f} m²) no cabe{detalle}"
                       f" (libre {libres} m²)")
        return asig

    todas = _orden([p for p in lista if p.en_todas])
    misma = lista_misma()
    resto = [p for p in lista if not p.en_todas and p not in misma]
    baja = _orden([p for p in resto if p.planta == "baja" or (pisos == 1 and p.planta == "alta")])
    alta = _orden([p for p in resto if p.planta == "alta" and pisos > 1])
    cualquiera = _orden([p for p in resto if p not in baja and p not in alta])
    misma = _orden(misma)

    for p in todas:
        for i in range(1, pisos + 1):
            if necesidad(p) > libre(i) + _EPS:
                return fallar(p, [i], f" en el piso {i}")
        for i in range(1, pisos + 1):
            usado[i] += necesidad(p)
            asig.util_m2[i] += p.area_ocupada_m2() * p.cantidad
        asig.piso_de[p.tipo] = tuple(range(1, pisos + 1))

    for p in baja:
        if necesidad_bloque(p) > libre(1) + _EPS:
            return fallar(p, [1], " en el piso 1")
        poner(p, 1)

    for p in alta:
        for i in range(pisos, 0, -1):          # intenta el piso superior y baja si no cabe
            if necesidad_bloque(p) <= libre(i) + _EPS:
                poner(p, i)
                break
        else:
            return fallar(p, list(range(pisos, 0, -1)), " en ningún piso")

    def colocar_cualquiera(p):
        candidatos = []
        for i in range(1, pisos + 1):
            if necesidad_bloque(p) <= libre(i) + _EPS:
                afinidad = sum(catalogo.valor(p.tipo, t) for t in asig.tipos_en(i))
                candidatos.append((-afinidad, -libre(i), i))
        if not candidatos:
            return fallar(p, list(range(1, pisos + 1)), " en ningún piso")
        poner(p, min(candidatos)[2])
        return None

    diferidos = []
    for p in misma:
        ref = asig.piso_de.get(p.misma_planta_que)
        if ref is None:
            diferidos.append(p)
            continue
        if isinstance(ref, tuple):              # referencia en todas las plantas: cualquiera
            if (r := colocar_cualquiera(p)) is not None:
                return r
            continue
        if necesidad(p) > libre(ref) + _EPS:
            return fallar(p, [ref], f" en el piso {ref} de {p.misma_planta_que}")
        poner(p, ref)

    for p in cualquiera:
        if (r := colocar_cualquiera(p)) is not None:
            return r

    for p in diferidos:                         # su referencia era de `cualquiera`
        ref = asig.piso_de.get(p.misma_planta_que)
        if necesidad(p) > libre(ref) + _EPS:
            return fallar(p, [ref], f" en el piso {ref} de {p.misma_planta_que}")
        poner(p, ref)
    return asig


def verificador(catalogo: Catalogo, brief, pisos: int, nivel: str, capacidad_bruta_m2: dict,
                factor: float, tope_util_m2):
    """Función {tipo: cantidad} -> Asignacion | None para la mochila.

    Factible = cabe por plantas con áreas mínimas y el útil mínimo no pasa el tope útil.
    `tope_util_m2` es un número o una función del área no útil de la selección
    (el tope del lote resta lo no útil cuando el parqueadero cuenta en el índice).
    """
    from programa_34.m3_programa import banda, espacios

    def factible(tipos: dict):
        pz = espacios.piezas(catalogo, brief, tipos, nivel)
        tope = tope_util_m2(banda.no_util_m2(pz)) if callable(tope_util_m2) else tope_util_m2
        if banda.util_m2(pz, pisos, usar_minimo=True) > tope + _EPS:
            return None
        a = asignar(catalogo, pz, pisos, capacidad_bruta_m2, factor)
        return a if a.ok else None

    return factible
