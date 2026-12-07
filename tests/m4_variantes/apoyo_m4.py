"""Ayudas comunes de las pruebas del módulo 4 (no es un conftest para que el nombre no choque)."""
def programa_por_id(programa_d: dict, sufijo: str) -> dict:
    """El dict del programa cuyo id termina en `sufijo` (p. ej. "p2-opt")."""
    return next(p for p in programa_d["programas"] if p["id"].endswith(sufijo))
