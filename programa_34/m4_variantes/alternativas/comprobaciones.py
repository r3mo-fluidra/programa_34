"""Reglas que se revisan después de aplicar una alternativa: útil por piso, dependencias y grupos."""
from __future__ import annotations

from programa_34.comun.numeros import r1
from programa_34.m4_variantes.alternativas.estado import Estado
from programa_34.m4_variantes.modelos import EPS, Catalogo, Programa


def comprobar_dependencias(estado: Estado, catalogo: Catalogo) -> str | None:
    """Motivo si algún espacio queda sin un tipo de su `requiere` o lejos de su `misma_planta_que` (B3).

    Cuenta los tipos que cumple un espacio fusionado. Los tipos que no están en el catálogo
    (los creados por una fusión) no tienen dependencias propias.
    """
    cubiertos = estado.tipos_cubiertos()
    for e in estado.espacios:
        tipo = catalogo.tipos.get(e.tipo)
        if tipo is None:
            continue
        for r in tipo.requiere:
            if r not in cubiertos:
                return f"{e.id} requiere {r}, que ya no está en el programa"
        ref = tipo.misma_planta_que
        if ref is None:
            continue
        refs = [x for x in estado.espacios if ref in x.tipos_cubiertos]
        if not refs:
            return f"{e.id} va en la planta de {ref}, que ya no está en el programa"
        if any(e.planta not in x.pisos for x in refs):
            return f"{e.id} debe ir en la misma planta que {ref}"
    return None


def comprobar_grupos(estado: Estado, programa: Programa, catalogo: Catalogo) -> str | None:
    """Motivo si el estado se queda sin ningún tipo de un grupo que el programa tenía (p. ej. sin estar).

    Cuenta los tipos que cumple un espacio fusionado: un great room sigue siendo un estar."""
    def grupos(tipos) -> set:
        return {catalogo.tipos[t].grupo for t in tipos if t in catalogo.tipos and catalogo.tipos[t].grupo}
    faltan = grupos(e.tipo for e in programa.espacios) - grupos(estado.tipos_cubiertos())
    if faltan:
        return f"el programa se queda sin {', '.join(sorted(faltan))}"
    return None


def comprobar_util(estado: Estado, programa: Programa) -> str | None:
    """Motivo si el estado excede la capacidad útil de algún piso o el tope útil del programa."""
    for piso, util in sorted(estado.util_por_piso.items()):
        cap = programa.plantas[piso].capacidad_util_m2
        if util > cap + EPS:
            return f"excede la capacidad útil del piso {piso} ({r1(util)} > {cap} m²)"
    if estado.util_m2 > programa.tope_util_m2 + EPS:
        return f"excede tope_util_m2 ({r1(estado.util_m2)} > {programa.tope_util_m2} m²)"
    return None
