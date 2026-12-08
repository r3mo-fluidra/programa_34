# Handoff para el próximo chat (programa_34)

Fecha: 2026-12-08. **Leer esto primero.** Los detalles están en los documentos de la tabla final.

## Estado en una línea

Los módulos 3 (Programa) y 4 (Variantes) están completos y cumplen la **meta v1** (`doc/meta_v1.md`,
verificada por `tests/meta/`). El trabajo de la meta v1 está en la rama **`meta-v1`**, sin commit hasta que el
usuario lo revise; `contrato-robusto` (`45b56bc`) ya tiene push, sin PR.

## Ramas

Solo queda `main` (local y en GitHub). Las ramas de trabajo (`m3-programa`, `m3-refactor`, `m4-variantes` y
`m4-refactor`) ya estaban unidas y se borraron el 2026-12-07; su historia sigue en `main`.

## Verificar en 1 minuto

```bash
git switch main && git pull
source .venv/bin/activate                 # el venv es 3.11; el proyecto pide 3.12
pip install -r requirements.txt           # pyyaml, pytest, networkx==3.6.1
python -m pytest -q                       # ver el conteo en la sección Meta v1.1
python -m programa_34.m3_programa proyectos/ejemplo   # 12 programas viables (2 briefs)
python -m programa_34.m4_variantes proyectos/ejemplo  # 620 candidatos, 48 variantes
```

## Meta v1.1 (2026-12-08, rama `meta-v1`, sin commit sobre `8e9cebd`)

Segunda crítica: m3 8,5, m4 7 y código 8. Cambios:
- **Datos:**
  - estudio y cuarto de huéspedes son núcleo cuando el brief los pide;
  - vestier en el núcleo;
  - medio baño solo con 2 pisos;
  - cocina atravesable;
  - estudio con lado 3,0;
  - fusiones nuevas `lavanderia_mudroom` y `suite`;
  - se quitaron los intercambios estudio↔huéspedes.
- **m3:**
  - el lado mínimo del garaje agrupado es el del rectángulo de plazas lado a lado;
  - el reintento con lo no útil al mínimo se acepta solo si gana área útil.
- **m4:**
  - un intercambio solo quita un opcional;
  - ninguna variante se queda sin estar (`comprobar_grupos`);
  - `sin_variedad` se cuenta antes de `n_max`;
  - `siempre_presente` pasa a `comun/catalogo.py`.

## Meta v1 (2026-12-08, commit `8e9cebd`)

Un crítico de arquitectura puntuó las salidas (m3 6,5; m4 5). Se fijó una meta verificable (m3 ≥ 9, m4 ≥ 8,5;
criterios M3-1…M3-8 y M4-1…M4-6 en `doc/meta_v1.md`) y se implementó por etapas:

- **Contratos:** `catalogo@4`, `programa@4`, `variantes@3`. Filas uniformes (`vertical`, `unidades`); la escalera
  es una fila por piso; un solo garaje (`agrupar`); relaciones solo de mismo piso o del mismo vertical.
- **Módulo 3:** lo no útil cede área primero cuando el lote limita; advertencia de alcance con causa y m²;
  `nucleo` condicional (sala o sala familiar según hijos); `max_por_grupo` (≤ 2 estares).
- **Módulo 4:** variantes autocontenidas (`espacios` y `relaciones`); una variante por grafo distinto;
  `sin_variedad`; precedencia de relaciones en fusiones; un solo validador de catálogo (`comun/catalogo.py`).
- **Datos:** catálogo y alternativas de California revisados (tipologías reales, cocina social, núcleo con
  despensa, closets y mudroom); `00_brief.yaml` de ejemplo con dos briefs (familia y pareja con teletrabajo).

## Lo que cambió el 2026-12-08 (rama `contrato-robusto`, sin commit hasta que el usuario lo revise)

Dry run de los módulos 3 y 4 y revisión de un crítico; se aplicaron sus 8 mejoras:

1. **Rutas confinadas a la raíz:** la carpeta del proyecto es relativa a `--raiz`; `almacen.normalizar` rechaza
   rutas absolutas, `..` y `\`; `meta.entradas` nunca lleva rutas absolutas. Escritura atómica.
2. **`perfil` saneado** (`[a-z0-9_-]+`): no puede salir de `datos/perfiles/`.
3. **Archivos faltantes y YAML roto o no UTF-8** son `ErrorValidacion` (código 2), también en el módulo 3.
4. **Vigencia:** el módulo 4 exige que el catálogo sea el mismo con el que corrió el 3 (hash de `meta.entradas`);
   `--aceptar-desactualizado` lo convierte en advertencia.
5. **`meta.esquema`** validado en las 6 entradas (`programa_34/comun/esquemas.py`); el 03 además con `meta.modulo: 3`.
6. **Validadores robustos** ante tipos inesperados (fuzz de ~28 000 mutaciones sin caídas; muestreo en las pruebas).
   Catálogo y factores deben declarar el mismo `perfil` que el brief (igual que en el módulo 4).
7. **03 sin viables:** el 04 se escribe con una advertencia que resume los motivos (stderr y `advertencias`).
8. **`alternativas` separada** en `datos/perfiles/<perfil>/alternativas.yaml` (`alternativas@1`); el catálogo
   pasa a `catalogo@3` y el 04 a `variantes@2` (`meta.entradas.alternativas` y `advertencias`).

Además: `pyproject.toml` instalable (`pip install .`, comandos `programa34-m3` y `programa34-m4`), probado en un
venv limpio con Python 3.14 y con salida byte a byte igual a la de 3.11. Regresión: el módulo 3 no cambió; en el 4
solo cambian `meta` y el campo `advertencias`.

## Lo que cambió el 2026-12-07

1. **Refactor del módulo 3.** Comparé la salida byte a byte con 26 variantes y no cambió. Las propuestas
   salieron de un crítico (subagente revisor de solo lectura). Detalle en `doc/handoff_m3_refactor.md`.
2. **Refactor del módulo 4.** Comparé la salida byte a byte con 83 corridas y no cambió. Detalle en `doc/handoff_m4_refactor.md`.
3. **Arquitectura común de los dos módulos:**
   - El adaptador es el CLI (`__main__.py`).
   - El caso de uso es `aplicacion.ejecutar(almacen, proyecto, generado)`.
   - El núcleo es puro, sin I/O.
   - En `programa_34/comun/` quedan `almacen.py` (puerto `Almacen` y `AlmacenLocal`), `perfil.py`, `cli.py`,
     `validacion.py` y `meta.entradas_desde`.
4. **Bugs del módulo 4 corregidos** (diseño actualizado en `doc/handoff_modulo4.md`):
   - **B1.** Las partes de una fusión deben coincidir en `computa_util` (lo valida el catálogo y se descarta en ejecución).
   - **B2.** El `en` de una fusión no puede ser un tipo del catálogo ni repetirse; un intercambio se descarta si `<a>_1` ya existe.
   - **B3.** El espacio fusionado **cubre** los tipos que absorbe (`cubre` en el cambio). `comprobar_dependencias`
     revisa `requiere` y `misma_planta_que` después de cada alternativa.
   - **B4.** `igual_a` es siempre el id de candidato `-cN`; `igual_a_variante` da el `-vN` o `null`.
5. **Campo `alternativa`:** cada fila de `cambios` empieza con el id de la alternativa del catálogo
   (`great_room`, `"estudio->dorm_huespedes"`).
6. **Cambios en `04_variantes.yaml`:** solo `alternativa` y `cubre` en las filas de `cambios`. Sigue siendo
   `variantes@1`, porque el esquema aún no está en `main`.

## Siguientes pasos (a decidir por el usuario)

1. Recrear `.venv` con Python 3.12.
2. Pendientes ya conocidos:
   - Adaptador de Lambda (`AlmacenS3` y handlers): fuera de alcance hasta que se pida.
   - Validar `meta.esquema` de las entradas.
   - El chequeo de forma del módulo 3 solo mira el ancho.
   - Adaptador del módulo 7 para `recalibrar`.
3. El siguiente módulo del workflow (5, Distribución) consume `04_variantes.yaml`. Reconstruye cada variante
   aplicando `cambios` en orden sobre el programa de `03_programa.yaml`; `alternativa` y `cubre` le dan el tipo nuevo y sus papeles.

## Herramientas para no romper nada

- `tests/m3_programa/regresion_variantes.py` y `tests/m4_variantes/regresion_variantes.py` escriben la salida de
  muchas variantes en una carpeta. Se corren antes y después de un cambio y se comparan con `diff -r`.
  Uso: `PYTHONPATH=. python tests/m4_variantes/regresion_variantes.py /tmp/antes`.
- Forma de trabajo que funcionó: un crítico de solo lectura propone, se guarda una línea base, se aplica cambio
  por cambio y se compara byte a byte. Se le muestra el código al usuario antes del commit.

## Documentos

| Documento | Para qué |
|---|---|
| `doc/handoff_siguiente.md` | Este archivo: estado y siguientes pasos |
| `doc/handoff_m4_refactor.md` | Refactor del módulo 4 y bugs B1–B4 en detalle |
| `doc/handoff_m3_refactor.md` | Refactor del módulo 3 en detalle |
| `doc/handoff_modulo4.md` | Diseño del módulo 4 (decisiones D1–D7 y sus cambios del 2026-12-07) |
| `doc/reporte_m3.md`, `doc/reporte_m4.md` | Reportes originales de cada módulo |
| `programa_34/m3_programa/README.md`, `programa_34/m4_variantes/README.md` | Uso, arquitectura y esquemas de salida |
