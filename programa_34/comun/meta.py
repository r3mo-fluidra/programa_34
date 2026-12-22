"""Encabezado `meta` de los YAML y hashes SHA-256 abreviados de las entradas."""
from __future__ import annotations

import hashlib

from programa_34.comun.errores import Falla


def sha256_12(contenido: bytes) -> str:
    """Primeros 12 caracteres hexadecimales del SHA-256 del contenido."""
    return hashlib.sha256(contenido).hexdigest()[:12]


def construir_meta(esquema: str, modulo: int, generado: str, entradas: dict) -> dict:
    """Encabezado estándar. `entradas` = {nombre: {archivo, sha256_12}}."""
    return {
        "esquema": esquema,
        "modulo": modulo,
        "generado": generado,
        "entradas": {nombre: {"archivo": e["archivo"], "sha256_12": e["sha256_12"]}
                     for nombre, e in entradas.items()},
    }


def entradas_desactualizadas(meta: dict, actuales: dict) -> list[str]:
    """Nombres de las entradas cuyo hash cambió (o que faltan) respecto a `actuales`.

    `actuales` = {nombre: sha256_12}. Sirve para saber si una salida quedó vieja.
    """
    registradas = meta.get("entradas") if isinstance(meta, dict) else None
    registradas = registradas if isinstance(registradas, dict) else {}
    cambiadas = []
    for nombre, hash_actual in sorted(actuales.items()):
        previo = registradas.get(nombre)
        previo = previo.get("sha256_12") if isinstance(previo, dict) else None
        if previo != hash_actual:
            cambiadas.append(nombre)
    return cambiadas


def entradas_desde(archivos: dict, crudos: dict) -> dict:
    """{nombre: {archivo, sha256_12}} desde las rutas y los bytes leídos de cada entrada."""
    return {k: {"archivo": archivos[k], "sha256_12": sha256_12(crudos[k])} for k in archivos}


def fallas_de_vigencia(meta_previa, actuales: dict, archivo_previo: str) -> list[Falla]:
    """Una falla por cada entrada de `actuales` cuyo hash no es el que registró `meta_previa`.

    `actuales` = {nombre: {archivo, sha256_12}} (lo que el módulo lee ahora); `meta_previa` = el `meta`
    del archivo de un módulo anterior (p. ej. el 03). Sirve para no construir sobre una salida vieja.
    """
    if not isinstance(meta_previa, dict):
        meta_previa = {}
    registradas = meta_previa.get("entradas") if isinstance(meta_previa.get("entradas"), dict) else {}
    cambiadas = entradas_desactualizadas({"entradas": registradas}, {k: e["sha256_12"] for k, e in actuales.items()})
    fallas = []
    for nombre in cambiadas:
        previo = registradas.get(nombre)
        previo = previo.get("sha256_12") if isinstance(previo, dict) else None
        fallas.append(Falla(archivo_previo, f"meta.entradas.{nombre}.sha256_12",
                            f"{actuales[nombre]['sha256_12']}, el hash actual de {actuales[nombre]['archivo']} "
                            f"(volver a correr el módulo que generó {archivo_previo})", previo))
    return fallas


def revisar_vigencia(pares, datos: dict, entradas: dict, rutas: dict, aceptar_desactualizado: bool) -> list[str]:
    """Vigencia en cadena: para cada (archivo, entrada) de `pares`, el `meta` de `datos[archivo]` debe registrar el
    hash actual de `entradas[entrada]`. Lanza ErrorValidacion con todas las fallas, o (si `aceptar_desactualizado`)
    las devuelve como advertencias "desactualizado: ...".
    """
    from programa_34.comun.errores import ErrorValidacion
    fallas = []
    for archivo, nombre in pares:
        meta = datos[archivo].get("meta") if isinstance(datos[archivo], dict) else None
        fallas += fallas_de_vigencia(meta, {nombre: entradas[nombre]}, rutas[archivo])
    if fallas and not aceptar_desactualizado:
        raise ErrorValidacion(fallas)
    return [f"desactualizado: {f}" for f in fallas]
