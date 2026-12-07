"""Modelos inmutables del módulo 3, construidos desde los dicts ya validados."""
from __future__ import annotations

from dataclasses import dataclass, field

NIVELES = ("min", "opt", "max")
_INDICE_NIVEL = {"min": 0, "opt": 1, "max": 2}

ROL_PARQUEADERO = "parqueadero"   # valor de `cuenta_como` que se compara con exigencias.parqueaderos_min

EPS = 1e-9            # tolerancia para comparar áreas y anchos calculados con coma flotante
TOL_REDONDEO = 1e-6   # tolerancia al redondear a 0,1 m² (absorbe errores como 13.299999…)


def por_piso(pisos: int, valor: float = 0.0) -> dict:
    """{1: valor, ..., pisos: valor}."""
    return {i: valor for i in range(1, pisos + 1)}


@dataclass(frozen=True)
class Espacio:
    id: str
    zona: str
    area_m2: tuple[float, float, float]
    lado_min_m: float
    paso: str
    planta: str | None
    planta_si: dict | None
    misma_planta_que: str | None
    nucleo: bool
    nucleo_desde_pisos: int | None
    existe_desde_pisos: int | None
    cantidad: int | dict        # entero, o {campo, min, max} tomado del brief
    requiere: tuple[str, ...]
    prioridad: int
    activa: bool | dict         # True/False, o {campo, min} tomado del brief
    habitable: bool
    computa_util: bool
    cuenta_como: str | None

    def area(self, nivel: str) -> float:
        return self.area_m2[_INDICE_NIVEL[nivel]]

    @property
    def en_todas(self) -> bool:
        """Ocupa todos los pisos (la escalera): se reconoce por `planta: todas`."""
        return self.planta == "todas" and self.misma_planta_que is None


@dataclass(frozen=True)
class Catalogo:
    perfil: str
    espacios: dict            # id -> Espacio, en el orden del archivo
    orden_topologico: tuple   # ids: cada tipo después de lo que requiere
    relaciones: dict          # (a, b) -> nombre de la relación (ambos sentidos)
    ancho_pasillo_m: float
    umbral_prioridad: dict    # nivel -> int | None
    ancho_haz: int
    max_opcionales_completa: int
    peso_afinidad: float
    valor_relacion: dict      # nombre -> valor
    norma_minimos: dict

    def relacion(self, a: str, b: str) -> str:
        return self.relaciones.get((a, b), "nula")

    def valor(self, a: str, b: str) -> float:
        return self.valor_relacion.get(self.relacion(a, b), 0)


@dataclass(frozen=True)
class Brief:
    id: str
    campos: dict
    forzar: tuple[str, ...]
    excluir: tuple[str, ...]
    tope_construida_m2: float | None


@dataclass(frozen=True)
class Envolvente:
    edificable: bool
    motivo: str | None
    poligono_edificable_m: list
    poligonos_por_piso_m: dict
    huella_max_m2: float
    area_construible_m2: float
    pisos_max: int
    ancho_util_m: float
    reglas_computo: dict
    exigencias: dict


@dataclass(frozen=True)
class Factores:
    perfil: str
    por_pisos: dict = field(default_factory=dict)   # pisos -> (muros_pct, circulacion_pct)


def _espacio(id_: str, d: dict) -> Espacio:
    return Espacio(
        id=id_,
        zona=d["zona"],
        area_m2=tuple(float(x) for x in d["area_m2"]),
        lado_min_m=float(d["lado_min_m"]),
        paso=d["paso"],
        planta=d.get("planta"),
        planta_si=d.get("planta_si"),
        misma_planta_que=d.get("misma_planta_que"),
        nucleo=bool(d.get("nucleo", False)),
        nucleo_desde_pisos=d.get("nucleo_desde_pisos"),
        existe_desde_pisos=d.get("existe_desde_pisos"),
        cantidad=d.get("cantidad", 1),
        requiere=tuple(d.get("requiere") or ()),
        prioridad=int(d["prioridad"]),
        activa=d.get("activa", True),
        habitable=bool(d.get("habitable", False)),
        computa_util=bool(d.get("computa_util", True)),
        cuenta_como=d.get("cuenta_como"),
    )


def orden_topologico(dependencias: dict) -> tuple[list[str], list[str]]:
    """Kahn estable por el orden de las claves. Devuelve (orden, ids en ciclo)."""
    pendientes = {k: [d for d in v if d in dependencias] for k, v in dependencias.items()}
    orden: list[str] = []
    hechos: set[str] = set()
    avanzo = True
    while avanzo:
        avanzo = False
        for k in dependencias:
            if k not in hechos and all(d in hechos for d in pendientes[k]):
                orden.append(k)
                hechos.add(k)
                avanzo = True
    return orden, [k for k in dependencias if k not in hechos]


def catalogo_desde_dict(d: dict) -> Catalogo:
    espacios = {k: _espacio(k, v) for k, v in d["espacios"].items()}
    deps = {k: list(e.requiere) + ([e.misma_planta_que] if e.misma_planta_que else [])
            for k, e in espacios.items()}
    orden, _ = orden_topologico(deps)
    relaciones = {}
    for a, b, tipo in d.get("relaciones") or []:
        relaciones[(a, b)] = tipo
        relaciones[(b, a)] = tipo
    p = d["parametros"]
    return Catalogo(
        perfil=d["perfil"],
        espacios=espacios,
        orden_topologico=tuple(orden),
        relaciones=relaciones,
        ancho_pasillo_m=float(p["ancho_pasillo_m"]),
        umbral_prioridad=dict(p["umbral_prioridad"]),
        ancho_haz=int(p["ancho_haz"]),
        max_opcionales_completa=int(p["max_opcionales_completa"]),
        peso_afinidad=float(p["peso_afinidad"]),
        valor_relacion=dict(p["valor_relacion"]),
        norma_minimos=dict(d.get("norma_minimos") or {}),
    )


def briefs_desde_dict(d: dict) -> list[Brief]:
    return [Brief(id=b["id"], campos=dict(b.get("campos") or {}),
                  forzar=tuple(b.get("forzar") or ()), excluir=tuple(b.get("excluir") or ()),
                  tope_construida_m2=b.get("tope_construida_m2"))
            for b in d["briefs"]]


def envolvente_desde_dict(d: dict) -> Envolvente:
    return Envolvente(
        edificable=bool(d["edificable"]),
        motivo=d.get("motivo"),
        poligono_edificable_m=d.get("poligono_edificable_m") or [],
        poligonos_por_piso_m={int(k): v for k, v in (d.get("poligonos_por_piso_m") or {}).items()},
        huella_max_m2=float(d["huella_max_m2"]),
        area_construible_m2=float(d["area_construible_m2"]),
        pisos_max=int(d["pisos_max"]),
        ancho_util_m=float(d["ancho_util_m"]),
        reglas_computo=dict(d.get("reglas_computo") or {}),
        exigencias=dict(d.get("exigencias") or {}),
    )


def factores_desde_dict(d: dict) -> Factores:
    return Factores(perfil=d.get("perfil"),
                    por_pisos={int(k): (float(v["muros_pct"]), float(v["circulacion_pct"]))
                               for k, v in d["factores"].items()})
