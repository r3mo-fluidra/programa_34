"""Núcleo puro del módulo 3: recibe dicts, devuelve dicts. Sin disco, red ni reloj."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from programa_34.m3_programa import banda, capacidad, espacios, forma, mochila, plantas, reparto, salida
from programa_34.m3_programa.modelos import (EPS, NIVELES, ROL_PARQUEADERO, TOL_REDONDEO, Brief, Catalogo,
                                             Envolvente, Factores, briefs_desde_dict, catalogo_desde_dict,
                                             envolvente_desde_dict, factores_desde_dict)
from programa_34.m3_programa.validacion import validar_entradas


@dataclass
class Caso:
    """Resultado de un caso (brief × pisos × nivel), antes de serializar."""
    brief: str
    pisos: int
    nivel: str
    viable: bool
    motivo: str | None = None
    factor_util: float = 0.0
    banda_util_m2: dict = field(default_factory=dict)
    tope_util_m2: float | None = None
    metodo_seleccion: str | None = None
    opcionales_elegidos: tuple = ()
    puntaje: float | None = None
    fraccion_reparto: float | None = None
    piezas: dict = field(default_factory=dict)        # tipo -> Pieza
    piso_de: dict = field(default_factory=dict)       # tipo -> piso o tupla
    area_m2: dict = field(default_factory=dict)       # tipo -> área final por unidad
    plantas: dict = field(default_factory=dict)       # piso -> {util_m2, no_util_m2, capacidad_util_m2}
    util_m2: float | None = None
    no_util_m2: float | None = None
    construida_m2: float | None = None
    computable_m2: float | None = None
    advertencias: list = field(default_factory=list)


# --- piezas de resolver_caso -------------------------------------------------------------

def _con_elegidos(sel, elegidos) -> dict:
    """{tipo: cantidad} del núcleo más los opcionales dados."""
    tipos = dict(sel.nucleo)
    tipos.update({t: sel.opcionales[t] for t in elegidos})
    return tipos


def _elegibles_por_nivel(catalogo: Catalogo, sel, ancho_util_m: float, nivel_caso: str) -> tuple[dict, list]:
    """Elegibles de cada nivel sin los que no caben de ancho ni tienen sus dependencias.

    Devuelve ({nivel: [tipos]}, advertencias de geometría del nivel del caso).
    """
    por_nivel, advertencias = {}, []
    for n in NIVELES:
        eleg = espacios.elegibles(catalogo, sel, n)
        fuera = dict(forma.no_caben(catalogo, eleg, ancho_util_m))
        if n == nivel_caso:
            advertencias += [f"geometría: {t} descartado (necesita {fuera[t]:.2f} m de ancho y el lote tiene "
                             f"{ancho_util_m:.2f} m)" for t in eleg if t in fuera]
        eleg = [t for t in eleg if t not in fuera]
        por_nivel[n] = espacios.dependencias_cumplibles(catalogo, set(sel.nucleo), eleg)
    return por_nivel, advertencias


def _banda(catalogo: Catalogo, brief: Brief, sel, elegibles_por_nivel: dict, pisos: int) -> dict:
    """min = núcleo con áreas mínimas; opt y max = núcleo más los elegibles de cada nivel."""
    piezas_por_nivel = {"min": espacios.piezas(catalogo, brief, dict(sel.nucleo), "min")}
    for n in ("opt", "max"):
        piezas_por_nivel[n] = espacios.piezas(catalogo, brief, _con_elegidos(sel, elegibles_por_nivel[n]), n)
    return banda.banda(piezas_por_nivel, pisos)


def _topes(envolvente: Envolvente, brief: Brief, factor: float, no_util_m2: float) -> tuple:
    """(tope útil del lote, tope útil del brief o None) para una selección con ese área no útil."""
    return (capacidad.tope_util_lote_m2(envolvente, factor, no_util_m2),
            capacidad.tope_util_brief_m2(brief, factor, no_util_m2))


def _tope_util(envolvente: Envolvente, brief: Brief, factor: float, no_util_m2: float) -> float:
    """El menor de los topes útiles."""
    return min(t for t in _topes(envolvente, brief, factor, no_util_m2) if t is not None)


def verificador(catalogo: Catalogo, brief: Brief, pisos: int, nivel: str, huella_m2: dict, factor: float,
                tope_util: Callable[[float], float]):
    """Función {tipo: cantidad} -> Asignacion | None para la mochila.

    Factible = el útil mínimo no pasa el tope útil y todo cabe por plantas con áreas mínimas.
    `tope_util(no_util_m2)` da el tope para el área no útil de la selección.
    """
    def factible(tipos: dict):
        pz = espacios.piezas(catalogo, brief, tipos, nivel)
        if banda.util_m2(pz, pisos, usar_minimo=True) > tope_util(banda.no_util_m2(pz)) + EPS:
            return None
        a = plantas.asignar(catalogo, pz, pisos, huella_m2, factor)
        return a if a.ok else None

    return factible


def _motivo_no_viable(catalogo, brief, envolvente, sel, pisos, nivel, huella_m2, factor) -> str:
    """Por qué ni el núcleo solo es factible: el tope útil o el reparto por plantas."""
    pz = espacios.piezas(catalogo, brief, dict(sel.nucleo), nivel)
    util_min = banda.util_m2(pz, pisos, usar_minimo=True)
    tope = _tope_util(envolvente, brief, factor, banda.no_util_m2(pz))
    if util_min > tope + EPS:
        return f"plantas: el núcleo mínimo ({util_min:.1f} m² útiles) supera el tope útil ({tope:.1f} m²)"
    return plantas.asignar(catalogo, pz, pisos, huella_m2, factor).motivo


def _computable_m2(envolvente: Envolvente, caso: Caso) -> float:
    """Construida que cuenta para el índice de construcción (FAR), según reglas_computo."""
    reglas = envolvente.reglas_computo
    computable = caso.construida_m2
    if not reglas.get("parqueadero_cuenta_ic", False):
        computable -= caso.no_util_m2
    if not reglas.get("escalera_cuenta_ic", True):
        computable -= sum(caso.area_m2[t] * p.cantidad * caso.pisos
                          for t, p in caso.piezas.items() if p.en_todas) / caso.factor_util
    return computable


def _advertencia_parqueaderos(catalogo: Catalogo, envolvente: Envolvente, piezas: dict) -> str | None:
    hay = sum(p.cantidad for t, p in piezas.items() if catalogo.espacios[t].cuenta_como == ROL_PARQUEADERO)
    minimo = int(envolvente.exigencias.get("parqueaderos_min", 0) or 0)
    return f"parqueaderos_min sin cumplir: {hay} de {minimo}" if hay < minimo else None


# --- casos -------------------------------------------------------------------------------

def resolver_caso(catalogo: Catalogo, brief: Brief, envolvente: Envolvente, factores: Factores,
                  pisos: int, nivel: str) -> Caso:
    """Resuelve un caso independiente; es la unidad que se puede paralelizar."""
    caso = Caso(brief=brief.id, pisos=pisos, nivel=nivel, viable=False)
    if not envolvente.edificable:
        caso.motivo = f"envolvente: {envolvente.motivo or 'el lote no es edificable'}"
        return caso
    f = caso.factor_util = capacidad.factor_util(factores, pisos)
    sel = espacios.armar(catalogo, brief, pisos)
    caso.advertencias.extend(sel.advertencias)

    # Forma (crítica 2): el núcleo que no cabe tumba el caso; un opcional se descarta.
    elegibles_por_nivel, avisos = _elegibles_por_nivel(catalogo, sel, envolvente.ancho_util_m, nivel)
    caso.advertencias.extend(avisos)
    caso.banda_util_m2 = _banda(catalogo, brief, sel, elegibles_por_nivel, pisos)
    fuera_nucleo = forma.no_caben(catalogo, sel.nucleo, envolvente.ancho_util_m)
    if fuera_nucleo:
        caso.motivo = "geometría: " + "; ".join(
            f"{t} necesita {req:.2f} m de ancho y el lote tiene {envolvente.ancho_util_m:.2f} m"
            for t, req in fuera_nucleo)
        return caso

    # Selección de opcionales (crítica 5).
    huella = {i: capacidad.huella_piso_m2(envolvente, i) for i in range(1, pisos + 1)}
    factible = verificador(catalogo, brief, pisos, nivel, huella, f,
                           lambda no_util: _tope_util(envolvente, brief, f, no_util))
    candidatos = {t: sel.opcionales[t] for t in elegibles_por_nivel[nivel]}
    r = mochila.seleccionar(catalogo, sel.nucleo, candidatos, factible)
    if r is None:
        caso.motivo = _motivo_no_viable(catalogo, brief, envolvente, sel, pisos, nivel, huella, f)
        return caso

    # Reparto del sobrante (crítica 6).
    pz = espacios.piezas(catalogo, brief, _con_elegidos(sel, r.elegidos), nivel)
    asig = r.asignacion
    cap = {i: capacidad.capacidad_util_m2(envolvente, i, asig.no_util_m2[i], f) for i in huella}
    no_util = banda.no_util_m2(pz)
    tope_lote, tope_brief = _topes(envolvente, brief, f, no_util)
    rep = reparto.repartir(pz, asig.piso_de, pisos, cap, [tope_lote, tope_brief])

    caso.viable = True
    caso.metodo_seleccion = r.metodo
    caso.opcionales_elegidos = r.elegidos
    caso.puntaje = r.puntaje
    caso.piezas = pz
    caso.piso_de = dict(asig.piso_de)
    caso.area_m2 = dict(rep.area_m2)
    caso.fraccion_reparto = rep.fraccion
    caso.tope_util_m2 = min(x for x in (caso.banda_util_m2[nivel], tope_lote, tope_brief) if x is not None)
    caso.plantas = {i: {"util_m2": rep.util_por_piso_m2[i], "no_util_m2": asig.no_util_m2[i],
                        "capacidad_util_m2": cap[i]} for i in range(1, pisos + 1)}
    caso.util_m2 = sum(rep.util_por_piso_m2.values())
    caso.no_util_m2 = no_util
    caso.construida_m2 = caso.util_m2 / f + no_util
    caso.computable_m2 = _computable_m2(envolvente, caso)
    if aviso := _advertencia_parqueaderos(catalogo, envolvente, pz):
        caso.advertencias.append(aviso)
    return caso


def _monotonia(casos: list[Caso]) -> None:
    """Advierte cuando el útil de min ≤ opt ≤ max se rompe entre niveles del mismo brief y pisos."""
    por_nivel = {c.nivel: c for c in casos if c.viable}
    for menor, mayor in (("min", "opt"), ("opt", "max"), ("min", "max")):
        a, b = por_nivel.get(menor), por_nivel.get(mayor)
        if a and b and a.util_m2 > b.util_m2 + TOL_REDONDEO:
            b.advertencias.append(
                f"monotonía rota: útil {mayor} ({b.util_m2:.1f} m²) < útil {menor} ({a.util_m2:.1f} m²)")


def generar_programa(brief: dict, envolvente: dict, catalogo: dict, factores: dict,
                     generado: str, entradas: dict) -> dict:
    """Valida y genera el contenido completo de 03_programa.yaml (esquema programa@3).

    `entradas` = {brief, envolvente, catalogo, factores} -> {archivo, sha256_12}, calculado
    por el adaptador junto con `generado`. Lanza ErrorValidacion con todas las fallas.
    """
    archivos = {k: v["archivo"] for k, v in entradas.items()}
    validar_entradas(brief, envolvente, catalogo, factores, archivos)
    cat = catalogo_desde_dict(catalogo)
    env = envolvente_desde_dict(envolvente)
    fac = factores_desde_dict(factores)
    casos: list[Caso] = []
    for br in briefs_desde_dict(brief):
        for pisos in range(1, env.pisos_max + 1):
            grupo = [resolver_caso(cat, br, env, fac, pisos, nivel) for nivel in NIVELES]
            _monotonia(grupo)
            casos.extend(grupo)
    return salida.construir(cat, brief["perfil"], casos, generado, entradas)
