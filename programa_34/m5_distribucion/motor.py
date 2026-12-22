"""Núcleo del módulo 5: de las entradas ya leídas (dicts) a 05_plantas.yaml (dict). Sin I/O."""
from __future__ import annotations

from programa_34.comun.acceso import reglas_acceso
from programa_34.comun.errores import ErrorValidacion
from programa_34.comun.sitio import COS_FRENTE as COS_VIA   # el 05 supone la calle en y mínima: normal ~ (0, -1)
from programa_34.m5_distribucion import salida
from programa_34.m5_distribucion.generador import distribuir
from programa_34.m5_distribucion.modelos import con_acceso, con_catalogo, config_desde_dict, contexto_desde_variante
from programa_34.m5_distribucion.reglas import CLAVES
from programa_34.m5_distribucion.validacion import validar_entradas

AVISO_EXCESO_PCT = 15   # criterio: más que esto sobre el 04 es circulación que encarece la casa


def generar_plantas(datos: dict, archivos: dict, generado: str, entradas: dict,
                    aceptar_desactualizado: bool = False) -> dict:
    """`datos` = {variantes, catalogo, envolvente, distribucion, aberturas} ya cargados; `entradas` = {nombre:
    {archivo, sha256_12}} de lo leído (también `programa`, el 03, solo por su hash). Lanza ErrorValidacion."""
    acceso, fallas_acceso = reglas_acceso(datos["aberturas"], archivos["aberturas"])
    try:
        poligonos, advertencias = validar_entradas(datos, archivos, entradas, aceptar_desactualizado)
    except ErrorValidacion as e:
        raise ErrorValidacion(e.fallas + fallas_acceso) from None
    if fallas_acceso:
        raise ErrorValidacion(fallas_acceso)
    frente = datos["envolvente"].get("frente")
    if frente and frente["normal"][1] > -COS_VIA:
        advertencias.append(f"el frente del 02 ({frente['lado']}, normal {frente['normal']}) no mira a y mínima: el "
                            "módulo 5 pone la entrada y el garaje en y mínima (la planta no da a la calle)")
    config = con_acceso(con_catalogo(config_desde_dict(datos["distribucion"]), datos["catalogo"]), acceso)
    filas, sin_planta = [], []
    for v in datos["variantes"]["variantes"]:
        ctx = contexto_desde_variante(v, config)
        r = distribuir(ctx, poligonos, datos["envolvente"])
        if r.planta is not None:
            filas.append(salida.planta(v["id"], config.grilla_m, r.planta))
        else:
            orden = {k: i for i, k in enumerate(CLAVES + ("reparto",))}
            fila = {"variante": v["id"], "intentos": r.intentos,
                    "fallas": dict(sorted(r.fallas.items(), key=lambda kv: (-kv[1], orden.get(kv[0], 99))))}
            if r.mas_cerca:
                fila["mejor_intento"] = {"reglas_duras": r.mas_cerca[0], "reglas_de_forma": r.mas_cerca[1]}
            sin_planta.append(fila)
    if not filas:
        advertencias.append("ninguna variante tiene una planta que cumpla las reglas (ver sin_planta)")
    servicio = [f["id"] for f in filas if any(d.startswith("servicio") for d in f["medido"].get("cruces_detalle", []))]
    if servicio:
        advertencias.append(f"{len(servicio)} plantas sin recorrido de servicio limpio (garaje -> cocina cruza; "
                            f"ninguna planta de la variante lo logra): {', '.join(servicio)}")
    grandes = [f["id"] for f in filas if (f["medido"].get("construida_exceso_pct") or 0) > AVISO_EXCESO_PCT]
    if grandes:
        advertencias.append(f"{len(grandes)} plantas construyen más de {AVISO_EXCESO_PCT} % sobre la construida del "
                            f"04 (medido.construida_exceso_pct): {', '.join(grandes)}")
    return salida.construir(datos["variantes"].get("perfil"), filas, sin_planta, generado, entradas, advertencias)
