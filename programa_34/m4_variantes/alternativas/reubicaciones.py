"""Reubicaciones (D4): llevan un tipo, y lo que va en su misma planta, a otro piso."""
from __future__ import annotations

from dataclasses import replace

from programa_34.m4_variantes.alternativas.comprobaciones import comprobar_util
from programa_34.m4_variantes.alternativas.estado import Aplicada, Descarte, Estado, mover_util, relaciones_de
from programa_34.m4_variantes.modelos import Catalogo, Programa, Reubicacion


def aplicar_reubicacion(estado: Estado, reub: Reubicacion, programa: Programa,
                        catalogo: Catalogo) -> Aplicada | Descarte | None:
    """Lleva el tipo `reub.tipo` (y lo que va en su misma planta) al piso `reub.a_planta` (D4).

    No aplica si el programa tiene un solo piso, si el tipo no está, si ya está en ese piso o si falta en el
    destino algún tipo de `reub.requiere_en_planta`. Se descarta si
    el tipo es de planta obligatoria (`baja` o `todas`), ocupa varios pisos o no cabe en la capacidad del piso.
    """
    if programa.pisos < 2 or reub.a_planta not in programa.plantas:
        return None
    movidos = [e for e in estado.espacios if reub.tipo in e.tipos_cubiertos]
    if not movidos or all(e.planta == reub.a_planta for e in movidos):
        return None
    tipo = catalogo.tipos.get(reub.tipo)
    if tipo is not None and tipo.planta in ("baja", "todas") and reub.a_planta != 1:
        return Descarte(f"{reub.tipo} tiene planta obligatoria {tipo.planta}")
    en_destino = {t for e in estado.espacios if e.planta == reub.a_planta for t in e.tipos_cubiertos}
    faltan = [t for t in reub.requiere_en_planta if t not in en_destino]
    if faltan:                                  # condición de la regla, no una violación: no aplica
        return None
    arrastra = {t.id for t in catalogo.tipos.values() if t.misma_planta_que == reub.tipo}
    movidos += [e for e in estado.espacios if e not in movidos and set(e.tipos_cubiertos) & arrastra]
    if any(e.varios_pisos for e in movidos):
        return Descarte(f"{reub.tipo} ocupa varios pisos")
    nuevos = [replace(e, planta=reub.a_planta) for e in movidos]
    por_id = {e.id: e for e in nuevos}
    espacios = tuple(por_id.get(e.id, e) for e in estado.espacios)
    por_piso, total = mover_util(estado, movidos, nuevos)
    ids = set(por_id)
    relaciones = [(a, b, r) for a, b, r in estado.relaciones if a not in ids and b not in ids]
    nuevo_estado = replace(estado, espacios=espacios, util_por_piso=por_piso, util_m2=total,
                           relaciones=tuple(relaciones + relaciones_de(nuevos, espacios, catalogo)))
    motivo = comprobar_util(nuevo_estado, programa)
    if motivo:
        return Descarte(motivo)
    cambio = {"alternativa": reub.id, "reubicar": [e.id for e in movidos], "a_planta": reub.a_planta}
    return Aplicada(nuevo_estado, cambio)
