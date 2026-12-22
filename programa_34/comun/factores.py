"""datos/perfiles/<perfil>/factores.yaml (`factores@1`): único validador, común a los módulos 3 y 7."""
from __future__ import annotations

from programa_34.comun import esquemas
from programa_34.comun.errores import Colector, Falla
from programa_34.comun.validacion import es_entero as _ent
from programa_34.comun.validacion import es_numero as _num
from programa_34.comun.validacion import validar_esquema


def validar_factores(d, archivo: str) -> list[Falla]:
    c = Colector(archivo)
    validar_esquema(c, d, esquemas.FACTORES)
    if not isinstance(d, dict) or not isinstance(d.get("factores"), dict) or not d["factores"]:
        c.falla("factores", "mapa {pisos: {muros_pct, circulacion_pct}}")
        return c.fallas
    for k, v in d["factores"].items():
        if not (_ent(k) and k >= 1):
            c.falla(f"factores.{k}", "clave entera >= 1 (número de pisos)", k)
        if not isinstance(v, dict):
            c.falla(f"factores.{k}", "mapa {muros_pct, circulacion_pct}", v)
            continue
        m, ci = v.get("muros_pct"), v.get("circulacion_pct")
        if not (_num(m) and _num(ci) and m >= 0 and ci >= 0 and m + ci < 100):
            c.falla(f"factores.{k}", "muros_pct y circulacion_pct >= 0 con suma < 100", v)
        r = v.get("reserva_huella_pct", 0)
        if not (_num(r) and 0 <= r < 50):
            c.falla(f"factores.{k}.reserva_huella_pct", "número >= 0 y < 50 (opcional)", r)
    rec = d.get("recalibracion", {})
    alfa = rec.get("alfa", 0.2) if isinstance(rec, dict) else None
    if not (_num(alfa) and 0 <= alfa <= 1):
        c.falla("recalibracion.alfa", "número entre 0 y 1 (opcional, 0,2 por defecto)", alfa)
    if not isinstance(d.get("historial", []) or [], list):
        c.falla("historial", "lista", d.get("historial"))
    return c.fallas
