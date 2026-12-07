"""Recalibración de los factores de muros y circulación (crítica 4).

Función pura: recibe el contenido de `factores.yaml` (dict) y lo medido en las plantas que
pasaron la evaluación, y devuelve un dict nuevo con los factores actualizados y las entradas
agregadas a `historial`. No escribe nada: guardar el archivo (con control de concurrencia)
le toca al adaptador del módulo 7.

    nuevo = (1 − alfa) × actual + alfa × medido      (alfa = recalibracion.alfa)

Lo medido se promedia por número de pisos antes de aplicar la fórmula.
"""
from __future__ import annotations

import copy

CAMPOS = ("muros_pct", "circulacion_pct")
FUENTE = "calibrado"            # valores permitidos: supuesto | calibrado | norma


def _redondear(x: float) -> float:
    return round(x, 3)


def recalibrar(factores: dict, mediciones: list[dict], fecha: str) -> dict:
    """Devuelve una copia de `factores` recalibrada.

    `mediciones`: una fila por planta que pasó, `{pisos, muros_pct, circulacion_pct}`.
    `fecha`: la da el adaptador (el núcleo no lee el reloj).
    Los pisos sin entrada en `factores.factores` se ignoran; los campos que no cambian
    (diferencia menor a 0,001) no generan historial.
    """
    nuevo = copy.deepcopy(factores)
    alfa = float((nuevo.get("recalibracion") or {}).get("alfa", 0.2))
    if not 0.0 <= alfa <= 1.0:
        raise ValueError(f"recalibracion.alfa: se esperaba un número entre 0 y 1, llegó {alfa}")
    tabla = nuevo["factores"]
    historial = list(nuevo.get("historial") or [])

    por_pisos: dict[int, list[dict]] = {}
    for m in mediciones:
        por_pisos.setdefault(int(m["pisos"]), []).append(m)

    for pisos in sorted(por_pisos):
        if pisos not in tabla:
            continue
        filas = por_pisos[pisos]
        cambio = False
        for campo in CAMPOS:
            medido = _redondear(sum(float(f[campo]) for f in filas) / len(filas))
            antes = float(tabla[pisos][campo])
            despues = _redondear((1 - alfa) * antes + alfa * medido)
            if abs(despues - antes) < 1e-3:
                continue
            tabla[pisos][campo] = despues
            cambio = True
            historial.append({"fecha": fecha, "pisos": pisos, "campo": campo, "antes": antes,
                              "medido": medido, "despues": despues, "plantas_usadas": len(filas)})
        if cambio:
            tabla[pisos]["fuente"] = FUENTE
    nuevo["historial"] = historial
    return nuevo
