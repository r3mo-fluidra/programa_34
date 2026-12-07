"""Núcleo puro del módulo 4: recibe dicts, devuelve dicts. Sin disco, red ni reloj."""
from __future__ import annotations

from programa_34.m4_variantes import salida
from programa_34.m4_variantes.grafo import FuncionClave, clave_grafo
from programa_34.m4_variantes.modelos import catalogo_desde_dict, programas_viables
from programa_34.m4_variantes.seleccion import generar
from programa_34.m4_variantes.validacion import validar_entradas


def generar_variantes(programa_yaml: dict, catalogo: dict, generado: str, entradas: dict,
                      clave: FuncionClave = clave_grafo) -> dict:
    """Variantes de los programas viables de 03_programa.yaml (esquema variantes@1).

    `entradas` = {"programa": {archivo, sha256_12}, "catalogo": {archivo, sha256_12}}; los
    calcula el CLI, igual que `generado`. `clave` solo se cambia en pruebas (hash simulado).
    """
    validar_entradas(programa_yaml, catalogo, {k: e["archivo"] for k, e in entradas.items()})
    cat = catalogo_desde_dict(catalogo)
    programas = programas_viables(programa_yaml)
    resultado = generar(programas, cat, clave)
    return salida.construir(programa_yaml["perfil"], len(programas), resultado, generado, entradas)
