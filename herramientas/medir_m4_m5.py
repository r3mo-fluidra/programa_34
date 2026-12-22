"""Arnés de m4 y m5 (plan de m4/m5, 2026-12-22): corre m4 → m7 sobre copias del ejemplo con tres sales de semilla
del m5 (`algoritmo.semilla`: "", "a", "b") en paralelo y da, por medida, los tres valores y su mediana.

A diferencia de `ruido_etapa3.py` (intentos 270/300/330, que son prefijos de la misma secuencia), aquí cambia la
secuencia entera, y además corre el m6 y el m7: mide las plantas que caen en el 06.

Uso: python -I herramientas/medir_m4_m5.py <carpeta de trabajo> [--json salida.json] [--base base.json]
Con --base, marca las medidas que empeoran más que el rango de la línea base.
"""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from statistics import median

RAIZ = Path(__file__).resolve().parents[1]
import yaml  # noqa: E402

SALES = ("", "a", "b")
GENERADO = "2026-12-22T00:00:00Z"
# (medida, más es mejor)
MEDIDAS = (("variantes", None), ("plantas", True), ("pct_plantas", True), ("circ_2p", False), ("circ_2p_max", False),
           ("circ_1p", False), ("sin_puerta", False), ("sin_puerta_max", False), ("exceso", False),
           ("exceso_15", False), ("directas", True), ("caen_06", False), ("cruces_06", False), ("partidas", False),
           ("pasan_07", True), ("apoyo_carga", True), ("apoyo_vigas", True), ("apoyo_altos", True), ("apilados", True), ("seg_m5", False))


def _med(vals):
    vals = [v for v in vals if v is not None]
    return round(median(vals), 1) if vals else None


def copia(trabajo: Path, sal: str) -> Path:
    destino = trabajo / f"s{sal or '0'}"
    shutil.rmtree(destino, ignore_errors=True)
    shutil.copytree(RAIZ / "datos", destino / "datos")
    shutil.copytree(RAIZ / "proyectos" / "ejemplo", destino / "proyectos" / "ejemplo")
    if sal:
        f = destino / "datos/perfiles/california/distribucion.yaml"
        texto = f.read_text(encoding="utf-8")
        assert "\n  intentos: " in texto
        f.write_text(texto.replace("\n  intentos: ", f"\n  semilla: '{sal}'\n  intentos: ", 1), encoding="utf-8")
    return destino


def correr(d: Path) -> float:
    seg = 0.0
    for m in ("m4_variantes", "m5_distribucion", "m6_aberturas", "m7_evaluacion"):
        t0 = time.perf_counter()
        p = subprocess.run([sys.executable, "-m", f"programa_34.{m}", "proyectos/ejemplo", "--raiz", str(d),
                            "--generado", GENERADO], cwd=RAIZ, capture_output=True)
        if p.returncode:
            sys.exit(f"{d.name} {m}: falló\n{p.stderr.decode()}")
        if m == "m5_distribucion":
            seg = time.perf_counter() - t0
    return seg


def resumen(d: Path, seg: float) -> dict:
    leer = lambda n: yaml.safe_load((d / "proyectos/ejemplo" / n).read_text(encoding="utf-8"))  # noqa: E731
    p5, p6, p7 = leer("05_plantas.yaml"), leer("06_aberturas.yaml"), leer("07_evaluacion.yaml")
    plantas = p5["plantas"]
    med = lambda k, f=lambda x: True: [x["medido"].get(k) for x in plantas if f(x)]  # noqa: E731
    dos = lambda x: len(x["pisos"]) > 1  # noqa: E731
    uno = lambda x: len(x["pisos"]) == 1  # noqa: E731
    variantes = p5["resumen"]["variantes"]
    circ2 = [v for v in med("circulacion_pct", dos) if v is not None]
    sinp = [v for v in med("circulacion_sin_puerta_m2") if v is not None]
    exc = [v for v in med("construida_exceso_pct") if v is not None]
    return {
        "variantes": variantes, "plantas": len(plantas),
        "pct_plantas": round(100 * len(plantas) / variantes, 1) if variantes else None,
        "circ_2p": _med(circ2), "circ_2p_max": max(circ2, default=None), "circ_1p": _med(med("circulacion_pct", uno)),
        "sin_puerta": _med(sinp), "sin_puerta_max": max(sinp, default=None),
        "exceso": _med(exc), "exceso_15": sum(v > 15 for v in exc),
        "directas": _med(med("relaciones_directas_cumplidas_pct")),
        "caen_06": sum(1 for q in p6["plantas"] if q["fallas"]),
        "cruces_06": sum(q.get("cruces", 0) for q in p6["plantas"]),
        "partidas": sum(1 for a in p6.get("advertencias", []) if "partes que no se comunican" in a),
        "pasan_07": sum(1 for r in p7["ranking"] if r["pasa"]),
        "apoyo_carga": _med(med("apoyo_carga_pct")), "apoyo_vigas": _med(med("apoyo_carga_vigas_pct")),
        "apoyo_altos": _med(med("apoyo_muros_altos_pct")),
        "apilados": _med(med("apilados_pct")), "seg_m5": round(seg, 1),
    }


def main():
    args = sys.argv[1:]
    trabajo = Path(args[0]).resolve()
    trabajo.mkdir(parents=True, exist_ok=True)
    salida_json = args[args.index("--json") + 1] if "--json" in args else None
    base = json.loads(Path(args[args.index("--base") + 1]).read_text()) if "--base" in args else None
    dirs = {s: copia(trabajo, s) for s in SALES}
    procesos = {s: subprocess.Popen([sys.executable, __file__, "--uno", str(d)], cwd=RAIZ, stdout=subprocess.PIPE)
                for s, d in dirs.items()}
    filas = {}
    for s, p in procesos.items():
        out, _ = p.communicate()
        if p.returncode:
            sys.exit(f"sal {s!r}: falló")
        filas[s] = json.loads(out)
    print(f"{'medida':16}" + "".join(f"{repr(s):>9}" for s in SALES) + f"{'mediana':>9}{'rango':>8}"
          + ("    base" if base else ""))
    resultado = {"por_sal": filas, "mediana": {}, "rango": {}}
    for k, mas in MEDIDAS:
        vals = [filas[s][k] for s in SALES]
        buenos = [v for v in vals if v is not None]
        m = _med(buenos)
        r = round(max(buenos) - min(buenos), 1) if buenos else None
        resultado["mediana"][k], resultado["rango"][k] = m, r
        marca = ""
        if base and m is not None and base["mediana"].get(k) is not None and mas is not None:
            b, rb = base["mediana"][k], base["rango"].get(k) or 0
            peor = (b - m) if mas else (m - b)
            marca = f"{b:>8}" + (" PEOR" if peor > rb + 1e-9 else "")
        print(f"{k:16}" + "".join(f"{str(v):>9}" for v in vals) + f"{str(m):>9}{str(r):>8}" + marca)
    if salida_json:
        Path(salida_json).write_text(json.dumps(resultado, indent=1), encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--uno"]:
        d = Path(sys.argv[2])
        print(json.dumps(resumen(d, correr(d))))
    else:
        main()
