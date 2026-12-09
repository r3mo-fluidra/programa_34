"""Modelos inmutables del módulo 4, construidos desde los dicts ya validados.

Ningún modelo conoce ids de espacios: la circulación vertical se reconoce por su `vertical` (una fila por piso
unidas por el mismo valor, como en programa@4), y las fusiones, intercambios e implantación salen del catálogo.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from programa_34.comun.catalogo import POR_DEFECTO_ESPACIO
from programa_34.comun.numeros import INDICE_NIVEL as _INDICE_NIVEL
from programa_34.comun.numeros import r1

EPS = 1e-6   # tolerancia para comparar áreas calculadas con coma flotante
TOL = 1e-9   # tolerancia para comparar proporciones, distancias y anchos (cantidades sin redondear)


def pisos_de(planta) -> tuple:
    """Pisos que ocupa una planta: la tupla tal cual, o (piso,)."""
    return planta if isinstance(planta, tuple) else (planta,)


def texto_planta(planta) -> str:
    """"1-2" para varios pisos; "1" para uno."""
    return "-".join(str(p) for p in pisos_de(planta))


@dataclass(frozen=True)
class Espacio:
    """Un espacio de un programa del módulo 3 (o creado por una alternativa)."""

    id: str
    tipo: str
    zona: str
    area_m2: float
    planta: int
    lado_min_m: float
    paso: str
    computa_util: bool
    cubre: tuple = ()             # tipos cuyo papel cumple (fusión); vacío = solo su propio tipo
    vertical: str | None = None   # filas de un mismo elemento que ocupa varios pisos (la escalera)
    unidades: int = 1             # unidades agrupadas en el espacio (p. ej. plazas de un garaje)
    cuenta_como: str | None = None

    @property
    def tipos_cubiertos(self) -> tuple:
        """Tipos cuyo `requiere` y `misma_planta_que` satisface este espacio."""
        return self.cubre or (self.tipo,)

    @property
    def varios_pisos(self) -> bool:
        """Es parte de un elemento de varios pisos (una fila por piso con el mismo `vertical`)."""
        return self.vertical is not None

    @property
    def pisos(self) -> tuple:
        return pisos_de(self.planta)


@dataclass(frozen=True)
class Planta:
    util_m2: float
    capacidad_util_m2: float


@dataclass(frozen=True)
class Programa:
    """Un programa viable de 03_programa.yaml, con lo que usa el módulo 4."""

    id: str
    pisos: int
    nivel: str
    puntaje: float
    factor_util: float            # útil / (útil + muros + circulación) de su número de pisos (del 03)
    tope_util_m2: float
    util_m2: float
    plantas: dict                 # piso -> Planta
    espacios: tuple               # Espacio, en el orden del archivo
    relaciones: tuple             # (id_a, id_b, relacion), sin las nulas
    opcionales: frozenset         # tipos de `opcionales_elegidos`; el resto lo pide el núcleo (brief)


@dataclass(frozen=True)
class TipoCatalogo:
    """Datos de catálogo de un tipo de espacio que usa un intercambio."""

    id: str
    zona: str
    area_m2: tuple[float, float, float]
    lado_min_m: float
    paso: str
    planta: str | None             # baja | alta | cualquiera | todas | None
    misma_planta_que: str | None
    requiere: tuple[str, ...]
    computa_util: bool
    cuenta_como: str | None = None
    habitable: bool = False
    grupo: str | None = None       # p. ej. estar: toda variante conserva al menos uno si el programa lo tenía

    @property
    def area_min_m2(self) -> float:
        return self.area_m2[0]

    @property
    def area_max_m2(self) -> float:
        return self.area_m2[2]

    def area(self, nivel: str) -> float:
        return self.area_m2[_INDICE_NIVEL[nivel]]


@dataclass(frozen=True)
class Fusion:
    id: str
    tipos: tuple[str, ...]
    en: str
    zona: str
    lado_min_m: float
    paso: str


@dataclass(frozen=True)
class Intercambio:
    de: str
    a: str

    @property
    def id(self) -> str:
        """Nombre de la alternativa en `descartadas` y en la distancia de diversidad."""
        return f"{self.de}->{self.a}"


@dataclass(frozen=True)
class Reubicacion:
    tipo: str
    a_planta: int
    requiere_en_planta: tuple = ()   # tipos que deben estar en el piso destino

    @property
    def id(self) -> str:
        return f"{self.tipo}@planta{self.a_planta}"


@dataclass(frozen=True)
class Recorrido:
    de: str
    a: str
    max_pasos: int


@dataclass(frozen=True)
class Eje:
    """Un eje de implantación: une el tipo (o grupo del catálogo) `une` con una de las fachadas `valores`."""

    nombre: str
    une: str
    valores: tuple
    preferencia: tuple = ()       # ((valor, 0 a 1), ...): término `implantacion` del puntaje
    holgura_m: tuple = ()         # ((valor, metros), ...): ancho extra del lote que exige el valor


@dataclass(frozen=True)
class Implantacion:
    fijas: tuple                  # ((tipo, fachada), ...)
    ejes: tuple                   # Eje, en el orden del archivo
    frente: str | None = None     # fachada que se mide contra el ancho útil del lote


@dataclass(frozen=True)
class Alternativas:
    n_max: int
    redondeo_area_hash_m2: float
    fusiones: tuple               # Fusion, en el orden del catálogo
    intercambios: tuple           # Intercambio, en el orden del catálogo
    implantacion: Implantacion
    reubicaciones: tuple = ()     # Reubicacion
    recorridos: tuple = ()        # Recorrido
    max_cambios: int = 3
    descuento_fusion_pct: float = 0.0
    proporcion_max_fusion: float = 2.0
    equivalencia_util_pct: float = 0.0
    umbral_diversidad: float = 0.0
    peso_rasgos: float = 0.1
    peso_diversidad: float = 0.5
    iteraciones_wl: int = 2
    humedos: tuple = ()                      # tipos con agua: `apilar` en la salida (D19)
    proporcion_min_pisos: float = 0.0       # huella del piso de arriba / la del de abajo, como mínimo (D14)
    proporcion_objetivo_pisos: float = 0.75  # término `equilibrio` del puntaje (D14)
    pesos_puntaje: tuple = (("afinidad", 0.3), ("privacidad", 0.2), ("zonificacion", 0.2), ("equilibrio", 0.15),
                            ("implantacion", 0.15))


@dataclass(frozen=True)
class Catalogo:
    perfil: str
    tipos: dict                   # id -> TipoCatalogo
    relaciones_orden: tuple       # (a, b, relacion) en el orden del archivo, sin las nulas
    alternativas: Alternativas
    ancho_util_m: float | None = None   # del lote (02_envolvente.yaml); None = sin reglas de frente
    valor_relacion: dict = field(default_factory=lambda: {"directa": 3, "indirecta": 1, "negativa": -2})


def espacio_desde_dict(d: dict) -> Espacio:
    return Espacio(id=d["id"], tipo=d["tipo"], zona=d["zona"], area_m2=float(d["area_m2"]),
                   planta=int(d["planta"]), lado_min_m=float(d["lado_min_m"]), paso=d["paso"],
                   computa_util=bool(d["computa_util"]), vertical=d.get("vertical"),
                   unidades=int(d.get("unidades", 1)), cuenta_como=d.get("cuenta_como"))


def espacio_a_dict(e: Espacio) -> dict:
    """La fila de un espacio con la misma forma que en 03_programa.yaml (programa@4)."""
    return {"id": e.id, "tipo": e.tipo, "zona": e.zona, "area_m2": r1(e.area_m2), "planta": e.planta,
            "vertical": e.vertical, "unidades": e.unidades, "lado_min_m": e.lado_min_m, "paso": e.paso,
            "computa_util": e.computa_util, "cuenta_como": e.cuenta_como}


def programa_desde_dict(d: dict) -> Programa:
    plantas = {int(k): Planta(float(v["util_m2"]), float(v["capacidad_util_m2"]))
               for k, v in sorted(d["plantas"].items())}
    relaciones = tuple((a, b, rel) for a, b, rel in d.get("relaciones") or [] if rel != "nula")
    return Programa(id=d["id"], pisos=int(d["pisos"]), nivel=d["nivel"], puntaje=float(d["puntaje"]),
                    factor_util=float(d["factor_util"]),
                    tope_util_m2=float(d["tope_util_m2"]), util_m2=float(d["util_m2"]), plantas=plantas,
                    espacios=tuple(espacio_desde_dict(e) for e in d["espacios"]), relaciones=relaciones,
                    opcionales=frozenset(d["opcionales_elegidos"]))


def programas_viables(d: dict) -> list[Programa]:
    """Los programas con `viable: true`, en el orden del archivo."""
    return [programa_desde_dict(p) for p in d.get("programas") or [] if p.get("viable") is True]


def catalogo_desde_dict(d: dict, alt: dict) -> Catalogo:
    """Catálogo del perfil (`d`, catalogo_espacios.yaml) con sus alternativas (`alt`, alternativas.yaml)."""
    tipos = {}
    for tid, e in d["espacios"].items():
        tipos[tid] = TipoCatalogo(id=tid, zona=e["zona"], area_m2=tuple(float(x) for x in e["area_m2"]),
                                  lado_min_m=float(e["lado_min_m"]), paso=e["paso"], planta=e.get("planta"),
                                  misma_planta_que=e.get("misma_planta_que"),
                                  requiere=tuple(e.get("requiere") or []),
                                  computa_util=bool(e.get("computa_util", POR_DEFECTO_ESPACIO["computa_util"])),
                                  cuenta_como=e.get("cuenta_como"),
                                  habitable=bool(e.get("habitable", POR_DEFECTO_ESPACIO["habitable"])),
                                  grupo=e.get("grupo"))
    orden = tuple((a, b, rel) for a, b, rel in d.get("relaciones") or [] if rel != "nula")
    alternativas = Alternativas(
        n_max=int(alt["n_max"]),
        redondeo_area_hash_m2=float(alt["redondeo_area_hash_m2"]),
        fusiones=tuple(Fusion(id=f["id"], tipos=tuple(f["tipos"]), en=f["en"], zona=f["zona"],
                              lado_min_m=float(f["lado_min_m"]), paso=f["paso"])
                       for f in alt.get("fusiones") or []),
        intercambios=tuple(Intercambio(de=i["de"], a=i["a"]) for i in alt.get("intercambios") or []),
        implantacion=implantacion_desde_dict(alt.get("implantacion") or {}),
        reubicaciones=tuple(Reubicacion(r["tipo"], int(r["a_planta"]), tuple(r.get("requiere_en_planta") or ()))
                            for r in alt.get("reubicaciones") or []),
        recorridos=tuple(Recorrido(r["de"], r["a"], int(r["max_pasos"])) for r in alt.get("recorridos") or []),
        max_cambios=int(alt.get("max_cambios", 3)),
        descuento_fusion_pct=float(alt.get("descuento_fusion_pct", 0)),
        proporcion_max_fusion=float(alt.get("proporcion_max_fusion", 2.0)),
        equivalencia_util_pct=float(alt.get("equivalencia_util_pct", 0)),
        umbral_diversidad=float((alt.get("diversidad") or {}).get("umbral", 0)),
        peso_rasgos=float((alt.get("diversidad") or {}).get("peso_rasgos", 0.1)),
        peso_diversidad=float((alt.get("diversidad") or {}).get("peso_diversidad", 0.5)),
        iteraciones_wl=int((alt.get("diversidad") or {}).get("iteraciones_wl", 2)),
        humedos=tuple(alt.get("humedos") or ()),
        proporcion_min_pisos=float((alt.get("pisos") or {}).get("proporcion_min", 0)),
        proporcion_objetivo_pisos=float((alt.get("pisos") or {}).get("proporcion_objetivo", 0.75)),
        pesos_puntaje=tuple((k, float(v)) for k, v in (alt.get("puntaje") or {}).items())
        or Alternativas.pesos_puntaje,
    )
    valores = ((d.get("parametros") or {}).get("valor_relacion") or {"directa": 3, "indirecta": 1, "negativa": -2})
    return Catalogo(perfil=d["perfil"], tipos=tipos, relaciones_orden=orden, alternativas=alternativas,
                    valor_relacion=dict(valores))


def implantacion_desde_dict(d: dict) -> Implantacion:
    ejes = tuple(Eje(k, v["une"], tuple(v["valores"]), tuple((v.get("preferencia") or {}).items()),
                     tuple((v.get("holgura_m") or {}).items()))
                 for k, v in (d.get("ejes") or {}).items())
    return Implantacion(fijas=tuple((d.get("fijas") or {}).items()), ejes=ejes, frente=d.get("frente"))


def id_variante(programa_id: str, n: int) -> str:
    """Id de la variante n (desde 1) de un programa: <programa>-vN."""
    return f"{programa_id}-v{n}"
