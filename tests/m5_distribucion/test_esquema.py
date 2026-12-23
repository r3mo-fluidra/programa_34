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
    """S2: closet de abrigos y medio baño van a la entrada; el estudio del piso 1, al bloque flex."""
    for vid, es in todos.items():
        ctx = ejemplo["contexto"](vid)
        s = es[0]
        for b in s.bloques[1]:
            for e in b.espacios:
                tipo = ctx.espacios[e].tipo
                if tipo in ("closet_abrigos", "medio_bano"):
                    assert b.nombre == "entrada"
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
        assert len(s.bloque(1, "social").rects) == 2, vid                            # L sala–comedor–cocina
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
        for (p, _), z in es[0].zonas.items():
            if not z.valida:
                continue
            bloque = es[0].bloque(p, "privado")
            piezas = [tuple(r["rect_m"]) for r in z.recintos] + [tuple(r) for r in z.circulacion]
            for r in piezas:
                assert _dentro_de(r, bloque.rects), (vid, p, r)
            for i, a in enumerate(piezas):
                for b in piezas[i + 1:]:
                    assert not _inter(a, b), (vid, p, a, b)
            ids = {r["id"] for r in z.recintos}
            assert ids == set(bloque.espacios), (vid, p)
            con_puerta = {x for pu in z.puertas for x in pu["entre"]}
            empotrados = {i for i in ids if i.startswith("closet_blancos")}   # usuario (2026-12-23): sin puerta
            assert ids - empotrados <= con_puerta, (vid, p, ids - con_puerta)


def test_z3_pasillo_de_ancho_y_circulacion_aprobados(con_accesos):
    dz = datos_accesos(leer("aberturas"), leer("distribucion")["esquema"])["zona_privada"]
    for vid, es in con_accesos.items():
        for (p, _), z in es[0].zonas.items():
            if not z.valida:
                continue
            for r in z.circulacion:
                assert min(r[2] - r[0], r[3] - r[1]) == pytest.approx(dz["pasillo"], abs=1e-3), (vid, p)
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
            if not z.fallas:
                assert z.medido["puertas_que_chocan"] == 0, vid
