"""Núcleo puro del módulo 3: recibe dicts, devuelve dicts. Sin disco, red ni reloj."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from programa_34.m3_programa import banda, capacidad, espacios, forma, mochila, plantas, reparto, salida
from programa_34.m3_programa.modelos import (EPS, NIVELES, ROL_PARQUEADERO, TOL_REDONDEO, Brief, Catalogo,
                                             Envolvente, Factores, Modelos, desde_dicts)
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


@dataclass(frozen=True)
class Grupo:
    """Lo que comparten los tres niveles de un (brief, pisos): se calcula una sola vez."""
    catalogo: Catalogo
    brief: Brief
    envolvente: Envolvente
    pisos: int
    factor: float
    sel: espacios.Seleccion
    elegibles: dict          # nivel -> [tipos opcionales elegibles]
    avisos: dict             # nivel -> [advertencias de geometría]
    banda_util_m2: dict
    fuera_nucleo: list       # [(tipo, ancho requerido)] del núcleo que no cabe de ancho
    huella_m2: dict          # piso -> huella
    reserva_pct: float = 0.0  # reserva_huella_pct de su número de pisos

    def tope_util(self, no_util_m2: float) -> float:
        """El menor de los topes útiles para una selección con ese área no útil."""
        return min(t for t in self.topes(no_util_m2) if t is not None)

    def topes(self, no_util_m2: float) -> tuple:
        """(tope útil del lote, tope útil del brief o None)."""
        return (capacidad.tope_util_lote_m2(self.envolvente, self.factor, no_util_m2),
                capacidad.tope_util_brief_m2(self.brief, self.factor, no_util_m2))


# --- preparación del grupo ---------------------------------------------------------------

def _con_elegidos(sel, elegidos) -> dict:
    """{tipo: cantidad} del núcleo más los opcionales dados."""
    tipos = dict(sel.nucleo)
    tipos.update({t: sel.opcionales[t] for t in elegidos})
    return tipos


def _elegibles_por_nivel(catalogo: Catalogo, sel, ancho_util_m: float) -> tuple[dict, dict]:
    """Elegibles de cada nivel sin los que no caben de ancho ni tienen sus dependencias.

    Devuelve ({nivel: [tipos]}, {nivel: [advertencias de geometría]}).
    """
    por_nivel, avisos = {}, {}
    for n in NIVELES:
        eleg = espacios.elegibles(catalogo, sel, n)
        fuera = dict(forma.no_caben(catalogo, eleg, ancho_util_m))
        avisos[n] = [f"geometría: {t} descartado (necesita {fuera[t]:.2f} m de ancho y el lote tiene "
                     f"{ancho_util_m:.2f} m)" for t in eleg if t in fuera]
        eleg = [t for t in eleg if t not in fuera]
        por_nivel[n] = espacios.dependencias_cumplibles(catalogo, set(sel.nucleo), eleg)
    return por_nivel, avisos


def _banda(catalogo: Catalogo, brief: Brief, sel, elegibles_por_nivel: dict, pisos: int) -> dict:
    """min = núcleo con áreas mínimas; opt y max = núcleo más los elegibles de cada nivel."""
    piezas_por_nivel = {"min": espacios.piezas(catalogo, brief, dict(sel.nucleo), "min")}
    for n in ("opt", "max"):
        piezas_por_nivel[n] = espacios.piezas(catalogo, brief, _con_elegidos(sel, elegibles_por_nivel[n]), n)
    return banda.banda(piezas_por_nivel, pisos)


def preparar_grupo(catalogo: Catalogo, brief: Brief, envolvente: Envolvente, factores: Factores,
                   pisos: int) -> Grupo:
    """Todo lo que no depende del nivel: selección, elegibles, banda, forma del núcleo y huellas."""
    sel = espacios.armar(catalogo, brief, pisos)
    # Forma (crítica 2): el núcleo que no cabe tumba el caso; un opcional se descarta.
    elegibles, avisos = _elegibles_por_nivel(catalogo, sel, envolvente.ancho_util_m)
    return Grupo(catalogo=catalogo, brief=brief, envolvente=envolvente, pisos=pisos,
                 factor=capacidad.factor_util(factores, pisos), sel=sel, elegibles=elegibles, avisos=avisos,
                 banda_util_m2=_banda(catalogo, brief, sel, elegibles, pisos),
                 fuera_nucleo=forma.no_caben(catalogo, sel.nucleo, envolvente.ancho_util_m),
                 huella_m2=capacidad.huellas_m2(envolvente, pisos),
                 reserva_pct=capacidad.reserva_pct(factores, pisos))


# --- piezas de resolver_nivel ------------------------------------------------------------

def verificador(catalogo: Catalogo, brief: Brief, pisos: int, nivel: str, huella_m2: dict, factor: float,
                tope_util: Callable[[float], float], no_util_minimo: bool = False, reserva_pct: float = 0.0):
    """Función {tipo: cantidad} -> Asignacion | None para la mochila.

    Factible = el útil mínimo no pasa el tope útil y todo cabe por plantas con áreas mínimas.
    `tope_util(no_util_m2)` da el tope para el área no útil de la selección.
    """
    def factible(tipos: dict):
        pz = espacios.piezas(catalogo, brief, tipos, nivel, no_util_minimo)
        if banda.util_m2(pz, pisos, usar_minimo=True) > tope_util(banda.no_util_m2(pz)) + EPS:
            return None
        a = plantas.asignar(catalogo, pz, pisos, huella_m2, factor, reserva_pct)
        return a if a.ok else None

    return factible


def _motivo_no_viable(g: Grupo, nivel: str) -> str:
    """Por qué ni el núcleo solo es factible: el tope útil o el reparto por plantas."""
    pz = espacios.piezas(g.catalogo, g.brief, dict(g.sel.nucleo), nivel)
    util_min = banda.util_m2(pz, g.pisos, usar_minimo=True)
    tope = g.tope_util(banda.no_util_m2(pz))
    if util_min > tope + EPS:
        return f"plantas: el núcleo mínimo ({util_min:.1f} m² útiles) supera el tope útil ({tope:.1f} m²)"
    return plantas.asignar(g.catalogo, pz, g.pisos, g.huella_m2, g.factor, g.reserva_pct).motivo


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

def _limitado(caso: Caso) -> bool:
    """El caso no llega a la banda de su nivel (lo limita el lote o el brief)."""
    return caso.viable and caso.util_m2 < caso.banda_util_m2[caso.nivel] - TOL_REDONDEO


def _causa_del_limite(g: Grupo, caso: Caso) -> str:
    """Qué tope deja el caso por debajo de su banda: el FAR, el tope del brief o la huella de las plantas."""
    tope_lote, tope_brief = g.topes(caso.no_util_m2)
    banda_nivel = caso.banda_util_m2[caso.nivel]
    if tope_brief is not None and tope_brief < banda_nivel - TOL_REDONDEO and tope_brief <= tope_lote:
        return "el tope del brief (tope_construida_m2)"
    if tope_lote < banda_nivel - TOL_REDONDEO:
        return "el FAR (area_construible_m2)"
    reserva = f" menos reserva_huella_pct {g.reserva_pct:g} %" if g.reserva_pct else ""
    return f"la huella de las plantas (huella_max_m2 y polígonos{reserva})"


def _advertencia_alcance(g: Grupo, caso: Caso) -> str:
    banda_nivel = caso.banda_util_m2[caso.nivel]
    pct = 100.0 * caso.util_m2 / banda_nivel
    return (f"alcance {pct:.1f} % de la banda {caso.nivel}: limitado por {_causa_del_limite(g, caso)}; "
            f"quedan fuera {banda_nivel - caso.util_m2:.1f} m² útiles")


def resolver_nivel(g: Grupo, nivel: str) -> Caso:
    """Resuelve un nivel: si el lote no alcanza para la banda, se repite con lo no útil en su mínimo.

    Así el garaje cede área antes que lo habitable. Si aun así no llega a la banda, el caso lleva una
    advertencia `alcance ...` con la causa y los m² que quedan fuera.
    """
    caso = _resolver_nivel(g, nivel, no_util_minimo=False)
    if _limitado(caso) and nivel != "min":
        reintento = _resolver_nivel(g, nivel, no_util_minimo=True)
        if reintento.viable and reintento.util_m2 > caso.util_m2 + EPS:   # solo si gana área útil
            caso = reintento
    if _limitado(caso):
        caso.advertencias.append(_advertencia_alcance(g, caso))
    return caso


def _resolver_nivel(g: Grupo, nivel: str, no_util_minimo: bool) -> Caso:
    """Un intento de resolver el nivel: forma del núcleo, opcionales (crítica 5) y reparto (crítica 6)."""
    caso = Caso(brief=g.brief.id, pisos=g.pisos, nivel=nivel, viable=False, factor_util=g.factor,
                banda_util_m2=dict(g.banda_util_m2), advertencias=list(g.sel.advertencias) + g.avisos[nivel])
    ancho = g.envolvente.ancho_util_m
    if g.fuera_nucleo:
        caso.motivo = "geometría: " + "; ".join(
            f"{t} necesita {req:.2f} m de ancho y el lote tiene {ancho:.2f} m" for t, req in g.fuera_nucleo)
        return caso

    factible = verificador(g.catalogo, g.brief, g.pisos, nivel, g.huella_m2, g.factor, g.tope_util, no_util_minimo,
                           g.reserva_pct)
    candidatos = {t: g.sel.opcionales[t] for t in g.elegibles[nivel]}
    r = mochila.seleccionar(g.catalogo, g.sel.nucleo, candidatos, factible)
    if r is None:
        caso.motivo = _motivo_no_viable(g, nivel)
        return caso

    pz = espacios.piezas(g.catalogo, g.brief, _con_elegidos(g.sel, r.elegidos), nivel, no_util_minimo)
    asig = r.asignacion
    cap = {i: capacidad.capacidad_util_m2(g.huella_m2[i], asig.no_util_m2[i], g.factor, g.reserva_pct)
           for i in g.huella_m2}
    no_util = banda.no_util_m2(pz)
    tope_lote, tope_brief = g.topes(no_util)
    rep = reparto.repartir(pz, asig.piso_de, g.pisos, cap, [tope_lote, tope_brief])

    caso.viable = True
    caso.metodo_seleccion = r.metodo
    caso.opcionales_elegidos = r.elegidos
    caso.puntaje = r.puntaje
    caso.piezas = pz
    caso.piso_de = dict(asig.piso_de)
    caso.area_m2 = dict(rep.area_m2)
    caso.fraccion_reparto = rep.fraccion
    caso.tope_util_m2 = min(x for x in (g.banda_util_m2[nivel], tope_lote, tope_brief) if x is not None)
    caso.plantas = {i: {"util_m2": rep.util_por_piso_m2[i], "no_util_m2": asig.no_util_m2[i],
                        "capacidad_util_m2": cap[i]} for i in range(1, g.pisos + 1)}
    for i in range(2, g.pisos + 1):
        # crítico arquitectónico (2026-12-23, noche, aprobado por el usuario): un piso alto no pasa del piso de abajo
        # construido (útil + no útil, que arriba es útil × factor); la huella del 02 sola daba 166 m² en el p2
        abajo = caso.plantas[i - 1]
        techo = abajo["util_m2"] + abajo["no_util_m2"] * g.factor
        if caso.plantas[i]["capacidad_util_m2"] > techo:
            caso.plantas[i]["capacidad_util_m2"] = techo
        if caso.plantas[i]["util_m2"] > techo + EPS:
            caso.advertencias.append(f"piso {i}: útil {caso.plantas[i]['util_m2']:.1f} m² > piso de abajo construido "
                                     f"({techo:.1f} m² útiles)")
    caso.util_m2 = sum(rep.util_por_piso_m2.values())
    caso.no_util_m2 = no_util
    caso.construida_m2 = caso.util_m2 / g.factor + no_util
    caso.computable_m2 = _computable_m2(g.envolvente, caso)
    if aviso := _advertencia_parqueaderos(g.catalogo, g.envolvente, pz):
        caso.advertencias.append(aviso)
    if g.reserva_pct:
        reservado = "; ".join(f"piso {i}: {(g.huella_m2[i] - asig.no_util_m2[i]) * g.reserva_pct / 100:.1f} m²"
                              for i in range(1, g.pisos + 1))
        caso.advertencias.append(f"reserva_huella_pct {g.reserva_pct:g} %: el 03 deja sin llenar parte de la huella "
                                 f"para el módulo 5 ({reservado})")
    return caso


def resolver_grupo(catalogo: Catalogo, brief: Brief, envolvente: Envolvente, factores: Factores,
                   pisos: int) -> list[Caso]:
    """Los tres niveles de un (brief, pisos). Es la unidad independiente que se puede paralelizar."""
    if not envolvente.edificable:
        motivo = f"envolvente: {envolvente.motivo or 'el lote no es edificable'}"
        return [Caso(brief=brief.id, pisos=pisos, nivel=n, viable=False, motivo=motivo) for n in NIVELES]
    g = preparar_grupo(catalogo, brief, envolvente, factores, pisos)
    casos = [resolver_nivel(g, n) for n in NIVELES]
    _monotonia(casos)
    return casos


def _monotonia(casos: list[Caso]) -> None:
    """Advierte cuando el útil de min ≤ opt ≤ max se rompe entre niveles del mismo brief y pisos."""
    por_nivel = {c.nivel: c for c in casos if c.viable}
    for menor, mayor in (("min", "opt"), ("opt", "max"), ("min", "max")):
        a, b = por_nivel.get(menor), por_nivel.get(mayor)
        if a and b and a.util_m2 > b.util_m2 + TOL_REDONDEO:
            b.advertencias.append(
                f"monotonía rota: útil {mayor} ({b.util_m2:.1f} m²) < útil {menor} ({a.util_m2:.1f} m²)")


def calcular(m: Modelos) -> list[Caso]:
    """Todos los casos: brief × pisos × nivel, en ese orden."""
    return [caso for br in m.briefs for pisos in range(1, m.envolvente.pisos_max + 1)
            for caso in resolver_grupo(m.catalogo, br, m.envolvente, m.factores, pisos)]


def generar_programa(brief: dict, envolvente: dict, catalogo: dict, factores: dict,
                     generado: str, entradas: dict) -> dict:
    """Valida y genera el contenido completo de 03_programa.yaml (esquema programa@3).

    `entradas` = {brief, envolvente, catalogo, factores} -> {archivo, sha256_12}, calculado
    por el adaptador junto con `generado`. Lanza ErrorValidacion con todas las fallas.
    """
    validar_entradas(brief, envolvente, catalogo, factores, {k: v["archivo"] for k, v in entradas.items()})
    m = desde_dicts(brief, envolvente, catalogo, factores)
    return salida.construir(m.catalogo, brief["perfil"], calcular(m), generado, entradas)
