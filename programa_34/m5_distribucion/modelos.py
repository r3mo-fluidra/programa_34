"""Datos ya validados del módulo 5: la configuración (distribucion.yaml) y el contexto de una variante."""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

ATRAVESABLE = "atravesable"
SATELITE_M2 = 3.0     # recintos más chicos que esto, sin fachada, van junto a su anfitrión (closet, despensa, ...)


@dataclass(frozen=True)
class TipoDist:
    exige_fachada: bool = False
    proporcion_max: float | None = None      # None: la de `algoritmo.proporcion_max`
    formas: tuple = ()                       # solo la escalera
    en_suite: str | None = None              # tipo dueño: solo se comunica con él (baño y vestier del principal)
    fachada_04: bool = False                 # la fachada que le asignó el 04 (implantación) es regla dura
    lado_min_m: float | None = None          # lado mínimo por mobiliario (aviso en `medido`; tope por área)
    largo_min_m: float | None = None         # lado largo mínimo por mobiliario (aviso; tope por área)
    mobiliario_regla: bool = False           # el lado corto por mobiliario es regla dura (`lado_min`), no aviso
    abre_lado_largo: bool = False            # de un solo fondo de grilla, abre por su lado largo (regla `frente`)


@dataclass(frozen=True)
class Config:
    grilla_m: float
    tolerancia_area_pct: float
    tolerancia_area_min_m2: float
    proporcion_max: float
    ancho_pasillo_m: float
    puerta_min_m: float
    muro_exterior_m: float
    muro_interior_m: float
    circulacion_max_pct: float
    intentos: int
    pesos: dict
    formas_escalera: dict                    # nombre -> (ancho_m, largo_m)
    tipos: dict                              # tipo del catálogo -> TipoDist
    vinculos: dict                           # frozenset({tipo_a, tipo_b}) -> puerta | vano | abierto
    tolerancia_construida_pct: float
    habitables: frozenset = frozenset()      # tipos con habitable: true en el catálogo
    ancho_circulacion_m: float = 0.91        # norma_minimos.ancho_pasillo_m del catálogo
    semilla: str = ""                        # sal de la semilla (vacía: la de siempre); el arnés mide el ruido con otras
    acceso: dict | None = None               # comun.acceso.reglas_acceso de aberturas.yaml (criterios del m6)
    viga_max_m: float = 6.6                  # estructura.viga_max_m: tramo de viga declarada más largo (R2)
    dintel_max_m: float = 2.4                # estructura.dintel_max_m: hasta aquí un tramo sin apoyo es dintel (R2)


def config_desde_dict(d: dict) -> Config:
    a = d["algoritmo"]
    tipos = {t: TipoDist(bool(v.get("exige_fachada", False)), v.get("proporcion_max"), tuple(v.get("formas") or ()),
                         v.get("en_suite"), bool(v.get("fachada_04", False)),
                         None if v.get("lado_min_m") is None else float(v["lado_min_m"]),
                         None if v.get("largo_min_m") is None else float(v["largo_min_m"]),
                         bool(v.get("mobiliario_regla", False)), bool(v.get("abre_lado_largo", False)))
             for t, v in (d.get("espacios") or {}).items()}
    return Config(
        grilla_m=float(a["grilla_m"]), tolerancia_area_pct=float(a["tolerancia_area_pct"]),
        tolerancia_area_min_m2=float(a["tolerancia_area_min_m2"]), proporcion_max=float(a["proporcion_max"]),
        ancho_pasillo_m=float(a["ancho_pasillo_m"]), puerta_min_m=float(a["puerta_min_m"]),
        muro_exterior_m=float(a["muro_exterior_m"]), muro_interior_m=float(a["muro_interior_m"]),
        circulacion_max_pct=float(a["circulacion_max_pct"]), intentos=int(a["intentos"]), pesos=dict(a["pesos"]),
        formas_escalera={k: (float(v[0]), float(v[1])) for k, v in d["formas_escalera"].items()},
        tipos=tipos, vinculos={frozenset((x, y)): v for x, y, v in d.get("vinculos") or []},
        tolerancia_construida_pct=float(a["tolerancia_construida_pct"]), semilla=str(a.get("semilla") or ""),
        **{k: float(v) for k, v in (d.get("estructura") or {}).items() if k in ("viga_max_m", "dintel_max_m")})


def con_catalogo(config: Config, catalogo: dict) -> Config:
    """La configuración con lo que se toma del catálogo: tipos habitables y ancho mínimo de circulación."""
    esp = catalogo.get("espacios") or {}
    norma = catalogo.get("norma_minimos") or {}
    return replace(config, habitables=frozenset(t for t, e in esp.items() if isinstance(e, dict) and e.get("habitable")),
                   ancho_circulacion_m=float(norma.get("ancho_pasillo_m", config.ancho_circulacion_m)))


def con_acceso(config: Config, acceso: dict | None) -> Config:
    """La configuración con los criterios de acceso del m6 (`comun.acceso.reglas_acceso`)."""
    return replace(config, acceso=acceso)


@dataclass(frozen=True)
class Espacio:
    id: str
    tipo: str
    zona: str
    area_m2: float
    planta: int
    vertical: str | None
    lado_min_m: float
    paso: str
    tipos: tuple                             # tipos del catálogo que cubre (un fusionado, varios)


@dataclass
class Contexto:
    """Una variante del 04 con lo que el generador y las reglas consultan a cada rato."""
    id: str
    espacios: dict                           # id -> Espacio, en el orden del 04
    relaciones: dict                         # frozenset({a, b}) -> directa | indirecta | negativa
    fachadas: list                           # [(id, via|fondo|lateral)]
    implantacion: dict
    apilar: list                             # [(arriba, [abajo])]
    config: Config
    construida_m2: float | None = None       # suma de `pisos.*.construida_m2` del 04
    pisos: list = field(default_factory=list)
    _fachada: dict = field(default_factory=dict, repr=False)

    def __post_init__(self):
        self.pisos = sorted({e.planta for e in self.espacios.values()})

    def verticales(self) -> dict:
        """{vertical: [espacios de abajo hacia arriba]} (la escalera: una fila por piso)."""
        salida: dict = {}
        for e in sorted(self.espacios.values(), key=lambda e: e.planta):
            if e.vertical:
                salida.setdefault(e.vertical, []).append(e)
        return salida

    def rel(self, a: str, b: str):
        return self.relaciones.get(frozenset((a, b)))

    def habitable(self, e: Espacio) -> bool:
        return any(t in self.config.habitables for t in e.tipos)

    def dueno_suite(self, e: Espacio):
        """El tipo del que `e` es suite (baño o vestier del dormitorio principal), o None."""
        return next((self.config.tipos[t].en_suite for t in e.tipos
                     if t in self.config.tipos and self.config.tipos[t].en_suite), None)

    def fachada_04(self, e: Espacio):
        """La fachada del 04 (via, fondo, lateral) si para su tipo es regla dura (`fachada_04`); si no, None."""
        if any(self.config.tipos.get(t, TipoDist()).fachada_04 for t in e.tipos):
            return dict(self.fachadas).get(e.id)
        return None

    def exige_fachada(self, e: Espacio) -> bool:
        if e.id not in self._fachada:           # se consulta cientos de miles de veces en la búsqueda
            self._fachada[e.id] = any(self.config.tipos.get(t, TipoDist()).exige_fachada for t in e.tipos)
        return self._fachada[e.id]

    def una_abertura(self, e: Espacio | None) -> bool:
        """El m6 le abre una sola puerta (closets, despensa, medio baño, garaje): nunca es de paso."""
        return e is not None and self.config.acceso is not None and e.tipo in self.config.acceso["una_abertura"]

    def es_satelite(self, e: Espacio) -> bool:
        """Recinto chico sin fachada (closet, despensa, cuarto de máquinas, medio baño): va junto a un anfitrión con
        vínculo y se alcanza por él. Único predicado para el orden, el empaque y la medida de circulación."""
        return e.area_m2 < SATELITE_M2 and not self.exige_fachada(e)

    def proporcion_max(self, e: Espacio) -> float:
        propias = [self.config.tipos[t].proporcion_max for t in e.tipos
                   if t in self.config.tipos and self.config.tipos[t].proporcion_max is not None]
        return max(propias) if propias else self.config.proporcion_max

    def formas(self, e: Espacio) -> list:
        nombres = [f for t in e.tipos for f in self.config.tipos.get(t, TipoDist()).formas]
        return [self.config.formas_escalera[f] for f in dict.fromkeys(nombres)]

    def vinculo(self, a: Espacio, b: Espacio):
        """puerta | vano | abierto si a y b se pueden comunicar; None si no (D-M5-5)."""
        rel = self.rel(a.id, b.id)
        if rel == "negativa":
            return None
        hallados = {self.config.vinculos.get(frozenset((ta, tb))) for ta in a.tipos for tb in b.tipos} - {None}
        for v in ("puerta", "vano", "abierto"):   # un fusionado con vínculos distintos: gana el más restrictivo
            if v in hallados:
                return v
        return "puerta" if rel == "directa" else None

    def tolerancia(self, area_m2: float) -> float:
        return max(area_m2 * self.config.tolerancia_area_pct / 100, self.config.tolerancia_area_min_m2)

    def area_referencia(self, e: Espacio) -> float:
        """El área del 04, o el menor cuadrado de la grilla con su lado mínimo si es mayor (D-M5-6): una entrada de
        2,5 m² con lado 1,5 m no tiene rectángulo en celdas de 0,6 m más chico que 1,8 × 1,8."""
        g = self.config.grilla_m
        lado = math.ceil(e.lado_min_m / g - 1e-9) * g
        return max(e.area_m2, lado * lado) if not e.vertical else e.area_m2


def minimos_mobiliario(config: Config, e) -> tuple[float, float] | None:
    """(lado corto, lado largo) mínimos por mobiliario de un espacio (`espacios.<tipo>.lado_min_m` y `largo_min_m` del
    perfil, el mayor de sus tipos), con tope automático por área: el corto, el mayor múltiplo de la grilla cuyo
    cuadrado cabe en el área más su tolerancia (un dormitorio de 10 m² no puede pedir 3,6 m de lado; uno de 12, sí);
    el largo, el mayor múltiplo de la grilla que con ese corto cabe en el área más su tolerancia. El corto nunca baja
    del lado del 04 (en celdas). None si el perfil no da nada o no pide más que lo que ya garantiza el 04. Es aviso
    (`medido.bajo_lado_mobiliario`), no regla: como regla perdía plantas (etapa 3)."""
    tipos = [config.tipos[t] for t in e.tipos if t in config.tipos]
    cortos = [t.lado_min_m for t in tipos if t.lado_min_m]
    largos = [t.largo_min_m for t in tipos if t.largo_min_m]
    if not (cortos or largos) or e.vertical:
        return None
    g = config.grilla_m
    disponible = e.area_m2 + max(e.area_m2 * config.tolerancia_area_pct / 100, config.tolerancia_area_min_m2)
    base = math.ceil(e.lado_min_m / g - 1e-9) * g
    tope = math.floor(math.sqrt(disponible) / g + 1e-9) * g
    corto = round(max(base, min(max(cortos, default=0.0), tope)), 3)
    largo = round(min(max(largos, default=0.0), math.floor(disponible / corto / g + 1e-9) * g), 3)
    return (corto, largo) if corto > base + 1e-9 or largo > corto + 1e-9 else None


def contexto_desde_variante(v: dict, config: Config) -> Contexto:
    cubre = {c["en"]: tuple(c["cubre"]) for c in v.get("cambios") or [] if "en" in c and "cubre" in c}
    espacios = {}
    for e in v["espacios"]:
        espacios[e["id"]] = Espacio(e["id"], e["tipo"], e["zona"], float(e["area_m2"]), int(e["planta"]),
                                    e.get("vertical"), float(e["lado_min_m"]), e["paso"],
                                    cubre.get(e["id"], (e["tipo"],)))
    relaciones = {frozenset((a, b)): r for a, b, r in v.get("relaciones") or [] if r != "nula"}
    pisos = v.get("pisos") or {}
    construida = sum(float(x["construida_m2"]) for x in pisos.values()) if pisos else None
    return Contexto(v["id"], espacios, relaciones, [tuple(f) for f in v.get("fachadas") or []],
                    dict(v.get("implantacion") or {}),
                    [(f["arriba"], list(f["abajo"])) for f in v.get("apilar") or []], config, construida)
