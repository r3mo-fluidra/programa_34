"""Accesos del esquema (etapa Z2 de doc/plan_m5_zonas_ejes.md): cada conexión obligatoria de Z1 pasa a ser una
abertura concreta sobre su borde, con tipo, ancho, posición, lado de barrido, zona libre y margen. Son los datos de
entrada de los módulos de zona (Z3). No cambian plantas ni se escriben en el 05 (E2).

Anchos y marcos salen de `aberturas.yaml` (los mismos datos del m6); lo propio del esquema, de
`distribucion.yaml` (`esquema.accesos`). Sin azar: cada acceso prueba posiciones cada `paso_m` a lo largo de su borde
y se queda con la más cercana a su punto objetivo (recorridos cortos entre bloques).

Decisiones del usuario (2026-12-22): la puerta cortafuego garaje–casa abre hacia la casa (servicio); cocina–social
es vano de hasta 1,2 m, o abierto si la variante fusiona la cocina en great room o planta abierta (va como dato del
ancla de la cocina, porque los dos quedan en el bloque social); la puerta de servicio al retiro lateral es opcional.
"""
from __future__ import annotations

from programa_34.m5_distribucion.esquema.reglas import compartido

import math
from dataclasses import dataclass, field

FUSION_ABIERTA = ("great_room", "planta_abierta")
SERVICIO_PATIO = ("mudroom", "lavanderia_mudroom", "lavanderia")


@dataclass
class Acceso:
    """Abertura del esquema sobre un borde. `tramo`: ((x0, y0), (x1, y1)) del hueco, en metros."""
    id: str
    piso: int
    entre: tuple                     # (bloque, bloque o exterior: via | patio | lateral)
    tipo: str                        # principal | porton | cortafuego | vano | puerta | patio | escalera | servicio_exterior
    operacion: str                   # batiente | corrediza | vano | porton | llegada
    ancho_m: float
    tramo: tuple | None = None
    abre_hacia: str | None = None    # bloque hacia el que barre la hoja (o donde queda la llegada)
    zona_libre: tuple | None = None  # (x0, y0, x1, y1) que el módulo de zona no puede ocupar
    margen_m: float = 0.0            # borde que sobra para deslizar el acceso sin cambiar de borde
    obligatoria: bool = True
    bisagra: tuple | None = None     # batientes: la jamba de las bisagras, en la punta del borde (la hoja abre contra
                                     #   el muro de la esquina, usuario 2026-12-23)
    fallas: list = field(default_factory=list)
    avisos: list = field(default_factory=list)   # no impiden el acceso: p. ej. poco margen para deslizarlo en Z3

    @property
    def cabe(self) -> bool:
        return not self.fallas

    def a_dict(self) -> dict:
        r = lambda t: None if t is None else [round(v, 3) for v in t]   # noqa: E731
        return {"id": self.id, "piso": self.piso, "entre": list(self.entre), "tipo": self.tipo,
                "operacion": self.operacion, "ancho_m": self.ancho_m,
                "tramo": None if self.tramo is None else [r(p) for p in self.tramo], "abre_hacia": self.abre_hacia,
                "bisagra": r(self.bisagra),
                "zona_libre": r(self.zona_libre), "margen_m": round(self.margen_m, 2),
                "obligatoria": self.obligatoria, "fallas": list(self.fallas), "avisos": list(self.avisos)}


def datos_accesos(aberturas: dict, esquema_cfg: dict) -> dict:
    """Lo que Z2 usa de aberturas.yaml y de `esquema.accesos` de distribucion.yaml, en un solo mapa."""
    gen, pu = aberturas["general"], aberturas["puertas"]
    a = esquema_cfg.get("accesos") or {}
    return {
        "marco": float(gen["marco_m"]), "marco_ext": float(gen["marco_exterior_m"]), "manija": float(gen["manija_m"]),
        "principal": float(pu["principal"]["ancho_m"]), "exterior": float(pu["exterior"]["ancho_m"]),
        "patio": float(pu["patio"]["ancho_m"]), "cortafuego": float(pu["cortafuego"]["ancho_m"]),
        "porton": float(pu["porton_por_auto_m"]) * int(a.get("autos", 2)),
        "vano": float(pu["vano_ancho_max_m"]), "puerta": float(a.get("puerta_interior_m", 0.81)),
        "llegada": float(a.get("escalera_llegada_m", 0.9)), "zona_libre": float(a.get("zona_libre_m", 0.9)),
        "margen": float(a.get("margen_m", 0.3)), "paso": float(a.get("paso_m", 0.3)),
        "porton_margen": float(esquema_cfg.get("porton_margen_m", 0.6)),
        "servicio_exterior": bool(a.get("servicio_exterior", True)),
        "cocina_abierta": bool(a.get("cocina_abierta", True)),
        "cortafuego_centrado": bool(a.get("cortafuego_centrado", False)),
        "cortafuego_lado_casa": bool(a.get("cortafuego_lado_casa", False)),
        "entrada_abierta": bool(a.get("entrada_abierta", False)),
        "bajo_escalera": tuple((esquema_cfg.get("bajo_escalera") or {}).get("tipos") or ()),
        "zona_privada": _datos_zona(esquema_cfg) if esquema_cfg.get("zona_privada") else None,
        "bajo_escalera_cfg": dict(esquema_cfg.get("bajo_escalera") or {}),
        "servicio_cfg": dict(esquema_cfg.get("servicio") or {}),
        "social_cfg": dict(esquema_cfg.get("social_p1") or {}),
        "unir_ejes_m": float(esquema_cfg.get("unir_ejes_m", 0.0)),
        "closets_dormitorios": bool(esquema_cfg.get("closets_dormitorios", False)),
        "porches_cfg": dict(esquema_cfg.get("porches") or {}),
        "en_garaje_cfg": dict(esquema_cfg.get("en_garaje") or {}),
        "puertas_tipo": {t: float(v["puerta_m"]) for t, v in (aberturas.get("espacios") or {}).items()
                         if isinstance(v, dict) and "puerta_m" in v},
    }


def _datos_zona(esquema_cfg):
    from programa_34.m5_distribucion.esquema.zona_privada import datos_zona
    return datos_zona(esquema_cfg)


# --- geometría sobre un borde -------------------------------------------------------------------------------------

def _lado(rects: list, borde: tuple) -> int:
    """+1 si el bloque queda del lado positivo del borde (arriba de un borde horizontal, a la derecha de uno
    vertical), −1 si del negativo, 0 si no toca."""
    (x0, y0), (x1, y1) = borde
    hor = abs(y0 - y1) < 1e-6
    for r in rects:
        if hor and min(r[2], max(x0, x1)) - max(r[0], min(x0, x1)) > 1e-6:
            if abs(r[1] - y0) < 1e-6:
                return 1
            if abs(r[3] - y0) < 1e-6:
                return -1
        if not hor and min(r[3], max(y0, y1)) - max(r[1], min(y0, y1)) > 1e-6:
            if abs(r[0] - x0) < 1e-6:
                return 1
            if abs(r[2] - x0) < 1e-6:
                return -1
    return 0


def _punto(borde: tuple, s: float) -> tuple:
    (x0, y0), (x1, y1) = borde
    if abs(y0 - y1) < 1e-6:
        return (min(x0, x1) + s, y0)
    return (x0, min(y0, y1) + s)


def _largo(borde: tuple) -> float:
    (x0, y0), (x1, y1) = borde
    return abs(x1 - x0) + abs(y1 - y0)


def _zona(borde: tuple, s: float, ancho: float, lado: int, fondo: float) -> tuple:
    """Rectángulo de `ancho` × `fondo` pegado al hueco que empieza en `s`, del lado `lado` del borde."""
    (x0, y0), (x1, y1) = borde
    if abs(y0 - y1) < 1e-6:
        a = min(x0, x1) + s
        return (a, y0, a + ancho, y0 + fondo) if lado > 0 else (a, y0 - fondo, a + ancho, y0)
    a = min(y0, y1) + s
    return (x0, a, x0 + fondo, a + ancho) if lado > 0 else (x0 - fondo, a, x0, a + ancho)


def _dentro(z: tuple, rects: list) -> bool:
    """La zona cae dentro de la unión de los rectángulos (se mide por área, en celdas de 5 cm)."""
    paso = 0.05
    nx, ny = max(1, round((z[2] - z[0]) / paso)), max(1, round((z[3] - z[1]) / paso))
    for i in range(nx):
        for j in range(ny):
            x, y = z[0] + (i + 0.5) * paso, z[1] + (j + 0.5) * paso
            if not any(r[0] - 1e-6 <= x <= r[2] + 1e-6 and r[1] - 1e-6 <= y <= r[3] + 1e-6 for r in rects):
                return False
    return True


def _centro(rects: list) -> tuple:
    a = sum((r[2] - r[0]) * (r[3] - r[1]) for r in rects) or 1.0
    return (sum((r[0] + r[2]) / 2 * (r[2] - r[0]) * (r[3] - r[1]) for r in rects) / a,
            sum((r[1] + r[3]) / 2 * (r[2] - r[0]) * (r[3] - r[1]) for r in rects) / a)


def _centro_acceso(a: Acceso) -> tuple:
    (x0, y0), (x1, y1) = a.tramo
    return ((x0 + x1) / 2, (y0 + y1) / 2)


def _pisa(z: tuple, otras: list) -> bool:
    return any(min(z[2], o[2]) - max(z[0], o[0]) > 1e-6 and min(z[3], o[3]) - max(z[1], o[1]) > 1e-6 for o in otras)


def _colocar(acc: Acceso, borde: tuple, holgura: float, objetivo: tuple | None, lado_zona: int | None,
             rects_zona: list | None, fondo: float, d: dict, centrado: bool = False, evitar: list = (),
             evitar_acc: list = ()) -> Acceso:
    """Pone `acc` sobre `borde` con `holgura` libre a cada punta; elige la posición más cercana a `objetivo` (o
    centrada) cuya zona libre no pise las de `evitar` (los accesos ya puestos en el piso), si hay alguna así.
    Llena tramo, zona libre, margen y fallas."""
    L = _largo(borde)
    libre = L - acc.ancho_m - 2 * holgura
    if libre < -1e-6:
        acc.fallas.append(f"borde de {L:.2f} m < {acc.ancho_m:g} + 2 × {holgura:g}")
        s = max(0.0, (L - acc.ancho_m) / 2)
    else:
        n = int(libre / d["paso"] + 1e-9)
        cand = sorted({round(holgura + k * d["paso"], 3) for k in range(n + 1)} | {round(holgura + libre, 3),
                                                                                   round(holgura + libre / 2, 3)})
        prof = max(fondo, d["zona_libre"])

        def pisa(s):
            return bool(lado_zona) and bool(evitar) and _pisa(_zona(borde, s, acc.ancho_m, lado_zona, prof), evitar)
        if acc.operacion == "batiente" and centrado and acc.tipo == "cortafuego":
            # etapa 1 (usuario, 2026-12-23, noche): la cortafuego al centro del muro; la bisagra en la jamba lejos de
            # `objetivo` (la casa), donde va el muro que parte el servicio y contra el que abre la hoja
            s = round(round((holgura + libre / 2) / 0.05) * 0.05, 3)
            j0, j1 = _punto(borde, s), _punto(borde, s + acc.ancho_m)
            acc.bisagra = j0 if objetivo is None or math.dist(j0, objetivo) >= math.dist(j1, objetivo) else j1
        elif acc.operacion == "batiente":
            # usuario (2026-12-23): la puerta batiente va a una punta del borde, con la bisagra del lado de la esquina,
            # para que la hoja abra contra el muro y no quede en medio del recinto
            hb = holgura if acc.tipo in ("principal", "servicio_exterior") else min(holgura, d["marco"])
            puntas = sorted({round(hb, 3), round(L - acc.ancho_m - hb, 3)})
            ref = objetivo
            if ref is None:   # sin objetivo: la punta más lejos de los accesos ya puestos (p. ej. del portón)
                otros_c = [_centro_acceso(x) for x in evitar_acc]
                ref = None if not otros_c else min(otros_c, key=lambda c: math.dist(c, _punto(borde, L / 2)))
                clave = (lambda s: (pisa(s), -math.dist(_punto(borde, s + acc.ancho_m / 2), ref), s)) if ref else \
                    (lambda s: (pisa(s), s))
            else:
                clave = lambda s: (pisa(s), math.dist(_punto(borde, s + acc.ancho_m / 2), ref), s)   # noqa: E731
            s = min(puntas, key=clave)
            acc.bisagra = _punto(borde, s) if s <= (L - acc.ancho_m) / 2 else _punto(borde, s + acc.ancho_m)
        elif centrado or objetivo is None:
            centro = round(holgura + libre / 2, 3)
            s = min(cand, key=lambda s: (pisa(s), abs(s - centro), s))
        else:
            s = min(cand, key=lambda s: (pisa(s), math.dist(_punto(borde, s + acc.ancho_m / 2), objetivo), s))
        acc.margen_m = max(0.0, libre)
        if libre < d["margen"] - 1e-6:
            acc.avisos.append(f"margen {libre:.2f} < {d['margen']:g}")
    a, b = _punto(borde, s), _punto(borde, s + acc.ancho_m)
    acc.tramo = (a, b)
    if lado_zona and rects_zona is not None:
        acc.zona_libre = _zona(borde, s, acc.ancho_m, lado_zona, max(fondo, d["zona_libre"]))
        if not _dentro(acc.zona_libre, rects_zona):
            acc.fallas.append("zona libre fuera de su bloque")
    return acc


def _solapes(accesos: list) -> None:
    """Dos huecos sobre la misma línea de muro no se pisan (con el marco entre los dos)."""
    for i, a in enumerate(accesos):
        for b in accesos[i + 1:]:
            if a.piso != b.piso or a.tramo is None or b.tramo is None:
                continue
            (ax0, ay0), (ax1, ay1) = a.tramo
            (bx0, by0), (bx1, by1) = b.tramo
            if abs(ay0 - ay1) < 1e-6 and abs(by0 - by1) < 1e-6 and abs(ay0 - by0) < 1e-6:
                lo, hi = max(min(ax0, ax1), min(bx0, bx1)), min(max(ax0, ax1), max(bx0, bx1))
            elif abs(ax0 - ax1) < 1e-6 and abs(bx0 - bx1) < 1e-6 and abs(ax0 - bx0) < 1e-6:
                lo, hi = max(min(ay0, ay1), min(by0, by1)), min(max(ay0, ay1), max(by0, by1))
            else:
                continue
            if hi > lo + 1e-6:
                a.fallas.append(f"se pisa con {b.id}")
                b.fallas.append(f"se pisa con {a.id}")


# --- accesos de un esquema ----------------------------------------------------------------------------------------

def accesos(esq, ctx, d: dict) -> list:
    """Los accesos del esquema `esq` (Esquema de Z1) de la variante `ctx`. Orden: lo fijo primero (portón, puerta
    principal), luego lo que se acerca a lo ya puesto."""
    bl = {(b.piso, b.nombre): b for bs in esq.bloques.values() for b in bs}
    con = {(c.piso, frozenset((c.a, c.b))): c for c in esq.conexiones if c.borde is not None}
    salida: list = []
    ya: dict = {}

    def conexion(p, a, b):
        return con.get((p, frozenset((a, b))))

    def rects(p, n):
        b = bl.get((p, n))
        return b.rects if b else []

    def nuevo(id_, p, a, b, tipo, oper, ancho, hacia, holgura, objetivo, fondo=0.0, centrado=False, obligatoria=True,
              borde=None):
        c = conexion(p, a, b)
        borde = borde or (c.borde if c else None)
        if borde is None:
            return None
        acc = Acceso(id_, p, (a, b), tipo, oper, round(ancho, 3), abre_hacia=hacia, obligatoria=obligatoria)
        lado = _lado(rects(p, hacia), borde) if hacia else None
        evitar = [x.zona_libre for x in salida if x.piso == p and x.zona_libre]
        _colocar(acc, borde, holgura, objetivo, lado, rects(p, hacia) if hacia else None, fondo, d, centrado, evitar,
                 [x for x in salida if x.piso == p and x.tramo])
        salida.append(acc)
        ya[id_] = acc
        return acc

    interior = d["marco"] + d["manija"]
    # 1. portón del garaje, centrado en su frente (≥ porton_margen a cada lado)
    nuevo("porton", 1, "garaje", "via", "porton", "porton", d["porton"], None, d["porton_margen"], None,
          centrado=True)
    # 2. puerta principal en el frente de la entrada, abre hacia la entrada; lo más lejos posible del portón dentro
    #    de su borde no hace falta: basta el marco exterior y el centro del vestíbulo
    ent = rects(1, "entrada")
    # usuario (2026-12-23): la hoja abre del lado del muro del garaje (la punta del borde más cerca del portón), para
    # que el recorrido no deje bolsillos hacia la cocina
    obj_pr = _centro_acceso(ya["porton"]) if "porton" in ya else None
    nuevo("principal", 1, "entrada", "via", "principal", "batiente", d["principal"], "entrada", d["marco_ext"],
          obj_pr, centrado=True)
    principal = _centro_acceso(ya["principal"]) if "principal" in ya else (_centro(ent) if ent else None)
    gs = conexion(1, "garaje", "servicio")
    borde_ge = compartido(rects(1, "garaje"), ent)[1] if ent and rects(1, "garaje") else None
    if esq.medido.get("sin_mudroom") and borde_ge:
        # M6 (usuario, 2026-12-24; refs. 1, 7 y 8): alternativa del min sin mudroom. La cortafuego entra del garaje
        # al vestíbulo, en la punta del lado de la escalera (lockers junto a ella, en la entrada); la lavandería
        # abre a la cocina con su puerta
        nuevo("garaje_entrada", 1, "garaje", "entrada", "cortafuego", "batiente", d["cortafuego"], "entrada",
              interior, _centro([ent[-1]]), borde=borde_ge)
        nuevo("servicio_social", 1, "servicio", "social", "puerta", "batiente", d["puerta"], "servicio", d["marco"],
              _centro(ent))
    elif d["cortafuego_lado_casa"] and gs and ent:
        # usuario (2026-12-24, S-A tras el crítico de circulaciones): sin circulación cruzada en el mudroom. La
        # cortafuego va en la punta del muro del garaje del lado de la casa (bisagra en la esquina) y el vano a la
        # cocina justo enfrente: recorrido recto; la lavandería queda en el otro extremo, ventilada
        casa = _centro(ent)
        cf = nuevo("garaje_servicio", 1, "garaje", "servicio", "cortafuego", "batiente", d["cortafuego"], "servicio",
                   interior, casa)
        nuevo("servicio_social", 1, "servicio", "social", "vano", "vano", d["vano"], "social", d["marco"],
              _centro_acceso(cf))
    elif d["cortafuego_centrado"] and gs and ent:
        # etapa 1 (usuario, 2026-12-23, noche): la cortafuego al centro del muro del garaje parte el servicio en dos;
        # el mudroom queda del lado de la casa (la entrada) y el vano a la cocina, sobre el mudroom
        casa = _centro(ent)
        cf = nuevo("garaje_servicio", 1, "garaje", "servicio", "cortafuego", "batiente", d["cortafuego"], "servicio",
                   interior, casa, centrado=True)
        obj_v = _mitad_casa(gs.borde, cf, casa)
        nuevo("servicio_social", 1, "servicio", "social", "vano", "vano", d["vano"], "social", d["marco"], obj_v)
    else:
        # 3. mudroom → cocina (servicio–social): vano, lo más cerca del garaje; lleva el ancla de la cocina
        obj_g = _punto(gs.borde, _largo(gs.borde) / 2) if gs else None
        nuevo("servicio_social", 1, "servicio", "social", "vano", "vano", d["vano"], "social", d["marco"], obj_g)
        # 4. garaje → servicio: puerta cortafuego que abre hacia la casa (servicio), junto al paso a la cocina
        obj_v = _centro_acceso(ya["servicio_social"]) if "servicio_social" in ya else None
        nuevo("garaje_servicio", 1, "garaje", "servicio", "cortafuego", "batiente", d["cortafuego"], "servicio",
              interior, obj_v)
    # 5. entrada → social: vano alineado con la puerta principal
    es = conexion(1, "entrada", "social")
    ancho_es = d["vano"]
    if es and _largo(es.borde) < d["vano"] + 2 * d["marco"]:   # vestíbulo-pasillo (franja R10): paso abierto de su ancho
        ancho_es = max(d["puerta"], round(_largo(es.borde) - 2 * d["marco"], 3))
    if d["entrada_abierta"] and es:   # etapa 1 (usuario, 2026-12-23, noche): entrada y cocina sin muro intermedio
        nuevo("entrada_social", 1, "entrada", "social", "abierto", "vano", round(_largo(es.borde), 3), None, 0.0, None,
              centrado=True)
    else:
        nuevo("entrada_social", 1, "entrada", "social", "vano", "vano", ancho_es, "social", d["marco"], principal)
    # 6. social → patio: corrediza en el fondo, del lado lejos del servicio (ahí va la cocina)
    serv = rects(1, "servicio")
    soc_patio = conexion(1, "social", "patio")
    obj_p = None
    if soc_patio and serv:
        cx = _centro(serv)[0]
        (x0, y0), (x1, y1) = soc_patio.borde
        obj_p = (max(x0, x1), y0) if abs(cx - min(x0, x1)) < abs(cx - max(x0, x1)) else (min(x0, x1), y0)
    nuevo("patio", 1, "social", "patio", "patio", "corrediza", d["patio"], "social", d["marco_ext"], obj_p)
    # 7. escalera en el piso 1: llegada desde la entrada o lo social (la obligatoria de Z1), cerca de la principal.
    #    La U (usuario, 2026-12-23, noche) arranca y llega por el mismo lado corto: el que da al privado de arriba,
    #    hacia el fondo (la llegada cae en la línea del pasillo alto; el descanso, hacia la vía)
    puntas = _puntas_u(esq)
    for c in esq.conexiones:
        if c.piso == 1 and "escalera" in (c.a, c.b) and c.obligatoria:
            otro = c.b if c.a == "escalera" else c.a
            borde = None
            if puntas:
                pie = puntas[0]
                for nombre in ("entrada", "social", "flex"):
                    t = _sobre(pie, rects(1, nombre))
                    if t:
                        otro, borde = nombre, t
                        break
                # etapa 1: con el medio baño bajo la U, el arranque es la mitad del pie del lado de la entrada y la
                # otra mitad es la puerta del medio baño
                arranque = mitades_pie(esq, d["bajo_escalera"])
                if arranque and borde and otro == "entrada":
                    borde = arranque[0]
            nuevo("escalera_1", 1, "escalera", otro, "escalera", "llegada", d["llegada"], otro, 0.0, principal,
                  borde=borde, centrado=bool(borde))
    # 8. flex → entrada
    if conexion(1, "flex", "entrada"):
        nuevo("flex", 1, "flex", "entrada", "puerta", "batiente", d["puerta"], "flex", interior, principal)
    # 9. ala privada del piso 1: un solo acceso (la conexión obligatoria de Z1), hacia el privado
    for c in esq.conexiones:
        if c.piso == 1 and "privado" in (c.a, c.b) and c.obligatoria:
            otro = c.b if c.a == "privado" else c.a
            obj = _centro_acceso(ya["entrada_social"]) if "entrada_social" in ya else principal
            nuevo("privado_1", 1, "privado", otro, "puerta", "batiente", d["puerta"], "privado", interior, obj)
    # 10. pisos altos: llegada de la escalera al privado, hacia el centro del ala (ahí empieza su pasillo)
    for p in sorted(esq.bloques):
        if p > 1 and conexion(p, "escalera", "privado"):
            if puntas and _sobre(puntas[1], rects(p, "privado")):
                nuevo(f"escalera_{p}", p, "escalera", "privado", "escalera", "llegada", d["llegada"], "privado", 0.0,
                      None, fondo=1.2, borde=_sobre(puntas[1], rects(p, "privado")), centrado=True)
                continue
            nuevo(f"escalera_{p}", p, "escalera", "privado", "escalera", "llegada", d["llegada"], "privado", 0.0,
                  _centro(rects(p, "privado")), fondo=1.2)
    # 11. opcional: puerta de servicio al retiro lateral (camino exterior al patio), si el servicio lo toca
    if d["servicio_exterior"] and serv and any(t in SERVICIO_PATIO for e in bl[(1, "servicio")].espacios
                                              for t in ctx.espacios[e].tipos):
        cx0, cy0, cx1, cy1 = esq.exteriores["circulacion_exterior"]
        for r in serv:
            for xl in (r[0], r[2]):
                if abs(xl - cx0) < 1e-6 or abs(xl - cx1) < 1e-6:
                    borde = ((xl, r[1]), (xl, r[3]))
                    nuevo("servicio_exterior", 1, "servicio", "lateral", "servicio_exterior", "batiente",
                          d["exterior"], "servicio", d["marco_ext"], (xl, r[3]), obligatoria=False, borde=borde)
                    break
            if "servicio_exterior" in ya:
                break
    _solapes(salida)
    for i, a in enumerate(salida):   # dos zonas libres que se pisan: aviso (Z3 puede deslizar uno de los dos)
        for b in salida[i + 1:]:
            if a.piso == b.piso and a.zona_libre and b.zona_libre:
                za, zb = a.zona_libre, b.zona_libre
                if min(za[2], zb[2]) - max(za[0], zb[0]) > 1e-6 and min(za[3], zb[3]) - max(za[1], zb[1]) > 1e-6:
                    a.avisos.append(f"zona libre se pisa con {b.id}")
                    b.avisos.append(f"zona libre se pisa con {a.id}")
    if "principal" in ya and "porton" in ya:   # S4: 0,6 m de muro entre portón y puerta principal
        (a0, _), (a1, _) = ya["principal"].tramo
        (b0, _), (b1, _) = ya["porton"].tramo
        gap = max(min(a0, a1) - max(b0, b1), min(b0, b1) - max(a0, a1))
        if gap < d["porton_margen"] - 1e-6:
            ya["principal"].fallas.append(f"a {gap:.2f} m del portón (< {d['porton_margen']:g})")
    if "garaje_servicio" in ya and ya["garaje_servicio"].abre_hacia == "privado":   # CRC R302.5.1
        ya["garaje_servicio"].fallas.append("puerta del garaje hacia un dormitorio")
    return salida


def _mitad_casa(borde, cf: Acceso, casa) -> tuple:
    """Punto medio, sobre `borde` (garaje–servicio), de la parte del servicio del lado de la casa respecto de la
    cortafuego (el mudroom): objetivo del vano a la cocina."""
    (x0, y0), (x1, y1) = borde
    (a0, b0), (a1, b1) = cf.tramo
    if abs(y0 - y1) < 1e-6:
        lo, hi = (min(x0, x1), max(a0, a1)) if casa[0] < (a0 + a1) / 2 else (min(a0, a1), max(x0, x1))
        return ((lo + hi) / 2, y0)
    lo, hi = (min(y0, y1), max(b0, b1)) if casa[1] < (b0 + b1) / 2 else (min(b0, b1), max(y0, y1))
    return (x0, (lo + hi) / 2)


def mitades_pie(esq, tipos_bajo: tuple):
    """Etapa 1 (usuario, 2026-12-23, noche): con un espacio de `tipos_bajo` (el medio baño) en el bloque escalera,
    el lado corto del pie de la U se parte en dos mitades: (arranque, bajo) — el arranque, la del lado de la entrada;
    bajo, la otra, bajo el extremo alto del segundo tramo (ahí va el medio baño). None si no aplica."""
    b = esq.bloque(1, "escalera")
    puntas = _puntas_u(esq)
    if b is None or not puntas or not tipos_bajo:
        return None
    if not any(e == t or e.startswith(t + "_") for e in b.espacios for t in tipos_bajo):   # ids del 04: tipo_n
        return None
    ent = esq.bloque(1, "entrada")
    if ent is None:
        return None
    (x0, y0), (x1, y1) = puntas[0]
    ce = _centro(ent.rects[:1])
    if abs(y0 - y1) < 1e-6:
        xa, xb = min(x0, x1), max(x0, x1)
        xm = (xa + xb) / 2
        izq, der = ((xa, y0), (xm, y0)), ((xm, y0), (xb, y0))
        return (der, izq) if ce[0] > xm else (izq, der)
    ya_, yb = min(y0, y1), max(y0, y1)
    ym = (ya_ + yb) / 2
    aba, arr = ((x0, ya_), (x0, ym)), ((x0, ym), (x0, yb))
    return (arr, aba) if ce[1] > ym else (aba, arr)


def _puntas_u(esq):
    """(pie, llegada) de la escalera en U: el mismo lado corto, el primero (el del fondo, luego el otro) que toca el
    privado del piso alto; None si la casa es de un piso o ningún lado corto da al privado."""
    b = esq.bloque(1, "escalera")
    if b is None or 2 not in esq.bloques:
        return None
    x0, y0, x1, y1 = b.rects[0]
    if y1 - y0 >= x1 - x0:
        lados = (((x0, y1), (x1, y1)), ((x0, y0), (x1, y0)))
    else:
        lados = (((x1, y0), (x1, y1)), ((x0, y0), (x0, y1)))
    alto = esq.bloque(2, "privado")
    for lado in lados:
        if alto and _sobre(lado, alto.rects):
            return lado, lado
    return None


def _sobre(seg, rects):
    """El tramo de `seg` que comparte con el borde de alguno de `rects` (el más largo), o None."""
    (x0, y0), (x1, y1) = seg
    hor = abs(y0 - y1) < 1e-6
    mejor = None
    for r in rects:
        if hor and (abs(r[1] - y0) < 1e-6 or abs(r[3] - y0) < 1e-6):
            lo, hi = max(min(x0, x1), r[0]), min(max(x0, x1), r[2])
            t = ((lo, y0), (hi, y0))
        elif not hor and (abs(r[0] - x0) < 1e-6 or abs(r[2] - x0) < 1e-6):
            lo, hi = max(min(y0, y1), r[1]), min(max(y0, y1), r[3])
            t = ((x0, lo), (x0, hi))
        else:
            continue
        if hi - lo > 1e-6 and (mejor is None or hi - lo > _largo(mejor)):
            mejor = t
    return mejor


def ancla_cocina(esq, ctx, abierta: bool = True) -> str:
    """Cocina–social dentro del bloque social (decisión 2 de Z2). Usuario (2026-12-23): planta abierta mientras se
    pueda, así que es `abierto` salvo que los datos lo apaguen (`esquema.accesos.cocina_abierta: false`); entonces,
    abierto si la variante fusiona la cocina en great room o planta abierta (o la casa es escalonada) y vano si no."""
    if abierta or esq.envolvente.get("tipo") == "escalonada":   # la escalonada siempre en planta abierta
        return "abierto"
    social = esq.bloque(1, "social")
    fus = {ctx.espacios[e].tipo for e in (social.espacios if social else [])}
    return "abierto" if fus & set(FUSION_ABIERTA) else "vano"
