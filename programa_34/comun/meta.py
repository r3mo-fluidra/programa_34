"""Encabezado `meta` de los YAML y hashes SHA-256 abreviados de las entradas."""
from __future__ import annotations

import hashlib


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
    registradas = (meta or {}).get("entradas") or {}
    cambiadas = []
    for nombre, hash_actual in sorted(actuales.items()):
        previo = (registradas.get(nombre) or {}).get("sha256_12")
        if previo != hash_actual:
            cambiadas.append(nombre)
    return cambiadas


def entradas_desde(archivos: dict, crudos: dict) -> dict:
    """{nombre: {archivo, sha256_12}} desde las rutas y los bytes leídos de cada entrada."""
    return {k: {"archivo": archivos[k], "sha256_12": sha256_12(crudos[k])} for k in archivos}
