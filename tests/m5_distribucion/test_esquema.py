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


def test_sin_habitable_sobre_el_garaje_si_hay_otra(todos):
    """E4: en el ejemplo siempre hay una tipología que no construye sobre el garaje."""
    for vid, es in todos.items():
        assert not es[0].medido["penalizaciones"]["sobre_garaje"], vid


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
            assert ids <= con_puerta, (vid, p, ids - con_puerta)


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
