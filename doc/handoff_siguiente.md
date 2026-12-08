# Handoff para el próximo chat (programa_34)

Fecha: 2026-12-07. **Leer esto primero.** Los detalles están en los documentos de la tabla final.

## Estado en una línea

Los módulos 3 (Programa) y 4 (Variantes) están completos, optimizados, modularizados y con los bugs B1–B4
corregidos, todo en la rama local **`m4-refactor`**. Tiene commit y **no tiene push**. `main` todavía tiene solo el módulo 3 original.

## Ramas

| Rama | Qué tiene | Remoto |
|---|---|---|
| `main` | Módulo 3 original | `origin/main` |
| `m4-variantes` | Módulo 4 como lo dejaron las tareas en la nube | igual a `origin/m4-variantes` (`684f2b6`) |
| `m3-refactor` | Refactor del módulo 3 (`0e6791c`) | sin push |
| `m4-refactor` | `m4-variantes` + `m3-refactor` + refactor del módulo 4 + B1–B4 + campo `alternativa` | sin push |

`m4-refactor` contiene a las otras dos, así que basta con unir esa rama a `main`.

## Verificar en 1 minuto

```bash
git switch m4-refactor
source .venv/bin/activate                 # el venv es 3.11; el proyecto pide 3.12
pip install -r requirements.txt           # pyyaml, pytest, networkx==3.6.1
python -m pytest -q                       # 154 passed
python -m programa_34.m3_programa proyectos/ejemplo   # 6 programas viables
python -m programa_34.m4_variantes proyectos/ejemplo  # 80 candidatos, 24 variantes
```

## Lo que cambió hoy (2026-12-07)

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

1. Hacer push de `m4-refactor` y unirla a `main` (con un merge local o un PR; `gh` no está instalado, se usa `git push` por HTTPS).
2. Recrear `.venv` con Python 3.12.
3. Pendientes ya conocidos:
   - Adaptador de Lambda (`AlmacenS3` y handlers): fuera de alcance hasta que se pida.
   - Validar `meta.esquema` de las entradas.
   - El chequeo de forma del módulo 3 solo mira el ancho.
   - Adaptador del módulo 7 para `recalibrar`.
4. El siguiente módulo del workflow (5, Distribución) consume `04_variantes.yaml`. Reconstruye cada variante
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
