"""Datos ya validados del módulo 5: la configuración (distribucion.yaml) y el contexto de una variante."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

ATRAVESABLE = "atravesable"


@dataclass(frozen=True)
class TipoDist:
    exige_fachada: bool = False
    proporcion_max: float | None = None      # None: la de `algoritmo.proporcion_max`
    formas: tuple = ()                       # solo la escalera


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


def config_desde_dict(d: dict) -> Config:
    a = d["algoritmo"]
    tipos = {t: TipoDist(bool(v.get("exige_fachada", False)), v.get("proporcion_max"), tuple(v.get("formas") or ()))
             for t, v in (d.get("espacios") or {}).items()}
    return Config(
        grilla_m=float(a["grilla_m"]), tolerancia_area_pct=float(a["tolerancia_area_pct"]),
        tolerancia_area_min_m2=float(a["tolerancia_area_min_m2"]), proporcion_max=float(a["proporcion_max"]),
        ancho_pasillo_m=float(a["ancho_pasillo_m"]), puerta_min_m=float(a["puerta_min_m"]),
        muro_exterior_m=float(a["muro_exterior_m"]), muro_interior_m=float(a["muro_interior_m"]),
        circulacion_max_pct=float(a["circulacion_max_pct"]), intentos=int(a["intentos"]), pesos=dict(a["pesos"]),
        formas_escalera={k: (float(v[0]), float(v[1])) for k, v in d["formas_escalera"].items()},
        tipos=tipos, vinculos={frozenset((x, y)): v for x, y, v in d.get("vinculos") or []})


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
    pisos: list = field(default_factory=list)

    def __post_init__(self):
        self.pisos = sorted({e.planta for e in self.espacios.values()})

    def rel(self, a: str, b: str):
        return self.relaciones.get(frozenset((a, b)))

    def exige_fachada(self, e: Espacio) -> bool:
        return any(self.config.tipos.get(t, TipoDist()).exige_fachada for t in e.tipos)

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
        return max(e.area_m2, lado * lado) if e.zona != "circulacion" else e.area_m2


def contexto_desde_variante(v: dict, config: Config) -> Contexto:
    cubre = {c["en"]: tuple(c["cubre"]) for c in v.get("cambios") or [] if "en" in c and "cubre" in c}
    espacios = {}
    for e in v["espacios"]:
        espacios[e["id"]] = Espacio(e["id"], e["tipo"], e["zona"], float(e["area_m2"]), int(e["planta"]),
                                    e.get("vertical"), float(e["lado_min_m"]), e["paso"],
                                    cubre.get(e["id"], (e["tipo"],)))
    relaciones = {frozenset((a, b)): r for a, b, r in v.get("relaciones") or [] if r != "nula"}
    return Contexto(v["id"], espacios, relaciones, [tuple(f) for f in v.get("fachadas") or []],
                    dict(v.get("implantacion") or {}),
                    [(f["arriba"], list(f["abajo"])) for f in v.get("apilar") or []], config)
