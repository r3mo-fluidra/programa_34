"""Esquema de zonas y ejes (etapa Z1 del plan doc/plan_m5_zonas_ejes.md): bloques, ejes, conexiones y reglas."""
import copy
import re
import time

import pytest

from programa_34.m5_distribucion import aplicacion
from programa_34.m5_distribucion.esquema import config_esquema, esquemas
from programa_34.m5_distribucion.validacion import validar_distribucion

from conftest import ARCHIVOS, GENERADO, PROYECTO, RAIZ, almacen_ejemplo, leer

LOTE = (0.0, 0.0, 15.24, 30.48)   # 01_sitio.yaml del ejemplo


@pytest.fixture(scope="module")
def ce():
    return config_esquema(leer("distribucion"))


@pytest.fixture(scope="module")
def todos(ejemplo, ce):
    env = ejemplo["envolvente"]
    return {vid: esquemas(ejemplo["contexto"](vid), ejemplo["poligonos"], env["frente"], ce, LOTE,
                          env["huella_max_m2"]) for vid in ejemplo["variantes"]}


def test_cada_variante_tiene_un_esquema_sin_descarte(todos):
    sin = [vid for vid, es in todos.items() if not any(s.valido for s in es)]
    assert not sin, sin
    assert all(es[0].valido for es in todos.values())   # los válidos van primero


def test_ninguna_crujia_con_piso_encima_pasa_la_luz(todos, ce):
    for vid, es in todos.items():
        for s in es:
            assert s.medido["penalizaciones"]["crujia_exceso_m"] == 0, (vid, s.tipologia)
            assert s.medido["crujia_max_con_piso_m"] <= ce.luz_garaje_m + 1e-6


def test_conexiones_obligatorias_con_su_largo_minimo(todos, ce):
    for vid, es in todos.items():
        s = next(s for s in es if s.valido)
        oblig = {(c.a, c.b): c for c in s.conexiones if c.obligatoria}
        assert all(c.cumple for c in oblig.values()), vid
        assert oblig[("servicio", "social")].largo_m >= ce.conexion_min["servicio_social"]      # S1
        assert oblig[("entrada", "via")].largo_m >= ce.conexion_min["principal"]
        assert oblig[("social", "patio")].largo_m >= ce.conexion_min["patio"]
        assert oblig[("garaje", "via")].largo_m >= ce.garaje_frente_min_m - 1e-6                  # S4: portón
        assert ("entrada", "social") in oblig and ("garaje", "servicio") in oblig
        if 2 in s.bloques:
            assert ("escalera", "privado") in oblig


def test_patio_al_fondo_y_circulacion_exterior_por_el_retiro(todos):
    """E1: el patio siempre detrás de la huella del piso 1; la circulación exterior va por un retiro lateral."""
    for vid, es in todos.items():
        for s in es:
            h = s.envolvente["huellas_m"][1]
            assert s.exteriores["patio"][1] == pytest.approx(h[3])
            ce_ = s.exteriores["circulacion_exterior"]
            assert ce_[1] == pytest.approx(h[1]) and ce_[3] == pytest.approx(h[3])
            assert ce_[0] == pytest.approx(h[2]) or ce_[2] == pytest.approx(h[0])


def test_habitable_sobre_el_garaje_sin_penalizacion(todos, ce):
    """E2-D1 (doc/e1_e2_referencias.md, reemplaza a E4): sobre el garaje es normal; si pasa, la viga va declarada."""
    assert ce.puntaje["sobre_garaje"] == 0
    for vid, es in todos.items():
        for s in es:
            if s.medido["penalizaciones"]["sobre_garaje"]:
                assert "viga_garaje" in s.envolvente, vid


def test_mutacion_opt_y_max_crecen_sobre_el_min(ejemplo, ce):
    """E2-D8: el opt y el max de la v1 usan la tipología y el espejo del min, no angostan la huella y el alto
    contiene el del min; si algo se movió, queda en medido.mutacion.conflictos (no es error)."""
    env = ejemplo["envolvente"]
    hacer = lambda vid, sem=None: esquemas(ejemplo["contexto"](vid), ejemplo["poligonos"], env["frente"], ce,  # noqa: E731
                                           LOTE, env["huella_max_m2"], semilla=sem)
    for pisos in ("p1", "p2"):
        base = hacer(f"familia_tipo-{pisos}-min-v1")[0]
        sem = base.semilla
        for nivel in ("opt", "max"):
            s = hacer(f"familia_tipo-{pisos}-{nivel}-v1", sem)[0]
            mut = s.medido["mutacion"]
            assert mut["semilla"] == base.variante
            if not any("desde cero" in c for c in mut["conflictos"]):
                assert s.semilla.tipologia == sem.tipologia and s.semilla.espejar == sem.espejar
                assert s.semilla.ancho >= sem.ancho
                if sem.alto:
                    cubre = __import__("programa_34.m5_distribucion.esquema.tipologias", fromlist=["_cubre"])._cubre
                    assert cubre(list(s.semilla.alto), sem.alto)


def test_escalera_en_la_misma_posicion_y_bloques_alineados(todos):
    for es in todos.values():
        for s in es:
            if 2 in s.bloques:
                assert s.bloque(1, "escalera").rects == s.bloque(2, "escalera").rects
            for bs in s.bloques.values():
                assert sum(len(b.rects) == 2 for b in bs) <= 2   # a lo más una L por piso puntúa; partido descarta


def test_anclas_de_la_cocina(todos, ejemplo):
    """La cocina (o el fusionado que la cubre) queda en el bloque social con el ancla del acceso servicio–social."""
    for vid, es in todos.items():
        s = es[0]
        ancla = [a for a in s.anclas if a["bloque"] == "social"]
        assert ancla and ancla[0]["toca"] == "servicio-social", vid
        assert ancla[0]["recinto"] in s.bloque(1, "social").espacios


def test_determinista_y_rapido(ejemplo, ce, todos):
    env = ejemplo["envolvente"]
    for vid in ("familia_tipo-p1-min-v4", "familia_tipo-p2-min-v3", "familia_tipo-p2-opt-v5"):
        t = time.perf_counter()
        otra = esquemas(ejemplo["contexto"](vid), ejemplo["poligonos"], env["frente"], ce, LOTE, env["huella_max_m2"])
        assert time.perf_counter() - t < 0.1 * 16   # < 0,1 s por tipología enumerada, con holgura para la máquina
        assert [s.a_dict() for s in otra] == [s.a_dict() for s in todos[vid]]


def test_bloque_de_manda_sobre_la_zona(todos, ejemplo):
    """S2: el closet de abrigos va a la entrada; el estudio del piso 1, al bloque flex. El medio baño va bajo la
    escalera U (usuario, 2026-12-23, noche, etapa 1; era la entrada)."""
    for vid, es in todos.items():
        ctx = ejemplo["contexto"](vid)
        s = es[0]
        for b in s.bloques[1]:
            for e in b.espacios:
                tipo = ctx.espacios[e].tipo
                if tipo == "closet_abrigos":
                    assert b.nombre == "entrada"
                if tipo == "medio_bano":
                    assert b.nombre == "escalera"
                if tipo == "estudio":
                    assert b.nombre == "flex"


def test_con_activo_false_el_05_no_cambia(corrida):
    """E2: sin la sección `esquema` el 05 es el mismo byte a byte, salvo el hash de distribucion.yaml en `meta`."""
    almacen, r = corrida
    ruta = ARCHIVOS["distribucion"]
    texto = (RAIZ / ruta).read_text()
    assert "\nesquema:\n  activo: false\n" in texto
    sin = re.sub(r"# Esquema de zonas y ejes.*?\n(?=formas_escalera:)", "", texto, flags=re.S)
    assert "esquema:" not in sin.split("formas_escalera")[0].split("estructura:")[1]
    otro = almacen_ejemplo()
    otro.archivos[ruta] = sin.encode()
    r2 = aplicacion.ejecutar(otro, PROYECTO, GENERADO)
    quitar = lambda b: [x for x in b.decode().splitlines() if "distribucion.yaml, sha256_12" not in x]  # noqa: E731
    assert quitar(otro.archivos[r2.destino]) == quitar(almacen.archivos[r.destino])


def test_validacion_de_la_seccion_esquema():
    catalogo = leer("catalogo")
    d = leer("distribucion")
    assert validar_distribucion(d, "d", catalogo) == []
    malo = copy.deepcopy(d)
    malo["esquema"]["activo"] = "si"
    malo["esquema"]["luz_max_m"] = -1
    malo["esquema"]["bloque_de"]["no_existe"] = "entrada"
    campos = {f.campo for f in validar_distribucion(malo, "d", catalogo)}
    assert {"esquema.activo", "esquema.luz_max_m", "esquema.bloque_de.no_existe"} <= campos


# --- Z2: accesos ---------------------------------------------------------------------------------------------------

from programa_34.m5_distribucion.esquema import datos_accesos  # noqa: E402


@pytest.fixture(scope="module")
def con_accesos(ejemplo, ce):
    env = ejemplo["envolvente"]
    datos = datos_accesos(leer("aberturas"), leer("distribucion")["esquema"])
    return {vid: esquemas(ejemplo["contexto"](vid), ejemplo["poligonos"], env["frente"], ce, LOTE,
                          env["huella_max_m2"], datos) for vid in ejemplo["variantes"]}


def test_z2_todo_acceso_obligatorio_cabe_en_el_mejor_esquema(con_accesos):
    for vid, es in con_accesos.items():
        s = es[0]
        assert s.accesos, vid
        assert s.medido["accesos"]["fallan"] == [], (vid, [(a.id, a.fallas) for a in s.accesos])


def test_z2_accesos_basicos_y_sentidos(con_accesos):
    for vid, es in con_accesos.items():
        ids = {a.id: a for a in es[0].accesos}
        for clave in ("porton", "principal", "garaje_servicio", "servicio_social", "patio"):
            assert clave in ids, (vid, clave)
        assert ids["garaje_servicio"].tipo == "cortafuego"
        assert ids["garaje_servicio"].abre_hacia == "servicio"      # decisión 1: hacia la casa
        assert ids["principal"].abre_hacia == "entrada"
        assert ids["servicio_social"].operacion == "vano"
        assert ids["patio"].operacion == "corrediza"
        if any(p > 1 for p in es[0].bloques):
            assert any(a.id.startswith("escalera_2") for a in es[0].accesos), vid


def test_z2_huecos_sobre_su_borde_y_sin_solapes(con_accesos):
    for vid, es in con_accesos.items():
        for a in es[0].accesos:
            (x0, y0), (x1, y1) = a.tramo
            assert abs(abs(x1 - x0) + abs(y1 - y0) - a.ancho_m) < 1e-6, (vid, a.id)
            assert not any("se pisa" in f for f in a.fallas), (vid, a.id)


def test_z2_ancla_de_la_cocina_lleva_el_paso_cocina_social(con_accesos):
    for vid, es in con_accesos.items():
        social = [a for a in es[0].anclas if a["bloque"] == "social"]
        for a in social:
            assert a["cocina_social"] in ("vano", "abierto"), vid


def test_z2_determinista(ejemplo, ce, con_accesos):
    vid = next(iter(con_accesos))
    env = ejemplo["envolvente"]
    datos = datos_accesos(leer("aberturas"), leer("distribucion")["esquema"])
    otra = esquemas(ejemplo["contexto"](vid), ejemplo["poligonos"], env["frente"], ce, LOTE, env["huella_max_m2"], datos)
    assert [a.a_dict() for a in otra[0].accesos] == [a.a_dict() for a in con_accesos[vid][0].accesos]


# --- casa escalonada (usuario, 2026-12-23) y opción (a) ---------------------------------------------------------

def test_escalonada_garaje_al_frente_antejardin_en_la_entrada_y_privado_al_fondo(con_accesos):
    vistos = 0
    for vid, es in con_accesos.items():
        s = es[0]
        if not s.tipologia.startswith("ala_fondo_escalonada"):
            continue
        vistos += 1
        assert s.envolvente["tipo"] == "escalonada", vid
        hx0, hy0, hx1, hy1 = s.envolvente["huellas_m"][1]
        garaje, entrada = s.bloque(1, "garaje"), s.bloque(1, "entrada")
        assert min(r[1] for r in garaje.rects) == pytest.approx(hy0), vid          # el garaje sale al frente
        ante = s.exteriores["antejardin_entrada"]
        assert min(r[1] for r in entrada.rects) == pytest.approx(ante[3]), vid     # la entrada detrás del escalón
        privado = s.bloque(1, "privado")
        assert [r for r in privado.rects if r[0] == pytest.approx(hx0) and r[2] == pytest.approx(hx1)
                and r[3] == pytest.approx(hy1)], vid                                  # todo el fondo
        sobra = [tuple(s.medido["servicio_sobrante_a_social_m"])] if s.medido.get("servicio_sobrante_a_social_m") else []
        assert len([r for r in s.bloque(1, "social").rects if tuple(r) not in sobra]) == 2, vid   # L sala–comedor–cocina
        #   (más el sobrante del servicio de largo justo, M4-a del 2026-12-24)
        assert all(a["cocina_social"] == "abierto" for a in s.anclas if a["bloque"] == "social"), vid
        patio = [c for c in s.conexiones if c.a == "social" and c.b == "patio"]
        assert patio and patio[0].cumple, vid                                        # por el retiro lateral (E1)
    assert vistos >= 6


def test_opcion_a_privado_dimensionado_con_los_minimos_de_sus_recintos(ejemplo, ce):
    from programa_34.m5_distribucion.esquema.dimensionar import demandas
    for vid in ejemplo["variantes"]:
        ctx = ejemplo["contexto"](vid)
        for (p, n), d in demandas(ctx, ce).items():
            if n != "privado":
                continue
            minimos = sum(max(ctx.espacios[e].area_m2, ce.recinto_min[ctx.espacios[e].tipo][0]
                              * ce.recinto_min[ctx.espacios[e].tipo][1])
                          if ctx.espacios[e].tipo in ce.recinto_min else ctx.espacios[e].area_m2 for e in d.espacios)
            assert d.programa_m2 == pytest.approx(minimos), vid


def test_delgado_cuenta_los_brazos_angostos():
    from programa_34.m5_distribucion.esquema.tipologias import delgado
    assert delgado([(0, 0, 6, 6)], 5) == 0
    assert delgado([(0, 0, 6, 6), (6, 0, 9, 3)], 5) == 9   # brazo de 3 × 3 celdas
    assert delgado([(0, 0, 3, 10)], 5) == 30


# --- Z3: zona privada ---------------------------------------------------------------------------------------------

def _dentro_de(r, rects):
    from programa_34.m5_distribucion.esquema.zona_privada import _dentro
    return _dentro(tuple(r), [tuple(q) for q in rects])


def test_z3_testigo_llenan_su_zona_privada(con_accesos):
    for vid in ("familia_tipo-p1-min-v4", "familia_tipo-p2-min-v3", "familia_tipo-p2-opt-v5"):
        s = con_accesos[vid][0]
        assert s.zonas, vid
        for (p, _), z in s.zonas.items():
            assert z.valida, (vid, p, z.fallas)


def test_z3_recintos_y_pasillo_dentro_del_bloque_sin_solapes(con_accesos):
    from programa_34.m5_distribucion.esquema.zona_privada import _inter
    for vid, es in con_accesos.items():
        for (p, nombre), z in es[0].zonas.items():
            if not z.valida or nombre != "privado":   # las zonas del piso 1 (etapa 1) tienen su propia prueba
                continue
            bloque = es[0].bloque(p, "privado")
            piezas = [tuple(r["rect_m"]) for r in z.recintos] + [tuple(r) for r in z.circulacion]
            for r in piezas:
                assert _dentro_de(r, bloque.rects), (vid, p, r)
            for i, a in enumerate(piezas):
                for b in piezas[i + 1:]:
                    assert not _inter(a, b), (vid, p, a, b)
            ids = {r["id"] for r in z.recintos}
            esperados = set(bloque.espacios)
            if z.medido.get("blancos_a_closet"):   # usuario (2026-12-25): los blancos pasan al closet del dormitorio
                esperados = {e for e in esperados if not e.startswith("closet_blancos")}
            assert ids == esperados, (vid, p)
            con_puerta = {x for pu in z.puertas for x in pu["entre"]}
            empotrados = {i for i in ids if i.startswith("closet_blancos")}   # usuario (2026-12-23): sin puerta
            assert ids - empotrados <= con_puerta, (vid, p, ids - con_puerta)


def test_z3_pasillo_de_ancho_y_circulacion_aprobados(con_accesos):
    dz = datos_accesos(leer("aberturas"), leer("distribucion")["esquema"])["zona_privada"]
    for vid, es in con_accesos.items():
        for (p, nombre), z in es[0].zonas.items():
            if not z.valida or nombre != "privado":
                continue
            for r in z.circulacion:
                lado = min(r[2] - r[0], r[3] - r[1])
                if lado < 0.35:   # astilla del hall de llegada frente a la ranura (usuario, 2026-12-23, noche)
                    continue
                assert lado == pytest.approx(dz["pasillo"], abs=1e-3), (vid, p)
            assert z.medido["pasillo_largo_m"] <= dz["pasillo_max"] + 1e-6
            assert z.medido["circulacion_pct"] <= dz["circ_max_pct"] + 1e-6


def test_z3_mayoria_de_zonas_validas(con_accesos):
    zonas = [z for es in con_accesos.values() for z in es[0].zonas.values()]
    assert sum(z.valida for z in zonas) >= 25, sum(z.valida for z in zonas)


def test_privado_alto_sin_inflar(con_accesos):
    """E5 (referencias): con bandas extendidas y la suite en fila, el privado alto de la v1 de 2 pisos se llena sin
    agregar filas: queda a menos de +30 % de su objetivo (antes +64 % a +92 %) y su zona privada es válida."""
    for nivel in ("min", "opt", "max"):
        s = con_accesos[f"familia_tipo-p2-{nivel}-v1"][0]
        pr = s.bloque(2, "privado")
        assert pr.area_m2 <= 1.3 * pr.area_objetivo_m2, (nivel, pr.area_m2, pr.area_objetivo_m2)
        assert not s.zonas[(2, "privado")].fallas, nivel


def test_suite_en_cadena_dormitorio_vestier_bano(con_accesos):
    """Usuario (2026-12-23): el vestier abre al dormitorio principal y el baño principal al vestier."""
    vistas = 0
    for es in con_accesos.values():
        for z in es[0].zonas.values():
            if not z.valida:
                continue
            tipo = {rc["id"]: rc["id"].rsplit("_", 1)[0] for rc in z.recintos}
            for p in z.puertas:
                a, b = p["entre"]
                if tipo.get(a) == "vestier":
                    assert tipo.get(b) == "dorm_principal", p
                    vistas += 1
                if tipo.get(a) == "bano_principal" and "vestier" in tipo.values():
                    assert tipo.get(b) == "vestier", p
    assert vistas


def test_puertas_batientes_contra_el_muro(con_accesos):
    """Usuario (2026-12-23): toda batiente lleva su bisagra en una jamba, a no más de un marco exterior de la punta
    del borde (la hoja abre contra el muro de la esquina, no en el medio)."""
    for es in con_accesos.values():
        s = es[0]
        bordes = {(c.piso, frozenset((c.a, c.b))): c.borde for c in s.conexiones if c.borde is not None}
        for a in s.accesos:
            if a.operacion != "batiente" or a.tramo is None or a.fallas:
                continue
            if a.tipo == "cortafuego":   # etapa 1 (usuario, 2026-12-23, noche): al centro del muro, parte el servicio
                continue
            assert a.bisagra in (a.tramo[0], a.tramo[1]), a.id
            borde = bordes.get((a.piso, frozenset(a.entre)))
            if borde:
                d = min(abs(a.bisagra[0] - q[0]) + abs(a.bisagra[1] - q[1]) for q in borde)
                assert d <= 0.31, (a.id, d)


def test_cocina_abierta_a_lo_social(con_accesos):
    """Usuario (2026-12-23): cocina y social en planta abierta mientras se pueda (dato `cocina_abierta`)."""
    for es in con_accesos.values():
        for a in es[0].anclas:
            if a.get("bloque") == "social" and "cocina_social" in a:
                assert a["cocina_social"] == "abierto"


def test_puerta_principal_abre_del_lado_del_garaje(con_accesos):
    """Usuario (2026-12-23): la hoja de la puerta de entrada abre contra el muro del lado del garaje."""
    for vid, es in con_accesos.items():
        acc = {a.id: a for a in es[0].accesos}
        pr, po = acc.get("principal"), acc.get("porton")
        if not pr or not po or pr.fallas:
            continue
        cx = (po.tramo[0][0] + po.tramo[1][0]) / 2
        otra = pr.tramo[0] if pr.bisagra == pr.tramo[1] else pr.tramo[1]
        assert abs(pr.bisagra[0] - cx) <= abs(otra[0] - cx), vid


def test_bisagras_de_z3_en_una_esquina_del_recinto(con_accesos):
    """Usuario (2026-12-23): la hoja apoya contra un muro del recinto: la bisagra queda a un marco de su esquina."""
    for vid, es in con_accesos.items():
        for z in es[0].zonas.values():
            rect = {rc["id"]: rc["rect_m"] for rc in z.recintos}
            for p in z.puertas:
                if p.get("por_choque"):   # dejó la esquina para no abatir sobre otra puerta (usuario, 2026-12-23)
                    continue
                r = rect[p["abre_hacia"]]
                (x0, y0), (x1, y1) = p["tramo"]
                bx, by = p["bisagra"]
                lados = (r[0], r[2]) if abs(y0 - y1) < 1e-6 else (r[1], r[3])
                v = bx if abs(y0 - y1) < 1e-6 else by
                assert min(abs(v - l) for l in lados) <= 0.11 + 1e-6, (vid, p)


def test_escalera_en_u_en_el_esquema():
    """Usuario (2026-12-23, tarde): la escalera recta entre los dos pisos no tiene sentido; vuelve la U (cuadrada)."""
    import yaml
    from pathlib import Path
    d = yaml.safe_load(Path("datos/perfiles/california/distribucion.yaml").read_text())
    assert d["espacios"]["escalera"]["formas"][0] == "u"


def test_closet_blancos_empotrado_sin_puerta(con_accesos):
    """Usuario (2026-12-23): el closet de blancos es un empotrado en el muro del pasillo, sin puerta de recinto."""
    for vid, es in con_accesos.items():
        for z in es[0].zonas.values():
            assert not any("closet_blancos" in e for p in z.puertas for e in p["entre"]), vid


def test_ninguna_hoja_abate_sobre_otra_puerta(con_accesos):
    """Usuario (2026-12-23): ninguna puerta de la zona privada abate sobre otra."""
    for vid, es in con_accesos.items():
        for z in es[0].zonas.values():
            if not z.fallas and z.bloque == "privado":
                assert z.medido["puertas_que_chocan"] == 0, vid


# --- etapa 1 de las correcciones de la planta mínima (usuario, 2026-12-23, noche) ---------------------------------

def test_servicio_sin_circulacion_cruzada(con_accesos):
    """Usuario (2026-12-24, S-A): la cortafuego en la punta del lado de la casa y el vano a la cocina enfrente
    (recorrido recto, ≥ 0,9 m en común); la lavandería en el otro extremo, contra el muro exterior, y su puerta fuera
    del paso cortafuego–vano."""
    vistos = 0
    for vid, es in con_accesos.items():
        s = es[0]
        z = s.zonas.get((1, "servicio"))
        if z is None:
            continue
        vistos += 1
        acc = {a.id: a for a in s.accesos}
        cf, va = acc["garaje_servicio"], acc["servicio_social"]
        cx = sorted((cf.tramo[0][0], cf.tramo[1][0]))
        vx = sorted((va.tramo[0][0], va.tramo[1][0]))
        zs = s.zonas.get((1, "social"))
        if zs is not None and zs.medido.get("vano_corrido_m"):
            # usuario (2026-12-25, propuesta 1 del crítico): el vano se corre dentro de la cocina y el mudroom se
            # alarga hasta él; las dos puertas quedan sobre el mudroom
            mud = next(r["rect_m"] for r in z.recintos if r["id"].startswith("mudroom"))
            assert all(mud[0] - 1e-6 <= x <= mud[2] + 1e-6 for x in cx + vx), (vid, mud, cx, vx)
        else:
            assert min(cx[1], vx[1]) - max(cx[0], vx[0]) >= 0.9 - 1e-6 or \
                min(cx[1], vx[1]) - max(cx[0], vx[0]) >= (cx[1] - cx[0]) - 1e-6, vid
        serv = s.bloque(1, "servicio").rects[0]
        lav = [r["rect_m"] for r in z.recintos if r["id"].startswith("lavanderia")]
        borde_ext = serv[2] if abs(cx[0] - serv[0]) < abs(serv[2] - cx[1]) else serv[0]
        assert any(abs(r[2] - borde_ext) < 1e-6 or abs(r[0] - borde_ext) < 1e-6 for r in lav), vid
        paso = (min(cx[0], vx[0]), serv[1], max(cx[1], vx[1]), serv[3])
        for pu in z.puertas:
            (px0, py0), (px1, py1) = pu["tramo"]
            assert not (paso[0] + 1e-6 < (px0 + px1) / 2 < paso[2] - 1e-6), (vid, pu)
        assert not z.fallas, (vid, z.fallas)
    assert vistos


def test_servicio_de_largo_justo_con_guardado(con_accesos):
    """Usuario (2026-12-24, S2, S5, M2, M4-a): el servicio no ocupa de más la franja del garaje (a lo más una celda
    sobre mudroom + lavandería); el sobrante pasa a lo social; el mudroom lleva lockers (y escobas si caben) contra el
    muro del garaje, sin pisar la hoja de la cortafuego ni el paso al vano."""
    vistos = 0
    for vid, es in con_accesos.items():
        s = es[0]
        z = s.zonas.get((1, "servicio"))
        if z is None or not z.medido.get("guardado"):
            continue
        vistos += 1
        serv = s.bloque(1, "servicio").rects[0]
        gar = s.bloque(1, "garaje").rects[0]
        largo = serv[2] - serv[0]
        if s.medido.get("servicio_sobrante_a_social_m"):
            assert tuple(s.medido["servicio_sobrante_a_social_m"]) in [tuple(r) for r in s.bloque(1, "social").rects]
            assert largo <= gar[2] - gar[0] - 0.6 + 1e-6, vid
            assert largo == pytest.approx(round(largo / 0.6) * 0.6, abs=0.01), vid
        cf = next(a for a in s.accesos if a.id == "garaje_servicio")
        hoja = cf.zona_libre
        for gu in z.medido["guardado"]:
            r = gu["rect_m"]
            assert abs(r[1] - gar[3]) < 1e-6 or abs(r[3] - gar[1]) < 1e-6, (vid, gu)   # contra el muro del garaje
            assert not (min(r[2], hoja[2]) - max(r[0], hoja[0]) > 1e-6 and min(r[3], hoja[3]) - max(r[1], hoja[1]) > 1e-6), (vid, gu)
        assert any(g["tipo"] == "lockers" for g in z.medido["guardado"]), vid
    assert vistos


def test_cuarto_de_maquinas_en_el_rincon_del_garaje(con_accesos):
    """M5 (usuario, 2026-12-24): el cuarto de máquinas va en el garaje (no suma área), en el rincón del fondo contra el
    servicio y del lado de la lavandería; elevado por CPC 507.13."""
    vistos = 0
    for vid, es in con_accesos.items():
        s = es[0]
        z = s.zonas.get((1, "garaje"))
        if z is None:
            continue
        vistos += 1
        gar = s.bloque(1, "garaje").rects[0]
        cm = z.recintos[0]["rect_m"]
        assert _dentro_de(tuple(cm), [gar]), vid
        assert abs(cm[3] - gar[3]) < 1e-6, vid
        assert z.medido["parcial"] and z.medido["elevado_m"] == pytest.approx(0.46)
        assert not any(r["id"].startswith("cuarto_maquinas") for zz in s.zonas.values() if zz.bloque == "servicio"
                       for r in zz.recintos), vid
    assert vistos


def test_alternativa_sin_mudroom(ejemplo, ce):
    """M6 (usuario, 2026-12-24): sin mudroom la cortafuego entra del garaje al vestíbulo, la lavandería ocupa el
    servicio con su puerta a la cocina y los lockers van en el vestíbulo junto al garaje."""
    import dataclasses
    env = ejemplo["envolvente"]
    datos = datos_accesos(leer("aberturas"), leer("distribucion")["esquema"])
    s = esquemas(ejemplo["contexto"]("familia_tipo-p2-min-v1"), ejemplo["poligonos"], env["frente"],
                 dataclasses.replace(ce, sin_mudroom=True), LOTE, env["huella_max_m2"], datos)[0]
    assert s.valido and not s.medido["accesos"]["fallan"]
    acc = {a.id: a for a in s.accesos}
    assert acc["garaje_entrada"].entre == ("garaje", "entrada") and acc["garaje_entrada"].tipo == "cortafuego"
    assert acc["servicio_social"].operacion == "batiente"
    z = s.zonas[(1, "servicio")]
    assert [r["id"].rsplit("_", 1)[0] for r in z.recintos] == ["lavanderia"]
    lock = z.medido["guardado"]
    assert lock and _dentro_de(tuple(lock[0]["rect_m"]), s.bloque(1, "entrada").rects)


def test_medio_bano_bajo_la_escalera_con_aviso_de_altura(con_accesos):
    """El medio baño va bajo la U, en la mitad del pie que no es el arranque; la altura libre que no llega es aviso."""
    vistos = 0
    for vid, es in con_accesos.items():
        s = es[0]
        z = s.zonas.get((1, "escalera"))
        if z is None:
            continue
        vistos += 1
        esc = s.bloque(1, "escalera").rects[0]
        mb = z.recintos[0]["rect_m"]
        assert _dentro_de(tuple(mb), [esc]), vid
        assert mb[2] - mb[0] == pytest.approx((esc[2] - esc[0]) / 2, abs=0.01), vid
        arranque = next(a for a in s.accesos if a.id == "escalera_1")
        assert arranque.entre[1] == "entrada", vid
        (ax0, _), (ax1, _) = arranque.tramo
        assert not (mb[0] < (ax0 + ax1) / 2 < mb[2]), vid   # el arranque no cae sobre el medio baño
        alt = z.medido["altura_libre"]
        assert alt["largo_con_minimo_m"] <= alt["fondo_m"]
        assert not z.fallas and (z.medido.get("avisos") or alt["largo_con_minimo_m"] >= alt["fondo_m"]), vid
    assert vistos


def test_entrada_en_l_y_abierta_a_la_cocina(con_accesos):
    """La U se sube desde la entrada: el vestíbulo gira detrás de la escalera (pie) y queda abierto a la cocina."""
    vistos = 0
    for vid, es in con_accesos.items():
        s = es[0]
        ent = s.bloque(1, "entrada")
        esc = s.bloque(1, "escalera")
        if ent is None or esc is None or len(ent.rects) < 2:
            continue
        vistos += 1
        pie = ent.rects[-1]
        assert pie[1] == pytest.approx(esc.rects[0][3]) and pie[0] <= esc.rects[0][0] + 1e-6, vid
        es_ = next(a for a in s.accesos if a.id == "entrada_social")
        assert es_.tipo == "abierto", vid
    assert vistos


# --- etapa 4, paquete 1 (usuario, 2026-12-24) ------------------------------------------------------------------------

def _cadena_p2(ejemplo, ce):
    """min, opt y max de la v1 de 2 pisos como los dibuja la herramienta: el opt y el max mutan desde el min."""
    env = ejemplo["envolvente"]
    datos = datos_accesos(leer("aberturas"), leer("distribucion")["esquema"])
    hacer = lambda vid, sem=None: esquemas(ejemplo["contexto"](vid), ejemplo["poligonos"], env["frente"], ce,  # noqa: E731
                                           LOTE, env["huella_max_m2"], datos, semilla=sem)
    smin = hacer("familia_tipo-p2-min-v1")[0]
    return {"min": smin, "opt": hacer("familia_tipo-p2-opt-v1", smin.semilla)[0],
            "max": hacer("familia_tipo-p2-max-v1", smin.semilla)[0]}


@pytest.fixture(scope="module")
def cadena_p2(ejemplo, ce):
    return _cadena_p2(ejemplo, ce)


def test_b1_muro_trasero_de_los_dos_pisos_alineado(cadena_p2, ce):
    """1a revertida (usuario, 2026-12-25): en el min el fondo de los dos pisos coincide y la banda social del fondo
    tiene al menos 3,6 m (sala, comedor y cocina como en las referencias), no la franja de 2,4."""
    assert not ce.social_fondo_l_min_m
    s = cadena_p2["min"]
    h1, h2 = s.envolvente["huellas_m"][1], s.envolvente["huellas_m"][2]
    assert h1[3] == pytest.approx(h2[3])
    banda = [r for r in s.bloque(1, "social").rects if r[3] == pytest.approx(h1[3]) and r[2] - r[0] > 6]
    assert banda and banda[0][3] - banda[0][1] >= 3.6 - 1e-6
    assert not s.zonas[(2, "privado")].fallas


def test_social_p1_sala_cocina_comedor_y_hueco(cadena_p2):
    """Usuario (2026-12-25): la sala detrás de la franja en L (el eje de la puerta remata en ella), la cocina con todo
    el vano del mudroom dentro, el comedor en la columna del garaje y la despensa en nicho de 0,6 dentro de la cocina,
    contra el muro del servicio. En el max, la sala familiar detrás de la cocina y el comedor detrás de la sala."""
    for nivel, s in cadena_p2.items():
        z = s.zonas[(1, "social")]
        assert z.medido.get("abierta") and z.medido.get("eje_entrada_en_sala"), nivel
        rec = {rc["id"]: tuple(rc["rect_m"]) for rc in z.recintos if not rc.get("anexo")}
        coc = next(v for k, v in rec.items() if k.startswith("cocina"))
        vano = next(a for a in s.accesos if a.id == "servicio_social")
        xs = sorted((vano.tramo[0][0], vano.tramo[1][0]))
        assert coc[0] - 1e-6 <= xs[0] and xs[1] <= coc[2] + 1e-6, nivel
        assert vano.ancho_m >= 0.9 - 1e-6, nivel
        assert any(k.startswith("comedor") for k in rec), nivel
        desp = [v for k, v in rec.items() if k.startswith("despensa")]
        assert desp, nivel
        d = desp[0]
        assert d[3] - d[1] == pytest.approx(0.6) and coc[0] - 1e-6 <= d[0] and d[2] <= coc[2] + 1e-6, nivel
        assert d[1] == pytest.approx(coc[1]), nivel   # pegada al muro del servicio
        assert d[2] <= xs[0] + 1e-6 or d[0] >= xs[1] - 1e-6, nivel   # no tapa el vano
    smax = cadena_p2["max"]
    h2 = smax.envolvente["huellas_m"][2][3]
    rec = {rc["id"]: tuple(rc["rect_m"]) for rc in smax.zonas[(1, "social")].recintos if not rc.get("anexo")}
    coc = next(v for k, v in rec.items() if k.startswith("cocina"))
    sala = next(v for k, v in rec.items() if k.startswith("sala_") and "familiar" not in k)
    fam, com = rec["sala_familiar_1"], rec["comedor_1"]
    assert fam[1] == pytest.approx(h2) and com[1] == pytest.approx(h2)
    assert fam[0] == pytest.approx(coc[0]) and com[0] == pytest.approx(sala[0])


def test_closet_de_abrigos_junto_a_la_puerta(cadena_p2):
    """Usuario (2026-12-25): closet de abrigos de 0,6 de fondo contra el muro del garaje, con paso libre ≥ 1,2. En el
    max la columna de la entrada admite además un estudio cerrado junto a la vía."""
    for nivel, s in cadena_p2.items():
        z = s.zonas.get((1, "entrada"))
        assert z is not None and z.recintos, nivel
        r = next(rc["rect_m"] for rc in z.recintos if rc["id"].startswith("closet"))
        assert min(r[2] - r[0], r[3] - r[1]) == pytest.approx(0.6) and z.medido["paso_libre_m"] >= 1.2 - 1e-6
    est = [rc["rect_m"] for rc in cadena_p2["max"].zonas[(1, "entrada")].recintos if rc["id"].startswith("estudio")]
    assert est and min(est[0][2] - est[0][0], est[0][3] - est[0][1]) >= 2.13 - 1e-6


def test_ejes_a_30_cm_se_unen(cadena_p2, ce):
    """Usuario (2026-12-25): entre pisos y en el mismo piso, dos muros paralelos de recintos a ≤ 0,30 m quedan en un
    eje (salvo los avisados porque un recinto bajaría de su mínimo); el pasillo del alto mide 1,20 y el muro de la
    suite cae sobre y 11,17 (la línea del piso 1)."""
    from programa_34.m5_distribucion.esquema.unir_ejes import _fijas, _lineas, _rects_zona
    for nivel, s in cadena_p2.items():
        z = s.zonas[(2, "privado")]
        avisados = {(a["dir"], a["de_m"]) for a in s.medido["ejes_unidos"]["sin_unir"]}
        fijas = _fijas(s)
        alto = _lineas(_rects_zona(z))
        todas = list(fijas) + list(alto)
        for (d, p) in alto:
            if (d, p) in avisados:
                continue
            assert not any(d2 == d and 1e-3 < abs(p - q) <= 0.30 + 1e-6 for d2, q in todas), (nivel, d, p)
        suite = next(rc["rect_m"] for rc in z.recintos if rc["id"] == "dorm_principal_1" and not rc.get("anexo"))
        assert any(abs(suite[i] - 11.17) < 1e-3 for i in (1, 3)), nivel


def test_closets_en_los_dormitorios_y_sin_blancos(cadena_p2):
    """Usuario (2026-12-25): cada dormitorio lleva su closet (barra de 0,60, como el vestier) y el nicho de blancos se
    sustituye por el closet del dormitorio."""
    for nivel, s in cadena_p2.items():
        z = s.zonas[(2, "privado")]
        dorms = {rc["id"] for rc in z.recintos if rc["id"].startswith("dorm_") and "principal" not in rc["id"]}
        con = {g["de"] for g in z.medido["guardado"] if g.get("de")}
        assert dorms and dorms <= con, (nivel, dorms, con)
        assert not any(rc["id"].startswith("closet_blancos") for rc in z.recintos), nivel
        for g in z.medido["guardado"]:
            if g.get("de"):
                r = g["rect_m"]
                assert min(r[2] - r[0], r[3] - r[1]) == pytest.approx(0.6) and max(r[2] - r[0], r[3] - r[1]) >= 1.2


def test_closet_en_nicho_del_dormitorio_junto_a_la_escalera(cadena_p2):
    """Usuario (2026-12-25): el closet del dormitorio junto a la escalera ocupa todo el muro de la puerta menos 0,20
    antes de ella (el interruptor) y queda en nicho, con su muro dibujado del lado de la puerta."""
    for nivel, s in cadena_p2.items():
        z = s.zonas[(2, "privado")]
        nichos = [g for g in z.medido["guardado"] if g.get("nicho")]
        assert nichos, nivel
        for g in nichos:
            r = g["rect_m"]
            partes = [rc["rect_m"] for rc in z.recintos if rc["id"] == g["de"]]   # con el anexo de los blancos
            dorm = (min(q[0] for q in partes), 0, max(q[2] for q in partes), 0)
            puerta = next(p for p in z.puertas if g["de"] in p["entre"])
            px = sorted((puerta["tramo"][0][0], puerta["tramo"][1][0]))
            assert r[0] == pytest.approx(dorm[0]) or r[2] == pytest.approx(dorm[2]), nivel
            assert (r[2] == pytest.approx(px[0] - 0.20)) or (r[0] == pytest.approx(px[1] + 0.20)), (nivel, r, px)
            m = g["muro_nicho_m"]
            assert m[0][0] == pytest.approx(m[1][0]) and m[0][0] in (pytest.approx(r[0]), pytest.approx(r[2]))


def test_muro_alto_sin_apoyo_descarta(con_accesos, cadena_p2, ce):
    """1b, A1 y machón (usuario, 2026-12-24): ningún esquema válido deja el envolvente del alto sin apoyo; cada tramo
    sin muro debajo es el dintel del garaje (hasta 6,6 m) o una viga con tramos de hasta 6,6 m entre apoyos."""
    assert ce.muro_alto_descarte
    for es in list(con_accesos.values()) + [[s] for s in cadena_p2.values()]:
        for s in es:
            if s.valido:
                assert not s.medido["muro_alto_sin_apoyo"], (s.variante, s.tipologia)
            for v in s.medido["vigas_declaradas"]:
                assert v["tipo"] in ("dintel_garaje", "viga"), v
                if v["tipo"] == "dintel_garaje":
                    assert v["largo_m"] <= ce.viga_max_m + 1e-6, v
                else:
                    assert v["tramo_max_m"] <= ce.viga_max_m + 1e-6, v
            for m in s.medido["machones_p1"]:
                assert m["largo_m"] <= ce.machon_max_m + 1e-6, m


def test_max_crece_en_ancho_con_el_garaje_fijo(cadena_p2):
    """1c: el max sale con la tipología del min al ancho útil (12,6 m), con el mismo garaje y sin conflictos (la
    escalera se corre solo por el ensanche)."""
    smin, smax = cadena_p2["min"], cadena_p2["max"]
    assert smax.valido and smax.medido["mutacion"]["conflictos"] == []
    assert smax.semilla.tipologia == smin.semilla.tipologia
    assert smax.semilla.ancho * 0.6 == pytest.approx(12.6)
    assert smax.bloque(1, "garaje").rects == smin.bloque(1, "garaje").rects


def test_areas_crecen_de_min_a_opt_y_max(cadena_p2):
    """1d: ningún bloque del opt ni del max queda menor que en el min (sin contar garaje y escalera)."""
    smin = cadena_p2["min"]
    for nivel in ("opt", "max"):
        s = cadena_p2[nivel]
        assert not any("del min" in c for c in s.medido["mutacion"]["conflictos"]), nivel
        for p, bs in smin.bloques.items():
            for b in bs:
                otro = s.bloque(p, b.nombre)
                if otro is not None and b.nombre not in ("garaje", "escalera"):
                    assert otro.area_m2 >= b.area_m2 - 0.05, (nivel, p, b.nombre)


def test_apoyos_del_alto_con_machon_y_viga(cadena_p2, ce):
    """A3 y machón (usuario, 2026-12-24; 2026-12-25: un piso ≥ 3,0 y el alto del max en 15,97): el fondo del alto del
    max va sobre una viga apoyada en un machón (el muro garaje–entrada prolongado, sin muro que corte el social) con
    la parte de un piso detrás de al menos `un_piso_fondo_min_m`; el borde de la ranura del min es una viga sin muro
    nuevo, de tramo ≤ viga_max_m."""
    smax = cadena_p2["max"]
    fondo1, fondo2 = smax.envolvente["huellas_m"][1][3], smax.envolvente["huellas_m"][2][3]
    assert fondo1 - fondo2 >= ce.un_piso_fondo_min_m - 1e-6
    atras = [v for v in smax.medido["vigas_declaradas"] if v["tipo"] == "viga" and v["dir"] == "y"]
    assert atras and atras[0]["pos_m"] == pytest.approx(fondo2)
    assert len(atras[0]["apoyos_m"]) >= 3 and atras[0]["tramo_max_m"] <= ce.viga_max_m + 1e-6
    mach = smax.medido["machones_p1"]
    assert mach and all(m["dir"] == "x" and m["hasta_m"] == pytest.approx(fondo2) for m in mach)
    assert any(m["pos_m"] == pytest.approx(x) for m in mach for x in atras[0]["apoyos_m"])
    smin = cadena_p2["min"]
    assert smin.medido["ranura"]["uso"] == "techo" and smin.medido["machones_p1"] == []
    vmin = [v for v in smin.medido["vigas_declaradas"] if v["tipo"] == "viga"]
    assert vmin and all(v["tramo_max_m"] <= ce.viga_max_m + 1e-6 for v in vmin)
    assert fondo2 == pytest.approx(cadena_p2["min"].envolvente["huellas_m"][2][3])   # el max alinea en el min


def test_suite_v10_vestier_por_closets(cadena_p2):
    """V10 (usuario, 2026-12-24): el vestier mide 2,2 (dos closets) o 1,6 (uno) a lo hondo de la columna; el baño
    principal se queda con el resto."""
    for nivel, s in cadena_p2.items():
        su = s.zonas[(2, "privado")].medido["suite"]
        assert su["vestier_m"] in (1.6, 2.2), (nivel, su)


def test_porches_delantero_y_trasero(cadena_p2, ce):
    """Usuario (2026-12-25, refs. 46×52, Scottsdale, Bristol): porche delantero en el escalón junto al garaje (fondo
    1,8–2,4, ≥ 3,5 m²) y trasero delante de la sala con la puerta al patio (≥ mínimo del nivel, ≤ 31 m²), los dos
    con techo propio, postes a ≤ 3,6 y dentro del polígono edificable; el área crece de min a max."""
    areas = {}
    for nivel, s in cadena_p2.items():
        ps = {p["tipo"]: p for p in s.medido["porches"]}
        assert set(ps) == {"delantero", "trasero"} and not s.medido.get("porches_avisos"), nivel
        d, t = ps["delantero"], ps["trasero"]
        assert 1.8 - 1e-6 <= d["fondo_m"] <= 2.4 + 1e-6 and d["area_m2"] >= 3.5
        assert d["rect_m"][3] == pytest.approx(s.bloque(1, "entrada").rects[0][1])
        sala = next(rc["rect_m"] for rc in s.zonas[(1, "social")].recintos
                    if rc["id"].startswith(("sala", "sala_familiar")) and rc["rect_m"][3] == pytest.approx(t["rect_m"][1]))
        assert sala and 7.0 <= t["area_m2"] <= 31.0
        for p in (d, t):
            xs = sorted(x for x, _ in p["postes_m"])
            assert all(b - a <= 3.6 + 1e-6 for a, b in zip(xs, xs[1:]))
        areas[nivel] = t["area_m2"]
    assert areas["min"] <= areas["opt"] <= areas["max"]
