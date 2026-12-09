"""Arnés de ruido de la etapa 3 del módulo 5 (crítica de código del plan). shortcut: temporal, como medir_etapa3.

Corre el módulo 5 sobre una copia de `datos/` y `proyectos/ejemplo/` con `intentos` 270, 300 y 330 (en paralelo) y
da, por meta, los tres valores y su mediana. Un paso de la etapa 3 entra si la mediana no empeora más que el rango
de la línea base (regla de entrada de la corrida).

Uso: python -I herramientas/ruido_etapa3.py <carpeta de trabajo> [--json salida.json]
"""
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from statistics import median

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "herramientas"))
import yaml  # noqa: E402
from medir_etapa3 import resumen  # noqa: E402

INTENTOS = (270, 300, 330)
METAS = ("plantas", "p1_max", "puntaje", "circulacion", "circulacion_1p", "sin_puerta", "sobrante", "directas",
         "exceso", "exceso_15", "cruces_2p", "cruces_1p", "cruces_nuevos_2p", "cruces_nuevos_1p", "puertas_m",
         "puertas_sin", "priv_extra", "exceso_circ", "apoyo", "apoyo_carga", "arriostramiento", "segundos")


def copia(trabajo: Path, n: int) -> Path:
    destino = trabajo / f"i{n}"
    shutil.rmtree(destino, ignore_errors=True)
    shutil.copytree(RAIZ / "datos", destino / "datos")
    shutil.copytree(RAIZ / "proyectos" / "ejemplo", destino / "proyectos" / "ejemplo")
    f = destino / "datos/perfiles/california/distribucion.yaml"
    texto, k = re.subn(r"(\n  intentos: )\d+", rf"\g<1>{n}", f.read_text(encoding="utf-8"))
    assert k == 1, "no encontré algoritmo.intentos"
    f.write_text(texto, encoding="utf-8")
    return destino


def main():
    trabajo = Path(sys.argv[1]).resolve()
    trabajo.mkdir(parents=True, exist_ok=True)
    procesos = {}
    for n in INTENTOS:
        d = copia(trabajo, n)
        procesos[n] = (d, time.perf_counter(), subprocess.Popen(
            [sys.executable, "-m", "programa_34.m5_distribucion", "proyectos/ejemplo", "--raiz", str(d),
             "--generado", "2026-12-08T00:00:00Z"], cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE))
    filas = {}
    for n, (d, t0, p) in procesos.items():
        _, err = p.communicate()
        if p.returncode:
            sys.exit(f"intentos {n}: falló\n{err.decode()}")
        seg = time.perf_counter() - t0
        plantas = yaml.safe_load((d / "proyectos/ejemplo/05_plantas.yaml").read_text(encoding="utf-8"))
        var = {v["id"]: v for v in yaml.safe_load((d / "proyectos/ejemplo/04_variantes.yaml").read_text(encoding="utf-8"))["variantes"]}
        filas[n] = {**resumen(plantas, var), "segundos": seg}
    print(f"{'meta':16}" + "".join(f"{n:>9}" for n in INTENTOS) + f"{'mediana':>9}{'rango':>8}")
    salida = {"por_intentos": filas, "mediana": {}, "rango": {}}
    for k in METAS:
        v = [filas[n][k] for n in INTENTOS]
        if any(x is None for x in v):
            print(f"{k:16}" + "".join(f"{'-':>9}" for _ in v))
            continue
        salida["mediana"][k], salida["rango"][k] = median(v), max(v) - min(v)
        print(f"{k:16}" + "".join(f"{x:9.1f}" for x in v) + f"{median(v):9.1f}{max(v) - min(v):8.1f}")
    if "--json" in sys.argv:
        Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(salida, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
