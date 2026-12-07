# Reporte del módulo 4 (Variantes)

Rama `m4-variantes`, 2026-12-07 (sesión automática programada, sin supervisión).

**Estado general:** listo para revisar. Etapas 1 a 6 y la revisión final hechas. Las pruebas pasan
(109 de 109: 55 del módulo 3 y 54 del módulo 4). No se tocó `main`, no se hizo merge ni se abrió pull request.

## Qué se hizo

| Etapa | Contenido | Commit |
|---|---|---|
| 1 | `modelos.py`, `validacion.py`; networkx==3.6.1 en `requirements.txt` y `pyproject.toml` | `a9739a5` |
| 2 | `grafo.py` (etiqueta, `clave_grafo`, `isomorfos`), deduplicación de programas | `1f277d7` |
| 3 | Fusiones (D1, D2, D3) y combinación de alternativas | `1ff37b2` |
| 4 | Intercambios (D6, D6b) | `6b5e0c7` |
| 5 | Implantación, deduplicación global, selección de máxima diversidad | `4d5fc2a` |
| 6 | `motor.py`, `salida.py`, CLI, README, `proyectos/ejemplo/04_variantes.yaml` y este reporte | `8d9d411` |
| Revisión final | Diseño contra código, determinismo del CLI, conteos del ejemplo; sin correcciones | commit de la revisión |

## Verificación de la revisión final

| Regla | Resultado | Cómo |
|---|---|---|
| Mismos bytes en dos corridas | Cumple | Dos corridas del CLI con `--generado 2026-12-07T00:00:00Z` comparadas con `cmp`; sin `--generado` solo cambia `meta.generado` |
| 24 variantes, 4 por programa, sin duplicados | Cumple | Salida del CLI y `test_ejemplo_24_variantes_sin_duplicados` |
| Cada ópt/máx con sus 4 grafos e implantaciones variadas | Cumple | Tabla de abajo y `test_diversidad_opt_y_max` |
| Sin ids del catálogo en el código | Cumple | `test_codigo_no_conoce_ids` y grep de todos los ids (tampoco aparecen en comentarios) |
| Solo el CLI hace I/O | Cumple | `test_nucleo_sin_io` |
| Nada de AWS; dependencias | Cumple | Solo `pyyaml`, `pytest` y `networkx==3.6.1` |

## Resultado del ejemplo

`python -m programa_34.m4_variantes proyectos/ejemplo`:

```
resumen: {programas: 6, candidatos: 80, variantes: 24, duplicados: 0, descartadas: 0}
```

Coincide con el handoff: 80 candidatos (4 + 8 + 8 + 12 + 24 + 24), 24 variantes (4 por programa), sin
duplicados ni descartadas. Cada programa ópt/máx tiene sus 4 grafos; los mín tienen sus 2 grafos con 2
implantaciones cada uno.

| Variante | Grafo | social_hacia | escalera | clave_grafo |
|---|---|---|---|---|
| familia_tipo-p2-max-v1 | base | via | frontal | e8400a63d2c6 |
| familia_tipo-p2-max-v2 | great_room+sala_comedor | fondo | central | 5c37da9d46ac |
| familia_tipo-p2-max-v3 | great_room | via | lateral | bca31e98d9ee |
| familia_tipo-p2-max-v4 | sala_comedor | fondo | frontal | 13addd16173a |
| familia_tipo-p1-max-v1 | base | via | — | 231dc10d132a |
| familia_tipo-p1-max-v2 | great_room+sala_comedor | fondo | — | 7b908b636db7 |
| familia_tipo-p1-max-v3 | great_room | via | — | 6450000b13b7 |
| familia_tipo-p1-max-v4 | sala_comedor | fondo | — | b9ba215e8266 |
| familia_tipo-p2-opt-v1 | base | via | frontal | 061c1d01bce2 |
| familia_tipo-p2-opt-v2 | great_room+sala_comedor | fondo | central | f2f12f3fe038 |
| familia_tipo-p2-opt-v3 | great_room | via | lateral | 8e98821ad41e |
| familia_tipo-p2-opt-v4 | sala_comedor | fondo | frontal | f018585b19ad |
| familia_tipo-p1-opt-v1 | base | via | — | d0136e806274 |
| familia_tipo-p1-opt-v2 | great_room+sala_comedor | fondo | — | e43f3c1974df |
| familia_tipo-p1-opt-v3 | great_room | via | — | 04822f260447 |
| familia_tipo-p1-opt-v4 | sala_comedor | fondo | — | b054cb0d556c |
| familia_tipo-p2-min-v1 | base | via | frontal | 668927c2f3f7 |
| familia_tipo-p2-min-v2 | sala_comedor | fondo | central | 0b34999ddba6 |
| familia_tipo-p2-min-v3 | base | fondo | lateral | 668927c2f3f7 |
| familia_tipo-p2-min-v4 | sala_comedor | via | lateral | 0b34999ddba6 |
| familia_tipo-p1-min-v1 | base | via | — | 45ddaee62b55 |
| familia_tipo-p1-min-v2 | sala_comedor | fondo | — | dc0c481764f3 |
| familia_tipo-p1-min-v3 | base | fondo | — | 45ddaee62b55 |
| familia_tipo-p1-min-v4 | sala_comedor | via | — | dc0c481764f3 |

## Pruebas del handoff

| Prueba | Dónde |
|---|---|
| Dos programas iguales → una serie y un `duplicado` | `test_m4_grafo::test_dos_programas_iguales_dejan_uno`, `test_m4_motor::test_programas_iguales_una_sola_serie` |
| Colisión de hash sin isomorfismo no es duplicado | `test_m4_grafo::test_colision_de_hash_sin_isomorfismo`, `test_m4_seleccion::test_colision_de_hash_en_candidatos` |
| Fusión conserva área y relaciones externas | `test_m4_fusiones::test_fusion_conserva_area_y_relaciones_externas` |
| D1, D2, D3 a `descartadas` | `test_m4_fusiones::test_d1_*`, `test_d2_*`, `test_d3_*` |
| Intercambio con `teletrabajo: 1`, factor de escala y sus 4 descartes | `test_m4_intercambios.py` (programa sintético) |
| La escalera no combina con 1 piso | `test_m4_seleccion::test_implantacion_segun_pisos` |
| `n_max` y la deduplicación global no quita cupos | `test_m4_seleccion::test_n_max_nunca_se_pasa`, `test_dedup_global_no_quita_cupos`, `test_gana_el_de_menos_cambios` |
| Diversidad en ópt/máx | `test_m4_seleccion::test_ejemplo_cuentas_y_diversidad`, `test_m4_motor::test_diversidad_opt_y_max` |
| Determinismo (mismos bytes) y núcleo sin I/O | `test_m4_motor::test_determinista_y_puro`, `test_cli_dos_corridas_bytes_identicos`, `test_nucleo_sin_io` |
| El código no conoce ids | `test_m4_motor::test_codigo_no_conoce_ids` (ids de espacios, de fusiones y valores de implantación, y "california") |
| Ejemplo: 24 variantes, 4 por programa, sin duplicados | `test_m4_motor::test_ejemplo_24_variantes_sin_duplicados` |

## Decisiones menores tomadas

1. **Selección (contradicción en el handoff).** El voraz D5 puro con desempate canónico deja fuera un grafo:
   en p1-ópt, el tercer paso empata en distancia 1 y gana `base·fondo` antes que great_room o sala_comedor.
   Eso choca con la propiedad que pide probar el handoff ("todos los grafos presentes si caben"). Criterio
   usado en cada paso: 1) grafo aún no elegido, 2) mayor distancia mínima, 3) mayor suma de distancias,
   4) orden canónico. Sigue siendo determinista y farthest-point dentro de cada grupo.
2. Una alternativa que **no aplica** porque falta un tipo (great_room en los mín, intercambios en el ejemplo)
   no se reporta; solo va a `descartadas` la que viola una regla. Así el ejemplo da `descartadas: 0`.
3. En una combinación se aplican primero los intercambios y luego las fusiones, y `cambios` se escribe en ese
   orden para que el módulo 5 pueda reproducir la variante. Si las alternativas pasan solas pero la combinación
   falla, va a `descartadas` como `alternativa: "a+b"`.
4. Ids de intercambio en `descartadas`: `"<de>-><a>"`. Candidatos duplicados: `<programa>-c<n>` (posición
   canónica); `igual_a` usa el id `-vN` del conservado si quedó elegido.
5. Intercambios: `alta` solo se exige con 2 pisos o más (en el módulo 3 es preferida); un tipo nuevo con
   `misma_planta_que` debe quedar en el piso de ese tipo; uno con `planta: todas` no se intercambia; si el tipo
   de origen tiene varias unidades, se descarta; `planta_si` se ignora (el módulo 4 no lee el brief).
6. Fusiones: si el id `<en>_1` ya existe, se descarta.
7. Implantación: un parámetro cuyo nombre es un tipo del catálogo solo varía si el programa tiene ese tipo en
   varios pisos (así el código no nombra la escalera); si no, vale `null`.
8. El área de la etiqueta se redondea al múltiplo de 0,5 más cercano con la mitad hacia arriba.
9. La validación exige además el mismo `perfil` en el 03 y en el catálogo, y que cada `tipo` exista en el catálogo.
10. Las pruebas del módulo 4 se llaman `test_m4_*.py` y la ayuda común `apoyo_m4.py`, para no chocar con los
    nombres del módulo 3 (las carpetas de pruebas no son paquetes).

## Pendientes

- Revisión del usuario y merge de `m4-variantes` a `main` (no se hizo).
- Trabajo futuro del handoff (no hecho a propósito): exportar diagramas de burbujas, implantación con criterio
  solar y filtrar implantaciones por el ancho del lote.
- Con el ejemplo los intercambios nunca aplican; solo están probados con datos sintéticos.
