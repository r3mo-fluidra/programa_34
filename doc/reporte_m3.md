# Reporte del módulo 3 (Programa)

Rama `m3-programa`, revisión del 2026-12-07 (sesión automática de la mañana, sin supervisión).

**Estado general:** listo para revisar. Las 6 etapas están hechas, las pruebas pasan (54 de 54) y los 6 casos
coinciden con la tabla del handoff. En esta revisión agregué `recalibrar` con `test_recalibrar` (faltaba) y una
prueba de que el núcleo no hace I/O.

## Qué hizo cada sesión

| Sesión | Trabajo | Commits |
|---|---|---|
| Madrugada | Etapas 1 a 6 y el primer reporte | `9b4bf43`, `da9cc60`, `3eee799`, `5bf7860`, `1c02ce2`, `352d6f7`, `dfe9da6` |
| Revisión (esta) | Verificación completa, `recalibrar.py` y su prueba, `test_nucleo_sin_io`, README y este reporte | `3a5b886` y el commit de este reporte |

No se tocó `main`, no se hizo merge y no se abrió ningún pull request.

## Resultado de pytest

Python 3.12.3, `pyyaml` y `pytest` desde `requirements.txt`:

```
$ python -m pytest -q
54 passed in 0.60s
```

**54 pasan, 0 fallan.** Antes de esta revisión eran 51; las 3 nuevas son `test_recalibrar`,
`test_recalibrar_sin_cambios_no_agrega_historial` y `test_nucleo_sin_io`.

`python -m programa_34.m3_programa proyectos/ejemplo` corre sin errores y regenera
`proyectos/ejemplo/03_programa.yaml`. Comparado con el archivo del repo, solo cambia `meta.generado`.

## Los 6 casos: obtenidos contra esperados

Perfil california, brief `familia_tipo`, lote de 50 × 100 ft. Áreas en m², tolerancia 0,1 m².
Formato de cada celda: esperado / obtenido.

| Caso | Útil | Garaje | Construida | FAR (sin garaje) | Opcionales elegidos | ¿Coincide? |
|---|---|---|---|---|---|---|
| p1 min | 80,5 / 80,5 | 36 / 36,0 | 134,2 / 134,2 | 98,2 / 98,2 | — | Sí |
| p1 opt | 125,2 / 125,2 | 40 / 40,0 | 192,7 / 192,7 | 152,7 / 152,7 | medio_bano, vestier, sala_familiar | Sí |
| p1 max | 132,0 / 132,0 | 48 / 48,0 | 209,0 / 209,0 | 161,0 / 161,0 | + despensa, closet_abrigos, closet_blancos | Sí (t = 0,385; sala 18,6) |
| p2 min | 93,3 / 93,3 | 36 / 36,0 | 153,4 / 153,4 | 117,4 / 117,4 | — | Sí |
| p2 opt | 136,2 / 136,2 | 40 / 40,0 | 211,3 / 211,3 | 171,3 / 171,3 | vestier, sala_familiar | Sí |
| p2 max | 206,9 / 206,9 | 48 / 48,0 | 308,3 / 308,3 | 260,3 / 260,3 | + loft, despensa, closet_abrigos, closet_blancos | Sí (FAR ≤ 278,7) |

Como no hubo diferencias, no tuve que decidir entre el código y la tabla. También se cumple lo que dice la tabla
en las notas: en 2 pisos la lavandería va al piso 2 y el cuarto de máquinas al 1.

## Reglas verificadas

| Regla | Resultado | Cómo lo verifiqué |
|---|---|---|
| Los 6 casos coinciden con la tabla (±0,1 m²) | Cumple | Corrida del CLI y `test_valores_esperados_del_ejemplo` |
| Sin ids de espacios en `programa_34/` | Cumple | Con grep solo aparecen `ancho_escalera_m` y `escalera_cuenta_ic`, que son nombres de campos del esquema y no ids, y 3 comentarios de ejemplo. `test_codigo_no_conoce_ids` busca todos los ids del catálogo |
| Sin valores fijos de California | Cumple | El perfil sale de `brief.perfil` y los datos de `datos/perfiles/<perfil>/`. Con grep no aparecen `california`, el factor 0,82, las medidas del lote ni 278,7 |
| Solo `__main__.py` lee y escribe archivos | Cumple | Grep de `open`, `read_bytes`, `write_bytes` y `datetime`, más la nueva prueba `test_nucleo_sin_io` |
| Dos corridas con el mismo `generado` dan bytes idénticos | Cumple | Dos corridas con `--generado 2026-12-07T00:00:00Z` comparadas con `cmp`, más `test_cli_dos_corridas_bytes_identicos` |
| Nada de AWS; solo `pyyaml` y `pytest` | Cumple | `requirements.txt` y `pyproject.toml` solo los listan; no hay `boto3`, Lambda ni CDK |
| Convenciones de salida | Cumple | `meta` con `sha256_12` por entrada, comentario "No editar a mano", unidades en los nombres (`_m2`, `_m`, `_pct`), ids `<tipo>_<n>` y YAML sin anclas (el volcador ignora alias). Los campos sin sufijo de unidad (`puntaje`, `factor_util`, `fraccion_reparto`) no tienen unidad |
| Pruebas por etapa | Cumple | `test_validacion`, `test_etapa2`, `test_plantas`, `test_mochila`, `test_reparto`, `test_motor` y `test_comun` |
| Pruebas por crítica | Cumple (después de corregir) | `test_pisos_*`, `test_ancho`, `test_banda_calculada`, `test_haz_vence_a_voraz`, `test_reparto_sobrante_*` y **`test_recalibrar`, que faltaba y agregué** |
| El haz vence al voraz | Cumple | `test_haz_vence_a_voraz`, con un catálogo sintético |
| Un lote de 3,2 m falla por geometría | Cumple | `test_ancho` y `test_ancho_lote_angosto_falla_por_geometria` |

## Decisiones tomadas sin consultar

Las tomó la sesión de madrugada (detalle en `programa_34/m3_programa/README.md`):

1. **Redondeo del reparto.** Cada espacio se redondea hacia abajo a 0,1 m² y el residuo se devuelve en pasos de
   0,1 a los de mayor resto. Si solo se redondeara hacia abajo, p1 max daría 131,2 en vez de 132,0. Ningún piso
   pasa su capacidad.
2. **Bloques `misma_planta_que`.** El dormitorio principal, su baño y el vestier se ubican juntos. Si no, el
   dormitorio podía quedar en un piso donde el baño no cabe.
3. Las unidades del mismo tipo van en el mismo piso (por ejemplo, los 2 dormitorios y los 2 garajes).
4. La factibilidad de la mochila se calcula con las áreas mínimas.
5. **Puntaje y desempate.** Puntaje = Σ prioridad × cantidad + `peso_afinidad` × Σ relaciones. Si hay empate,
   gana la lista de ids menor.
6. El haz devuelve el mejor estado que vio. Con `ancho_haz: 1` se comporta como el voraz.
7. **Banda.** La escalera cuenta su mínimo por piso y lo no útil no entra.
8. Si el garaje del nivel no cabe, el caso sale no viable con motivo `plantas`.
9. **FAR.** Se reporta en el campo `computable_m2`, que respeta `parqueadero_cuenta_ic` y `escalera_cuenta_ic`.
10. **Campos extra en `programa@3`.** `brief`, `opcionales_elegidos`, `puntaje`, `factor_util`,
    `fraccion_reparto` y `tope_util_m2` (antes `presupuesto_util_m2`); por espacio, `paso`, `computa_util` y `cuenta_como`.
11. **`forzar` y `excluir`.** `forzar` no pasa por encima de `existe_desde_pisos` (da una advertencia).
    `excluir` también quita lo que depende del espacio excluido.
12. Si un piso no tiene polígono, se usa `poligono_edificable_m`, y si tampoco existe, `huella_max_m2`.
13. `presupuesto_construida_m2` en el brief es error: el campo se renombró a `tope_construida_m2` en `brief@3`.
14. pytest corre sin caché (`-p no:cacheprovider`).

Las tomé yo en esta revisión:

15. **`recalibrar` en el módulo 3.** Está en `programa_34/m3_programa/recalibrar.py`, como dice el handoff: es una
    función pura y escribir el archivo le toca al módulo 7. Firma: `recalibrar(factores, mediciones, fecha) -> dict`.
    Recibe una fila por planta que pasó, promedia por número de pisos, redondea a 0,001, marca el piso con
    `fuente: calibrado` y no agrega historial si un campo no cambia.
16. **`test_nucleo_sin_io`.** Durante `generar_programa`, la prueba hace fallar cualquier intento de `open` o de
    leer o escribir un `Path`.

## Pendientes y riesgos

- **Tope del brief: resuelto el 2026-12-07.** Ahora es (`tope_construida_m2` − no útil) × factor, y el campo de salida se llama `tope_util_m2`.
- **El haz no se prueba con el ejemplo.** El ejemplo tiene a lo más 6 opcionales, así que siempre usa la búsqueda
  completa. El haz solo se prueba con el caso sintético.
- No se valida `meta.esquema` de las entradas (por ejemplo, exigir `brief@3` y `catalogo@2`).
- El chequeo de forma solo mira el ancho. El fondo del lote y los polígonos irregulares quedan para el módulo 5.
- El adaptador del módulo 7 que use `recalibrar` y escriba `factores.yaml` todavía no existe.
- **Fuera de alcance, como acordamos.** El handler de Lambda, el almacén S3, SQS y CDK, y la prueba del handler
  con almacén local.

## Limpieza del código (2026-12-07, revisión en local)

Sin cambios de comportamiento: `03_programa.yaml` sale idéntico byte a byte en el ejemplo y en 5 variantes del brief, y pasan 55 pruebas (se agregó `test_cli_perfil_inexistente`).

- `plantas.asignar` se dividió en una clase `_Asignador` con un método por grupo de planta; el código que ubica un espacio junto a su referencia ya no está repetido.
- La capacidad usa un solo concepto: (huella del piso − área no útil) × factor. `asignar` recibe la huella, no "huella × factor".
- `resolver_caso` se dividió en funciones con nombre (`_elegibles_por_nivel`, `_banda`, `_topes`, `_computable_m2`, `_advertencia_parqueaderos`, `_motivo_no_viable`); los topes se calculan en un solo lugar.
- `verificador` pasó de `plantas.py` a `motor.py` (sin importación circular) y siempre recibe una función de tope.
- El área de lo fijo se decide en un solo lugar (`Pieza.area_asignacion_m2`); `_dependientes` reemplaza el bucle de `excluir`.
- Constantes comunes en `modelos.py`: `EPS`, `TOL_REDONDEO`, `ROL_PARQUEADERO` y la función `por_piso`.
- El CLI reporta un perfil inexistente como error de validación (código 2), igual que los demás errores.

## Cómo correrlo en local

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest
python -m programa_34.m3_programa proyectos/ejemplo
# para comparar corridas byte a byte:
python -m programa_34.m3_programa proyectos/ejemplo --generado 2026-12-07T00:00:00Z
```
