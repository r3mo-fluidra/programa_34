"""Núcleo puro del módulo 3: recibe dicts, devuelve dicts. Sin disco, red ni reloj."""
from __future__ import annotations

from dataclasses import dataclass, field

from programa_34.m3_programa import banda, capacidad, espacios, forma, mochila, plantas, reparto, salida
from programa_34.m3_programa.modelos import (NIVELES, Brief, Catalogo, Envolvente, Factores,
                                             briefs_desde_dict, catalogo_desde_dict,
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


def _tipos_nivel(catalogo: Catalogo, sel, elegibles: list[str]) -> dict:
    tipos = dict(sel.nucleo)
    for t in elegibles:
        tipos[t] = sel.opcionales[t]
    return tipos


def resolver_caso(catalogo: Catalogo, brief: Brief, envolvente: Envolvente, factores: Factores,
                  pisos: int, nivel: str) -> Caso:
    """Resuelve un caso independiente; es la unidad que se puede paralelizar."""
    caso = Caso(brief=brief.id, pisos=pisos, nivel=nivel, viable=False)
    if not envolvente.edificable:
        caso.motivo = f"envolvente: {envolvente.motivo or 'el lote no es edificable'}"
        return caso
    f = capacidad.factor_util(factores, pisos)
    caso.factor_util = f
    sel = espacios.armar(catalogo, brief, pisos)
    caso.advertencias.extend(sel.advertencias)

    # Forma (crítica 2): el núcleo que no cabe tumba el caso; un opcional se descarta.
    fuera_nucleo = forma.no_caben(catalogo, sel.nucleo, envolvente.ancho_util_m)
    elegibles_por_nivel = {}
    for n in NIVELES:
        eleg = espacios.elegibles(catalogo, sel, n)
        fuera = dict(forma.no_caben(catalogo, eleg, envolvente.ancho_util_m))
        if n == nivel:
            for t in eleg:
                if t in fuera:
                    caso.advertencias.append(
                        f"geometría: {t} descartado (necesita {fuera[t]:.2f} m de ancho y el lote tiene "
                        f"{envolvente.ancho_util_m:.2f} m)")
        eleg = [t for t in eleg if t not in fuera]
        elegibles_por_nivel[n] = espacios.dependencias_cumplibles(catalogo, set(sel.nucleo), eleg)

    piezas_banda = {n: espacios.piezas(catalogo, brief, _tipos_nivel(catalogo, sel, elegibles_por_nivel[n]), n)
                    for n in NIVELES}
    piezas_banda["min"] = espacios.piezas(catalogo, brief, dict(sel.nucleo), "min")
    caso.banda_util_m2 = banda.banda(piezas_banda, pisos)

    if fuera_nucleo:
        caso.motivo = "geometría: " + "; ".join(
            f"{t} necesita {req:.2f} m de ancho y el lote tiene {envolvente.ancho_util_m:.2f} m"
            for t, req in fuera_nucleo)
        return caso

    bruta = {i: capacidad.huella_piso_m2(envolvente, i) * f for i in range(1, pisos + 1)}

    def tope_util(no_util: float) -> float:
        tope = capacidad.tope_util_lote_m2(envolvente, f, no_util)
        tope_brief = capacidad.tope_util_brief_m2(brief, f, no_util)
        return tope if tope_brief is None else min(tope, tope_brief)

    factible = plantas.verificador(catalogo, brief, pisos, nivel, bruta, f, tope_util)
    candidatos = {t: sel.opcionales[t] for t in elegibles_por_nivel[nivel]}
    r = mochila.seleccionar(catalogo, sel.nucleo, candidatos, factible)
    if r is None:
        pz = espacios.piezas(catalogo, brief, dict(sel.nucleo), nivel)
        util_min = banda.util_m2(pz, pisos, usar_minimo=True)
        tope = tope_util(banda.no_util_m2(pz))
        if util_min > tope + 1e-9:
            caso.motivo = (f"plantas: el núcleo mínimo ({util_min:.1f} m² útiles) supera el tope útil "
                           f"({tope:.1f} m²)")
        else:
            caso.motivo = plantas.asignar(catalogo, pz, pisos, bruta, f).motivo
        return caso

    caso.viable = True
    caso.metodo_seleccion = r.metodo
    caso.opcionales_elegidos = r.elegidos
    caso.puntaje = r.puntaje
    tipos = dict(sel.nucleo)
    tipos.update({t: sel.opcionales[t] for t in r.elegidos})
    pz = espacios.piezas(catalogo, brief, tipos, nivel)
    asig = r.asignacion
    cap = {i: bruta[i] - asig.no_util_m2[i] * f for i in bruta}
    no_util = banda.no_util_m2(pz)
    tope_lote = capacidad.tope_util_lote_m2(envolvente, f, no_util)
    tope_brief = capacidad.tope_util_brief_m2(brief, f, no_util)
    rep = reparto.repartir(pz, asig.piso_de, pisos, cap, [tope_lote, tope_brief])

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
    computable = caso.construida_m2
    if not envolvente.reglas_computo.get("parqueadero_cuenta_ic", False):
        computable -= no_util
    if not envolvente.reglas_computo.get("escalera_cuenta_ic", True):
        computable -= sum(rep.area_m2[t] * p.cantidad * pisos for t, p in pz.items() if p.en_todas) / f
    caso.computable_m2 = computable

    parqueaderos = sum(p.cantidad for t, p in pz.items() if catalogo.espacios[t].cuenta_como == "parqueadero")
    minimo = int(envolvente.exigencias.get("parqueaderos_min", 0) or 0)
    if parqueaderos < minimo:
        caso.advertencias.append(f"parqueaderos_min sin cumplir: {parqueaderos} de {minimo}")
    return caso


def _monotonia(casos: list[Caso]) -> None:
    """Advierte cuando el útil de min ≤ opt ≤ max se rompe entre niveles del mismo brief y pisos."""
    por_nivel = {c.nivel: c for c in casos if c.viable}
    for menor, mayor in (("min", "opt"), ("opt", "max"), ("min", "max")):
        a, b = por_nivel.get(menor), por_nivel.get(mayor)
        if a and b and a.util_m2 > b.util_m2 + 1e-6:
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
