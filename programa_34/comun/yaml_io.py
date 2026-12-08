"""Lectura y escritura de YAML simple: sin anclas, filas cortas en una sola línea."""
from __future__ import annotations

import yaml

from programa_34.comun.errores import ErrorValidacion, Falla

# libyaml (C) cuando está instalado: unas 5-8 veces más rápido y con la misma salida; si no, Python puro.
_Cargador = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
_BaseVolcador = getattr(yaml, "CSafeDumper", yaml.SafeDumper)


def cargar(texto: bytes | str, archivo: str = "(yaml)"):
    """Parsea YAML con el cargador seguro.

    Un archivo que no es UTF-8 o no es YAML válido lanza ErrorValidacion (con `archivo` en el
    mensaje), igual que cualquier otra entrada mal formada: el CLI sale con código 2.
    """
    try:
        if isinstance(texto, bytes):
            texto = texto.decode("utf-8")
        return yaml.load(texto, Loader=_Cargador)
    except UnicodeDecodeError as e:
        raise ErrorValidacion([Falla(archivo, "(codificación)", "texto UTF-8", str(e))]) from None
    except yaml.YAMLError as e:
        raise ErrorValidacion([Falla(archivo, "(yaml)", "YAML válido", " ".join(str(e).split()))]) from None


def _es_escalar(valor) -> bool:
    return valor is None or isinstance(valor, (str, int, float, bool))


def _es_fila(valor) -> bool:
    """Una fila va en una línea: solo escalares o listas de escalares (anidadas)."""
    if _es_escalar(valor):
        return True
    if isinstance(valor, list):
        return all(_es_fila(v) and not isinstance(v, dict) for v in valor)
    if isinstance(valor, dict):
        return all(_es_escalar(v) or (isinstance(v, list) and _es_fila(v)) for v in valor.values())
    return False


class _Volcador(_BaseVolcador):
    def ignore_aliases(self, data):  # nunca anclas
        return True


def _representar_dict(dumper, data):
    flujo = bool(data) and _es_fila(data)
    return dumper.represent_mapping("tag:yaml.org,2002:map", data.items(), flow_style=flujo)


def _representar_lista(dumper, data):
    # una lista de filas (listas o mapas) va en bloque, una fila por línea
    flujo = (not data) or all(_es_escalar(v) for v in data)
    return dumper.represent_sequence("tag:yaml.org,2002:seq", data, flow_style=flujo)


def _representar_float(dumper, data):
    texto = repr(float(data))
    return dumper.represent_scalar("tag:yaml.org,2002:float", texto)


_Volcador.add_representer(dict, _representar_dict)
_Volcador.add_representer(list, _representar_lista)
_Volcador.add_representer(float, _representar_float)


def volcar(datos, comentario: str | None = None) -> str:
    """Serializa de forma determinista (orden de inserción, ancho amplio, UTF-8)."""
    cuerpo = yaml.dump(datos, Dumper=_Volcador, sort_keys=False, allow_unicode=True,
                       width=10_000, default_flow_style=False, indent=2)
    if comentario:
        cabecera = "".join(f"# {linea}\n" for linea in comentario.splitlines())
        return cabecera + cuerpo
    return cuerpo
