"""Ayudas comunes de las pruebas del módulo 4 (no es un conftest para que el nombre no choque)."""
def programa_por_id(programa_d: dict, sufijo: str) -> dict:
    """El dict del programa cuyo id termina en `sufijo` (p. ej. "p2-opt")."""
    return next(p for p in programa_d["programas"] if p["id"].endswith(sufijo))


def marcar_opcionales(d: dict, *tipos: str) -> dict:
    """Agrega `tipos` a `opcionales_elegidos` (sin repetir) y devuelve `d`.

    `d` es un 03 completo (marca todos sus programas) o un solo programa. Un intercambio solo quita tipos
    opcionales: lo demás lo pide el brief (núcleo). Las pruebas de mecanismo lo usan para que el intercambio
    llegue a la regla que quieren probar."""
    for p in d["programas"] if "programas" in d else [d]:
        elegidos = list(p.get("opcionales_elegidos") or [])
        p["opcionales_elegidos"] = elegidos + [t for t in tipos if t not in elegidos]
    return d


def candidatos_elegidos(res) -> list:
    """[(programa, [Candidato, ...])] de un motor.Generacion: los candidatos de cada motor.Elegida."""
    return [(p, [e.candidato for e in filas]) for p, filas in res.elegidas]
