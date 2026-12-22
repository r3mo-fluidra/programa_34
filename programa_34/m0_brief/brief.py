"""Núcleo del módulo 0: de lo que dijo el usuario a una lista de vectores numéricos (`brief@3`).

Sin reglas de arquitectura, sin I/O y sin reloj. Pasos (spec del workflow, módulo 0):
1. validar la entrada (tipos y rangos son error; campos desconocidos, advertencia);
2. normalizar a números (booleanos a 0/1; `miembros` se resume en conteos);
3. completar los faltantes en el orden usuario > inferido > arquetipo, con el origen de cada campo;
4. modo `catalogo`: un brief por arquetipo;
5. copiar `forzar`, `excluir` y `tope_construida_m2`;
6. dejar las contradicciones en `advertencias`.
"""
from __future__ import annotations

import math

from programa_34.comun import esquemas
from programa_34.comun.errores import Colector, ErrorValidacion
from programa_34.comun.meta import construir_meta
from programa_34.comun.perfil import PATRON_PERFIL
from programa_34.comun.validacion import agregar, en, es_entero, es_numero, es_texto, textos, validar_esquema

MODOS = ("default", "dado", "catalogo")
CLAVES_BRIEF = {"id", "campos", "miembros", "forzar", "excluir", "tope_construida_m2"}
CLAVES_MIEMBRO = {"edad", "movilidad_reducida", "teletrabajo"}


# --- validación de los datos ---------------------------------------------------------------------------------

def validar_esquema_brief(d, archivo: str) -> list:
    c = Colector(archivo)
    validar_esquema(c, d, esquemas.ESQUEMA_BRIEF)
    campos = d.get("campos") if isinstance(d, dict) else None
    if not isinstance(campos, dict) or not campos:
        c.falla("campos", "mapa {campo: {tipo, min, max}}", campos)
    else:
        for k, v in campos.items():
            ok = (isinstance(v, dict) and v.get("tipo") in ("entero", "binario")
                  and es_entero(v.get("min")) and es_entero(v.get("max")) and v["min"] <= v["max"])
            if not ok:
                c.falla(f"campos.{k}", "{tipo: entero|binario, min, max} enteros con min <= max", v)
    m = d.get("miembros") if isinstance(d, dict) else None
    if not (isinstance(m, dict) and es_entero(m.get("edad_adulto")) and es_entero(m.get("edad_mayor"))
            and 0 < m["edad_adulto"] < m["edad_mayor"]):
        c.falla("miembros", "{edad_adulto, edad_mayor} enteros con 0 < edad_adulto < edad_mayor", m)
    return c.fallas


def validar_arquetipos(d, archivo: str, campos: dict, perfil: str) -> list:
    c = Colector(archivo)
    validar_esquema(c, d, esquemas.ARQUETIPOS)
    if not isinstance(d, dict):
        return c.fallas
    if d.get("perfil") != perfil:
        c.falla("perfil", f"'{perfil}' (el perfil de la entrada)", d.get("perfil"))
    arq = d.get("arquetipos")
    if not isinstance(arq, dict) or not arq:
        c.falla("arquetipos", "mapa no vacío {id: {campos}}", arq)
        return c.fallas
    for aid in arq:
        if not es_texto(aid):
            c.falla("arquetipos", "ids de texto", aid)
    if not en(d.get("por_defecto"), arq):
        c.falla("por_defecto", f"un id de arquetipos ({', '.join(map(str, arq))})", d.get("por_defecto"))
    for aid, a in arq.items():
        valores = a.get("campos") if isinstance(a, dict) else None
        if not isinstance(valores, dict):
            c.falla(f"arquetipos.{aid}.campos", "mapa con todos los campos del esquema", valores)
            continue
        for k, regla in campos.items():
            if k not in valores:
                c.falla(f"arquetipos.{aid}.campos.{k}", "presente (el arquetipo completa todos los campos)")
            elif _numero_valido(valores[k], regla) is None:
                c.falla(f"arquetipos.{aid}.campos.{k}", _esperado(regla), valores[k])
    return c.fallas


def _esperado(regla: dict) -> str:
    return f"{regla['tipo']} entre {regla['min']} y {regla['max']}"


def _numero_valido(v, regla: dict):
    """El valor como entero si cumple tipo y rango; si no, None. true/false solo vale en los campos binarios."""
    if isinstance(v, bool):
        if regla["tipo"] != "binario":
            return None
        v = int(v)
    elif not es_entero(v):
        return None
    return v if regla["min"] <= v <= regla["max"] else None


def validar_entrada(d, archivo: str, campos: dict, edades: dict | None = None) -> list:
    """Errores de la entrada del usuario (los campos desconocidos no son error: van como advertencia).

    Con `edades` (el bloque `miembros` del esquema) también se revisa el rango de los conteos inferidos.
    """
    c = Colector(archivo)
    if not isinstance(d, dict):
        c.falla("(raíz)", "un mapa YAML")
        return c.fallas
    validar_esquema(c, d, esquemas.ENTRADA_BRIEF)
    if not (isinstance(d.get("perfil"), str) and PATRON_PERFIL.fullmatch(d["perfil"])):
        c.falla("perfil", "el nombre de una carpeta de datos/perfiles/ ([a-z0-9_-]+)", d.get("perfil"))
    if d.get("modo") not in MODOS:
        c.falla("modo", " | ".join(MODOS), d.get("modo"))
    briefs = d.get("briefs", [])
    if briefs is None:
        briefs = []
    if not isinstance(briefs, list):
        c.falla("briefs", "lista de briefs (puede ser vacía)", briefs)
        return c.fallas
    if d.get("modo") == "catalogo" and briefs:
        c.falla("briefs", "lista vacía en modo catalogo (sale un brief por arquetipo)", len(briefs))
    if d.get("modo") == "dado" and not briefs:
        c.falla("briefs", "al menos un brief en modo dado (no hay arquetipo que complete)")
    ids = set()
    for i, b in enumerate(briefs):
        r = f"briefs[{i}]"
        if not isinstance(b, dict):
            c.falla(r, "un mapa", b)
            continue
        if not es_texto(b.get("id")):
            c.falla(f"{r}.id", "texto", b.get("id"))
        elif b["id"] in ids:
            c.falla(f"{r}.id", "id único", b["id"])
        agregar(ids, b.get("id"))
        _validar_campos(c, r, b.get("campos", {}), campos)
        if _validar_miembros(c, r, b.get("miembros", [])) and edades and b.get("miembros"):
            usuario = b.get("campos") if isinstance(b.get("campos"), dict) else {}
            for k, v in _inferir(b["miembros"], edades).items():
                if k in campos and k not in usuario and _numero_valido(v, campos[k]) is None:
                    c.falla(f"{r}.miembros", f"que el conteo inferido de {k} sea {_esperado(campos[k])}", v)
        for lista in ("forzar", "excluir"):
            v = b.get(lista, [])
            if not (isinstance(v, list) and all(es_texto(x) for x in v)):
                c.falla(f"{r}.{lista}", "lista de ids de espacios", v)
        comunes = textos(b.get("forzar")) & textos(b.get("excluir"))
        if comunes:
            c.falla(f"{r}.forzar / excluir", "un tipo no puede estar en forzar y excluir a la vez", sorted(comunes))
        tope = b.get("tope_construida_m2")
        if tope is not None and not (es_numero(tope) and math.isfinite(tope) and tope > 0):
            c.falla(f"{r}.tope_construida_m2", "null o número > 0", tope)
        if d.get("modo") == "dado":
            valores = b.get("campos")
            dados = (set(valores) if isinstance(valores, dict) else set()) | _inferibles(b.get("miembros"))
            for k in campos:
                if k not in dados:
                    c.falla(f"{r}.campos.{k}", "presente en modo dado (no se completa)")
    return c.fallas


def _validar_campos(c: Colector, r: str, valores, campos: dict) -> None:
    if valores is None:
        return
    if not isinstance(valores, dict):
        c.falla(f"{r}.campos", "mapa {campo: valor}", valores)
        return
    for k, v in valores.items():
        if k in campos and _numero_valido(v, campos[k]) is None:
            c.falla(f"{r}.campos.{k}", _esperado(campos[k]), v)


def _validar_miembros(c: Colector, r: str, miembros) -> bool:
    """True si la lista está bien formada (o falta)."""
    if miembros is None:
        return True
    if not isinstance(miembros, list):
        c.falla(f"{r}.miembros", "lista de {edad, movilidad_reducida?, teletrabajo?}", miembros)
        return False
    ok = True
    for j, m in enumerate(miembros):
        if not isinstance(m, dict) or not (es_entero(m.get("edad")) and 0 <= m["edad"] <= 110):
            c.falla(f"{r}.miembros[{j}].edad", "entero entre 0 y 110", m.get("edad") if isinstance(m, dict) else m)
            ok = False
            continue
        for k in ("movilidad_reducida", "teletrabajo"):
            if k in m and not isinstance(m[k], bool):
                c.falla(f"{r}.miembros[{j}].{k}", "true o false", m[k])
                ok = False
    return ok


def _inferibles(miembros) -> set:
    """Campos que salen de la lista de miembros (si la hay)."""
    return {"adultos", "hijos", "mayores", "movilidad_reducida", "teletrabajo"} if miembros else set()


# --- resolución ------------------------------------------------------------------------------------------------

def _inferir(miembros: list, edades: dict) -> dict:
    """Conteos desde la lista de miembros."""
    adulto, mayor = edades["edad_adulto"], edades["edad_mayor"]
    return {
        "adultos": sum(1 for m in miembros if adulto <= m["edad"] < mayor),
        "hijos": sum(1 for m in miembros if m["edad"] < adulto),
        "mayores": sum(1 for m in miembros if m["edad"] >= mayor),
        "movilidad_reducida": int(any(m.get("movilidad_reducida", False) for m in miembros)),
        "teletrabajo": sum(1 for m in miembros if m.get("teletrabajo", False)),
    }


def _advertencias(b: dict, campos_usuario: dict, conocidos: dict, valores: dict, inferido: dict) -> list[str]:
    avisos = [f"campo desconocido ignorado: {k}" for k in campos_usuario if k not in conocidos]
    avisos += [f"clave desconocida ignorada: {k}" for k in b if k not in CLAVES_BRIEF]
    for j, m in enumerate(b.get("miembros") or []):
        avisos += [f"clave desconocida ignorada: miembros[{j}].{k}" for k in m if k not in CLAVES_MIEMBRO]
    adultos = valores.get("adultos", 0) + valores.get("mayores", 0)
    if adultos == 0:
        avisos.append("hogar sin adultos (adultos + mayores = 0)")
    if valores.get("teletrabajo", 0) > adultos:
        avisos.append(f"teletrabajo ({valores['teletrabajo']}) mayor que adultos + mayores ({adultos})")
    if valores.get("movilidad_reducida") == 1 and "dorm_principal" in (b.get("excluir") or []):
        avisos.append("movilidad_reducida: 1 con dorm_principal excluido (no hay dormitorio en planta baja)")
    for k, v in inferido.items():
        if k in campos_usuario and k in conocidos and valores[k] != v:
            avisos.append(f"campos.{k} ({valores[k]}) no coincide con lo que sale de miembros ({v}); manda campos")
    # campos que el programa (módulo 3) todavía no usa: se dice, para que el usuario no crea que se atendieron
    if valores.get("mayores", 0) > 0 and valores.get("movilidad_reducida") != 1:
        avisos.append(f"mayores ({valores['mayores']}) no cambia el programa; si alguien necesita vivir sin "
                      "escaleras, marcar movilidad_reducida: 1")
    if adultos > 2:   # decisión 28 (parejas), por ahora solo aviso
        avisos.append(f"adultos + mayores = {adultos}: el programa da un solo dormitorio principal y cuenta los "
                      "demás dormitorios por hijos; los otros adultos no suman dormitorio")
    if valores.get("servicio_interno") == 1:
        avisos.append("servicio_interno: 1 no cambia el programa todavía (el catálogo no tiene cuarto de servicio)")
    return avisos


def _resolver_uno(b: dict, campos: dict, edades: dict, base: dict) -> dict:
    usuario = b.get("campos") or {}
    inferido = _inferir(b["miembros"], edades) if b.get("miembros") else {}
    valores, origen = {}, {}
    for k, regla in campos.items():
        if k in usuario:
            valores[k], origen[k] = _numero_valido(usuario[k], regla), "usuario"
        elif k in inferido:
            valores[k], origen[k] = inferido[k], "inferido"
        else:
            valores[k], origen[k] = base[k], "default"
    return {
        "id": b["id"],
        "campos": valores,
        "origen": origen,
        "forzar": list(b.get("forzar") or []),
        "excluir": list(b.get("excluir") or []),
        "tope_construida_m2": b.get("tope_construida_m2"),
        "advertencias": _advertencias(b, usuario, campos, valores, inferido),
    }


def validar_sin_arquetipos(entrada, esquema_brief, archivos: dict) -> list:
    """Fallas del esquema y de la entrada, sin los arquetipos (que dependen de un perfil válido)."""
    fallas = validar_esquema_brief(esquema_brief, archivos["esquema_brief"])
    # con el esquema roto, la entrada se valida igual (sin sus campos) para juntar todas las fallas de una vez
    campos, edades = ({}, None) if fallas else (esquema_brief["campos"], esquema_brief["miembros"])
    return fallas + validar_entrada(entrada, archivos["entrada"], campos, edades)


def resolver_brief(entrada: dict, esquema_brief: dict, arquetipos: dict, generado: str, entradas: dict,
                   archivos: dict) -> dict:
    """El contenido de 00_brief.yaml. Lanza ErrorValidacion con todas las fallas de las tres entradas.

    `archivos` = {entrada, esquema_brief, arquetipos} -> ruta, para los mensajes.
    """
    fallas = validar_sin_arquetipos(entrada, esquema_brief, archivos)
    esquema_ok = not any(f.archivo == archivos["esquema_brief"] for f in fallas)
    campos = esquema_brief["campos"] if esquema_ok else {}
    perfil = entrada.get("perfil") if isinstance(entrada, dict) else None
    fallas += validar_arquetipos(arquetipos, archivos["arquetipos"], campos, perfil)
    if fallas:
        raise ErrorValidacion(fallas)
    edades = esquema_brief["miembros"]
    modo, arq = entrada["modo"], arquetipos["arquetipos"]
    if modo == "catalogo":
        briefs = [_resolver_uno({"id": aid}, campos, edades, a["campos"]) for aid, a in arq.items()]
    else:
        pedidos = entrada.get("briefs") or [{"id": arquetipos["por_defecto"]}]
        base = arq[arquetipos["por_defecto"]]["campos"]
        briefs = [_resolver_uno(b, campos, edades, base) for b in pedidos]
    meta = construir_meta(esquemas.BRIEF, 0, generado, entradas)
    meta = {"esquema": meta["esquema"], "modulo": 0, "modo": modo, "generado": generado, "entradas": meta["entradas"]}
    return {"meta": meta, "perfil": perfil, "briefs": briefs}
