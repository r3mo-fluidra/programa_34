"""Combinaciones de implantación (`alternativas.implantacion` del catálogo) para un programa.

Un parámetro cuyo nombre es un tipo de espacio del catálogo (p. ej. el de circulación vertical) solo varía si el
programa tiene ese tipo en varios pisos; si no, vale `None` (con 1 piso solo varía el resto).
Así el código no conoce el nombre del parámetro ni el id del tipo.
"""
from __future__ import annotations

from itertools import product


def parametros(programa, catalogo) -> tuple:
    """((nombre, valores), ...) en el orden del catálogo, ya filtrados para este programa."""
    en_varios_pisos = {e.tipo for e in programa.espacios if e.varios_pisos}
    salida = []
    for nombre, valores in catalogo.alternativas.implantacion:
        if nombre in catalogo.tipos and (programa.pisos < 2 or nombre not in en_varios_pisos):
            salida.append((nombre, (None,)))
        else:
            salida.append((nombre, tuple(valores)))
    return tuple(salida)


def combinaciones(programa, catalogo) -> list[dict]:
    """Producto de los valores en el orden del catálogo (el primer parámetro varía más lento)."""
    params = parametros(programa, catalogo)
    nombres = [n for n, _ in params]
    return [dict(zip(nombres, valores)) for valores in product(*(v for _, v in params))]
