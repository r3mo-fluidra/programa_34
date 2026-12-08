# Handoff: optimización y modularización del módulo 3

Fecha: 2026-12-07. Rama local `m3-refactor`, creada desde `main` (`d744c9d`).
**Los cambios no están confirmados (sin commit ni push).** Lo primero es revisarlos y confirmarlos.

## Estado

- Hecho y verificado. La salida del módulo 3 no cambia: `03_programa.yaml` sale **idéntico byte a byte**
  en 26 variantes (brief, envolvente y catálogo, incluidas 3 con búsqueda en haz y 10 con casos no viables).
- Pasan 86 pruebas; antes eran 55. Las 31 nuevas se listan abajo.
- Los mensajes de validación salen iguales y en el mismo orden (comparé 37 fallas contra `main`).
- El núcleo tarda un 37 % menos: 45 → 29 ms en las 5 variantes más pesadas.

## Cómo se hizo

Un subagente crítico (de solo lectura) revisó `programa_34/` y propuso 12 cambios priorizados. Apliqué del 1 al 8
y del 10. No hice el 9, el 11 ni el 12 (ver "Descartado"). Antes de tocar código guardé la salida de las
26 variantes como línea base y comparé después de cada paso.

## Cambios por archivo

| Archivo | Cambio | Propuesta |
|---|---|---|
| `m3_programa/motor.py` | `resolver_caso` se reemplazó por `preparar_grupo` → `Grupo`, que guarda lo común a min/opt/max: selección, elegibles y avisos por nivel, banda, forma del núcleo, huellas y topes. Luego van `resolver_nivel(grupo, nivel)` y `resolver_grupo(...)`, que es la unidad que se paraleliza (brief × pisos). `calcular(modelos)` arma todos los casos y `generar_programa` queda en validar, construir, calcular y serializar. | 2, 4 |
| `m3_programa/mochila.py` | La clave (−puntaje, ids) se guarda por estado. La búsqueda completa ordena los subconjuntos por clave y verifica plantas solo hasta el primero factible. El resultado es el mismo porque la clave es un orden total. | 1, 6 |
| `m3_programa/capacidad.py` | `capacidad_util_m2(huella_piso_m2, no_util, factor)` es la única definición de la capacidad útil y la usan `plantas.libre` y `motor`. Nueva función `huellas_m2(env, pisos)`. **La firma cambió** (antes recibía `env, piso`). | 5 |
| `m3_programa/plantas.py` | `libre()` usa `capacidad_util_m2`. | 5 |
| `m3_programa/modelos.py` | `es_en_todas`, `dependencias_de` y `POR_DEFECTO_ESPACIO` son compartidos con la validación. `Catalogo.valor_par` precalcula el valor de cada par. `Modelos` y `desde_dicts(...)` construyen todo a partir de los dicts validados. | 4, 8, 10 |
| `m3_programa/validacion.py` | `validar_catalogo` se partió en `_parametros`, `_norma`, `_espacio`, `_norma_del_espacio` y `_relaciones`, en el mismo orden de fallas. | 7, 8 |
| `m3_programa/aplicacion.py` (nuevo) | Caso de uso `ejecutar(almacen, proyecto, generado) -> Resultado`: lee por el puerto, resuelve el perfil, calcula los hashes, llama al núcleo y escribe. No toca el disco ni el reloj. | 3 |
| `m3_programa/__main__.py` | Queda como adaptador fino: `AlmacenLocal`, la hora y la impresión del resumen. Se comporta igual que antes. | 3 |
| `comun/almacen.py` (nuevo) | Puerto `Almacen` (`leer`, `existe`, `escribir`), `AlmacenLocal` y `unir(carpeta, nombre)`. | 3 |
| `comun/meta.py` | Nueva función `entradas_desde(archivos, crudos)`. La API anterior no cambia. | 3 |
| Pruebas | Nuevos `test_aplicacion.py` (almacén en memoria igual al CLI, sin I/O, perfil inexistente), `test_comun_almacen.py` y `test_completa_igual_a_la_ingenua` (25 catálogos al azar) en `test_mochila.py`. Se ajustaron 3 pruebas a la nueva firma de `capacidad_util_m2`. | — |
| `tests/m3_programa/regresion_variantes.py` (nuevo) | Script de regresión con las 26 variantes. Pytest no lo recoge porque no empieza con `test_`. | — |
| READMEs | Las tres capas (adaptador, caso de uso y núcleo), la tabla de archivos y la búsqueda completa. Corregí la fórmula del tope del brief, que estaba desactualizada: es (`tope_construida_m2` − no útil) × factor. | — |

## Descartado (decisión del crítico, que comparto)

- **9. Índices en `plantas.py`** (sets de tipos, índice piso → tipos y `necesidad_bloque` guardada): el
  beneficio es bajo y hay riesgo en el desempate por orden de inserción.
- **11. `CSafeLoader`**: ahorra unos 30 ms solo en el arranque en frío y crea diferencias entre entornos.
  **Nunca** usar `CSafeDumper`, porque cambia los bytes de salida.
- **12. Partir `Caso` en viable y no viable**: obliga a tocar la salida y las pruebas para ganar poco.
- No hice el cálculo incremental del puntaje: cambia el orden de la suma antes del `round(…, 9)`.

## Cómo verificar

```bash
source .venv/bin/activate
python -m pytest -q                                     # 86 passed
python -m programa_34.m3_programa proyectos/ejemplo     # solo cambia meta.generado
git stash && PYTHONPATH=. python tests/m3_programa/regresion_variantes.py /tmp/antes && git stash pop
PYTHONPATH=. python tests/m3_programa/regresion_variantes.py /tmp/despues && diff -r /tmp/antes /tmp/despues
```

(El `git stash` solo funciona mientras los cambios no estén confirmados. Después, comparar contra `main` con `git worktree add`.)

## Siguientes pasos

1. Revisar el diff y confirmar en `m3-refactor` (`git add -A && git commit`). Después, `push` y unir a `main`.
2. **Coordinar con el módulo 4.** Las tareas en la nube trabajan en `m4-variantes` (sale de `main` + handoff).
   El módulo 4 no importa `m3_programa`, así que no debería haber conflictos de código. Además puede usar
   `comun/almacen.py` y `entradas_desde` para su propio `aplicacion.py`. Unir el refactor a `main` antes
   o después de `m4-variantes`. Si es después, rebasar `m4-variantes`.
3. **Adaptador de Lambda** (sigue fuera de alcance hasta que se pida): `AlmacenS3(bucket)` con
   `leer`, `existe` y `escribir` (unas 15 líneas con boto3), más un handler que saque `proyecto` de la
   clave S3 del evento y llame a `aplicacion.ejecutar(AlmacenS3(...), proyecto, ahora())`.
4. Pendientes que ya venían de `doc/reporte_m3.md`: validar `meta.esquema` de las entradas, el chequeo de
   forma solo por ancho y el adaptador del módulo 7 para `recalibrar`.

## Notas

- El `.venv` local usa **Python 3.11** aunque el proyecto pide 3.12. Funciona, pero conviene recrearlo
  con `python3.12 -m venv .venv`.
- Al empezar esta sesión la copia local estaba en `m4-variantes`. La rama `m3-refactor` se creó desde `main`.
