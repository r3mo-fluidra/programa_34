"""Modelos del esquema de zonas y ejes (etapa Z1): configuración, ejes, bloques, conexiones y el esquema.

Todo rectángulo va en metros como (x0, y0, x1, y1), con la vía en y mínima (como el resto del m5).
"""
from __future__ import annotations

from dataclasses import dataclass, field

BLOQUES = ("garaje", "entrada", "flex", "servicio", "social", "privado", "escalera")


@dataclass(frozen=True)
class ConfigEsquema:
    """La sección `esquema` de distribucion.yaml, ya leída."""
    activo: bool
    bloque_de: dict
    flex_piso_1: frozenset
    zona_a_bloque: dict
    zona_a_bloque_piso_alto: dict
    pasillo_ancho_m: float
    pasillo_descuento_m: float
    holgura_pct: float
    circ_meta: tuple                 # (min %, max %)
    luz_max_m: float
    luz_garaje_m: float
    arriostramiento_max_m: float
    proporcion_max: float
    rectangular_min_pct: float
    conexion_min: dict               # interior, principal, patio, servicio_social
    porton_m: float
    porton_margen_m: float
    entrada_min_m2: float
    entrada_lado_min_m: float
    patio_lado_min_m: float
    apilar_sobre: frozenset
    max_candidatos: int
    max_tipologias: int
    puntaje: dict
    grilla_m: float = 0.6
    viga_max_m: float = 6.6
    privado_ancho_min_m: float = 0.0     # Z3: dormitorio (lado corto) + pasillo del ala
    faltante_alto_max_pct: float = 15.0
    holgura_privado_pct: float = 10.0     # Z3: holgura del ala privada (acomodo de recintos a sus mínimos)
    filas_privado_extra: int = 4          # Z3: filas de grilla que se prueban de más en el privado del piso 1
    anchos_zona: int = 8                  # Z3: anchos por tipología en los que se prueba llenar la zona privada
    proporcion_franja: dict = field(default_factory=dict)   # bloque -> proporción máxima propia (franjas)
    circ_meta_pisos: dict = field(default_factory=dict)   # E2-D2: {pisos: (min %, max %)}; si falta, circ_meta
    entrante_lado_min_m: float = 1.8     # escalón de la casa escalonada: fondo mínimo del antejardín de la entrada
    entrante_area_min_m2: float = 0.0
    recinto_min: dict = field(default_factory=dict)   # Z3-4: {tipo: (corto, largo)} de zona_privada.minimos_m
    brazo_min_m: float = 3.0             # opción (a): el privado alto no deja brazos más angostos que esto
    brazo_tolerancia_m2: float = 3.0     #   salvo este tanto (el paso junto a la escalera)
    ranura_ancho_m: float = 0.0          # R2-A: rincón del alto detrás de la escalera (techo, estudio o loft); 0 = no
    ranura_hall_m: float = 1.2           #   fondo del hall de llegada entre la escalera y el rincón
    pie_escalera_m: float = 0.0          # etapa 1 (usuario, 2026-12-23, noche): vestíbulo detrás de la U; 0 = no
    bajo_escalera: dict = field(default_factory=dict)   # etapa 1: medio baño bajo la U (tipos, cielo, entrepiso...)
    en_garaje: dict = field(default_factory=dict)       # M5 (2026-12-24): tipos dentro del garaje, sin área
    servicio: dict = field(default_factory=dict)        # S1–S8 (2026-12-24): servicio de largo justo, lockers
    sin_mudroom: bool = False                           # M6 (2026-12-24): alternativa del min, el garaje entra al
                                                        #   vestíbulo (lo pide la herramienta de dibujo)
    social_fondo_l_min_m: float = 0.0    # etapa 4, 1a (B1 opción a): fondo mínimo de la franja social del fondo si lo
                                         #   social tiene su parte en L; 0 = su lado mínimo de siempre
    muro_alto_descarte: bool = False     # etapa 4, 1b: muro alto sin apoyo más largo que viga_max_m descarta
    mutacion_areas_crecen: bool = False  # etapa 4, 1d: en la mutación el área de cada bloque no baja respecto del min
    un_piso_fondo_min_m: float = 0.0     # A3 (2026-12-24): fondo mínimo de la parte de un piso detrás del alto
    machon_max_m: float = 0.0            # viga con machón (2026-12-24): largo máximo del machón (0 = sin machones)
    columnas_sep_max_m: float = 0.0      # A5: separación máxima de columnas en un eje de luz (0 = no se miden)
    max_crece_en_ancho: bool = False     # etapa 4, 1c: el max prueba primero el ancho mayor; garaje fijo, la escalera
                                         #   puede correrse solo por el ensanche

    @property
    def garaje_frente_min_m(self) -> float:
        """S4: frente del garaje ≥ portón + 2 × margen (4,88 + 1,2 = 6,08)."""
        return self.porton_m + 2 * self.porton_margen_m


def config_esquema(distribucion: dict) -> ConfigEsquema:
    """Lee `esquema` (y la grilla y `estructura.viga_max_m`) de distribucion.yaml."""
    d = distribucion["esquema"]
    c = d["circulacion"]
    return ConfigEsquema(
        activo=bool(d.get("activo", False)), bloque_de=dict(d["bloque_de"]),
        flex_piso_1=frozenset(d.get("flex_piso_1") or ()), zona_a_bloque=dict(d["zona_a_bloque"]),
        zona_a_bloque_piso_alto=dict(d.get("zona_a_bloque_piso_alto") or {}),
        pasillo_ancho_m=float(c["pasillo_ancho_m"]), pasillo_descuento_m=float(c["pasillo_descuento_m"]),
        holgura_pct=float(c["holgura_pct"]), circ_meta=(float(c["meta_min_pct"]), float(c["meta_max_pct"])),
        luz_max_m=float(d["luz_max_m"]), luz_garaje_m=float(d["luz_garaje_m"]),
        arriostramiento_max_m=float(d["arriostramiento_max_m"]), proporcion_max=float(d["proporcion_max"]),
        proporcion_franja={k: float(v) for k, v in (d.get("proporcion_franja") or {}).items()},
        rectangular_min_pct=float(d["rectangular_min_pct"]),
        conexion_min={k: float(v) for k, v in d["conexion_min_m"].items()},
        porton_m=float(d["porton_m"]), porton_margen_m=float(d["porton_margen_m"]),
        entrada_min_m2=float(d["entrada_min_m2"]), entrada_lado_min_m=float(d["entrada_lado_min_m"]),
        patio_lado_min_m=float(d["patio_lado_min_m"]),
        apilar_sobre=frozenset(d.get("apilar_sobre") or ()), max_candidatos=int(d["max_candidatos"]),
        max_tipologias=int(d["max_tipologias"]), puntaje={k: float(v) for k, v in d["puntaje"].items()},
        grilla_m=float(distribucion["algoritmo"]["grilla_m"]),
        viga_max_m=float((distribucion.get("estructura") or {}).get("viga_max_m", 6.6)),
        faltante_alto_max_pct=float(d.get("faltante_alto_max_pct", 15)),
        anchos_zona=int(d.get("anchos_zona", 8)),
        filas_privado_extra=int(d.get("filas_privado_extra", 4)),
        holgura_privado_pct=float(d.get("holgura_privado_pct", c["holgura_pct"])),
        privado_ancho_min_m=_privado_ancho_min(d.get("zona_privada") or {}),
        entrante_lado_min_m=float((d.get("entrante") or {}).get("lado_min_m", 1.8)),
        entrante_area_min_m2=float((d.get("entrante") or {}).get("area_min_m2", 0)),
        recinto_min={k: (float(v[0]), float(v[1]))
                     for k, v in ((d.get("zona_privada") or {}).get("minimos_m") or {}).items()},
        circ_meta_pisos={int(k): (float(v[0]), float(v[1])) for k, v in (c.get("meta_por_pisos") or {}).items()},
        brazo_min_m=float((d.get("zona_privada") or {}).get("brazo_min_m", 3.0)),
        brazo_tolerancia_m2=float((d.get("zona_privada") or {}).get("brazo_tolerancia_m2", 3.0)),
        ranura_ancho_m=float(((d.get("zona_privada") or {}).get("ranura") or {}).get("ancho_m", 0.0)),
        ranura_hall_m=float(((d.get("zona_privada") or {}).get("ranura") or {}).get("hall_m", 1.2)),
        pie_escalera_m=float(d.get("pie_escalera_m", 0.0)),
        bajo_escalera=dict(d.get("bajo_escalera") or {}),
        en_garaje=dict(d.get("en_garaje") or {}),
        servicio=dict(d.get("servicio") or {}),
        social_fondo_l_min_m=float(d.get("social_fondo_l_min_m", 0.0)),
        muro_alto_descarte=bool(d.get("muro_alto_descarte", False)),
        mutacion_areas_crecen=bool(d.get("mutacion_areas_crecen", False)),
        un_piso_fondo_min_m=float((d.get("apoyos_alto") or {}).get("un_piso_fondo_min_m", 0.0)),
        machon_max_m=float((d.get("apoyos_alto") or {}).get("machon_max_m", 0.0)),
        columnas_sep_max_m=float((d.get("apoyos_alto") or {}).get("columnas_sep_max_m", 0.0)),
        max_crece_en_ancho=bool(d.get("max_crece_en_ancho", False)))


def _privado_ancho_min(z: dict) -> float:
    """El ala privada necesita al menos un dormitorio (su lado corto) más el pasillo para tener puertas (Z3)."""
    if not z:
        return 0.0
    dorm = min(float(v[0]) for k, v in (z.get("minimos_m") or {}).items() if k.startswith("dorm")) \
        if any(k.startswith("dorm") for k in (z.get("minimos_m") or {})) else 0.0
    return dorm + float(z.get("pasillo_ancho_m", 0.0))


@dataclass
class Eje:
    """Línea guía donde van muros estructurales o vigas. `dir` 'x': longitudinal (x constante, de la vía al fondo);
    'y': transversal (y constante). `tramos`: dónde rige; `sin_muro`: partes que no caen sobre un borde de bloque del
    piso 1 (ahí Z3 pone un muro o se declara una viga)."""
    id: str
    dir: str
    pos: float
    origen: str                      # exterior | borde | luz | arriostramiento
    tramos: list = field(default_factory=list)
    sin_muro: list = field(default_factory=list)


@dataclass
class Bloque:
    """Bloque de zona en un piso: uno o dos rectángulos (L) alineados a ejes."""
    nombre: str
    piso: int
    rects: list                      # [(x0, y0, x1, y1)] en metros
    area_objetivo_m2: float
    espacios: list                   # ids del 04
    programa_m2: float = 0.0
    pasillo_m2: float = 0.0

    @property
    def area_m2(self) -> float:
        return round(sum((r[2] - r[0]) * (r[3] - r[1]) for r in self.rects), 3)

    @property
    def forma(self) -> str:
        return "rectangulo" if len(self.rects) == 1 else "L"


@dataclass
class Conexion:
    """Borde compartido que tiene que llevar paso: entre dos bloques, o de un bloque a un exterior (via, patio)."""
    a: str
    b: str
    piso: int
    tipo: str                        # interior | principal | patio | porton | servicio_social
    largo_m: float
    minimo_m: float
    obligatoria: bool = True
    borde: tuple | None = None       # ((x0, y0), (x1, y1)) del tramo compartido más largo

    @property
    def cumple(self) -> bool:
        return self.largo_m >= self.minimo_m - 1e-6


@dataclass(frozen=True)
class Semilla:
    """Lo que el esquema del min fija para que el opt y el max crezcan sobre él (mutación, E2-D8 de
    doc/e1_e2_referencias.md). Todo en celdas de la grilla, con el origen en la esquina del polígono del 02."""
    variante: str                    # la variante del min de la que sale
    tipologia: str                   # nombre del árbol (sin espejo ni ancho)
    espejar: bool
    ancho: int                       # ancho de la huella del piso 1: opt y max no la angostan
    fijos: tuple                     # ((bloque, (x0, y0, x1, y1)), ...) del piso 1 que no se mueven (garaje, escalera)
    alto: tuple                      # piezas del piso alto del min: el alto del opt y del max las contiene
    areas: tuple = ()                # ((piso, bloque, m2), ...) del min: el opt y el max no bajan de ahí (etapa 4, 1d)


@dataclass
class Esquema:
    variante: str
    tipologia: str
    ejes: list
    bloques: dict                    # piso -> [Bloque]
    exteriores: dict                 # antejardin, patio, circulacion_exterior: (x0, y0, x1, y1)
    envolvente: dict                 # tipo (rectangular | escalonada), huellas por piso, recorte
    conexiones: list
    anclas: list
    medido: dict
    descartes: list
    puntaje: float
    accesos: list = field(default_factory=list)   # Z2: Acceso por conexión (vacío si no se pasaron las aberturas)
    zonas: dict = field(default_factory=dict)     # Z3: {(piso, bloque): ResultadoZona}
    semilla: Semilla | None = None                # E2-D8: lo que este esquema fija si es el del min

    @property
    def valido(self) -> bool:
        return not self.descartes

    def bloque(self, piso: int, nombre: str):
        return next((b for b in self.bloques.get(piso, []) if b.nombre == nombre), None)

    def a_dict(self) -> dict:
        """Forma serializable (para el dibujo y, en Z4, el campo aditivo `esquema` del 05)."""
        r = lambda t: [round(v, 3) for v in t]   # noqa: E731
        return {
            "variante": self.variante, "tipologia": self.tipologia, "puntaje": self.puntaje,
            "descartes": list(self.descartes),
            "ejes": [{"id": e.id, "dir": e.dir, "pos": round(e.pos, 3), "origen": e.origen,
                      "tramos": [r(t) for t in e.tramos], "sin_muro": [r(t) for t in e.sin_muro]} for e in self.ejes],
            "bloques": {p: [{"nombre": b.nombre, "forma": b.forma, "rects_m": [r(x) for x in b.rects],
                             "area_objetivo_m2": round(b.area_objetivo_m2, 2), "area_m2": round(b.area_m2, 2),
                             "espacios": list(b.espacios)} for b in bs] for p, bs in self.bloques.items()},
            "exteriores": {k: r(v) for k, v in self.exteriores.items()},
            "envolvente": self.envolvente,
            "conexiones": [{"entre": [c.a, c.b], "piso": c.piso, "tipo": c.tipo, "largo_m": round(c.largo_m, 2),
                            "minimo_m": c.minimo_m, "obligatoria": c.obligatoria, "cumple": c.cumple,
                            "borde": None if c.borde is None else [r(p) for p in c.borde]} for c in self.conexiones],
            "anclas": list(self.anclas), "medido": self.medido,
            "accesos": [a.a_dict() for a in self.accesos],
            "zonas": [z.a_dict() for z in self.zonas.values()],
        }
