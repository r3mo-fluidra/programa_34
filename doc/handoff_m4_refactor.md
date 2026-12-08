# Handoff: optimización y modularización de los módulos 3 y 4

Fecha: 2026-12-07. Detalle del refactor y de B1–B4. **Para retomar, empezar por `doc/handoff_siguiente.md`.**
El detalle del refactor del módulo 3 está en `doc/handoff_m3_refactor.md`.

## Dónde está cada cosa

| Rama | Contenido | Estado |
|---|---|---|
| `main` | Módulo 3 original | Sin cambios |
| `m4-variantes` | Módulo 4 completo (hecho por las tareas en la nube; reporte en `doc/reporte_m4.md`) | Igual que `origin/m4-variantes` (`684f2b6`) |
| `m3-refactor` | Refactor del módulo 3 (`0e6791c`) | Commit local, **sin push** |
| `m4-refactor` | `m4-variantes` + merge de `m3-refactor` (`7d4eb5a`) + refactor del módulo 4 + B1–B4 + `alternativa` | Commit local, **sin push** |

`m4-refactor` tiene todo junto. Lo natural es unir solo esta rama a `main`, porque ya incluye `m3-refactor` y `m4-variantes`.

## Estado

- Pasan 154 pruebas (había 109 en `m4-variantes`).
- **El refactor no cambió la salida** (antes de corregir B1–B4): `04_variantes.yaml` salía idéntico byte a byte en 83 corridas: las 26 salidas
  de variantes del módulo 3 como entrada, combinadas con 9 catálogos (`n_max` 2 y 9, redondeo 2 y 50,
  sin alternativas, sin implantación, más fusiones, más intercambios). Incluye 9 corridas con programas
  duplicados y muchas con descartadas.
- `03_programa.yaml` sigue igual en las 26 variantes del módulo 3.
- Los mensajes de validación salen iguales: 77 fallas del módulo 4 y 37 del módulo 3, mismo texto y mismo orden.
- El núcleo del módulo 4 bajó de 3,6 a 3,1 ms. Ya era rápido: este refactor gana sobre todo en estructura.

## Qué se cambió en el módulo 4 (propuestas del crítico)

| Propuesta | Cambio |
|---|---|
| 1 | `m4_variantes/aplicacion.py` (nuevo): `ejecutar(almacen, proyecto, generado) -> Resultado(destino, variantes)` por el puerto `Almacen`. El CLI queda fino. Nuevos en `comun`: `cli.py` (`relativa`, `ahora`) y `perfil.py` (`perfil_de`, `ruta_perfil`, `exigir_archivos`), que usan los CLI y los casos de uso de **los dos** módulos. |
| 3 | El grafo base y su clave del paso 1 se reutilizan en `candidatos_de_programa(..., base=(g, k))`: un hash menos por programa. |
| 4 | `grafos_de_programa` se partió en `_compatibles`, `_aplicar_combinacion` y `_fila_descartada`. Las alternativas solas ya no se aplican dos veces. |
| 5 | `aplicar_intercambio` se partió en `_reemplazable`, `_espacio_intercambiado` y `_relaciones_intercambio`, y `aplicar_fusion` en `_relaciones_fusion`. Las lambdas se reemplazaron por `_Alternativa.regla` más `_aplicar(...)`. |
| 6 | `pisos_de`, `texto_planta`, `planta_yaml` y `Espacio.pisos` quedaron en `modelos.py`, y se quitaron las copias de `alternativas.py` y `grafo.py`. |
| 7 | `comun/validacion.py` (nuevo): `ZONAS`, `PASOS`, `PLANTAS`, `RELACIONES`, `es_numero`, `es_entero` y `es_texto`, compartidos por los dos módulos. En el módulo 4, `_relacion_valida`, `_validar_plantas`, `_validar_relaciones` y `_validar_un_programa`. |
| 8 | `seleccion.py` se dividió: `candidatos.py` (nuevo) tiene `Candidato` y `candidatos_de_programa`; `motor.py` tiene `Resultado` y `generar` (las pruebas importan `generar` desde `motor`); `id_variante` pasó a `modelos.py`. Los candidatos se agrupan por programa una sola vez, sin el filtro O(P·N). |
| 9 | Se quitaron `Catalogo.relaciones` y `relacion()`, que no se usaban. |

Pruebas y herramientas nuevas:
- `tests/m4_variantes/test_m4_aplicacion.py`: almacén en memoria igual que el CLI, sin I/O y sin `03_programa.yaml`.
- `tests/m4_variantes/regresion_variantes.py`: script de regresión. Pytest no lo recoge.

**No se hicieron:**
- 2 (`CSafeLoader`): así se decidió también en el módulo 3, para no crear diferencias entre entornos. Ahorraría unos 30 ms por corrida en frío.
- 10, 11 y 12: el mismo crítico los desaconsejó por el riesgo de cambiar los desempates a cambio de poca ganancia.

## Bugs B1 a B4: corregidos

Las soluciones las propuse yo y las revisó un crítico; adopté sus ajustes. Diseño actualizado en
`doc/handoff_modulo4.md` (D1–D3 y duplicados) y en `programa_34/m4_variantes/README.md`.

| Bug | Corrección |
|---|---|
| B1 | Las partes de una fusión deben coincidir en `computa_util`: lo valida el catálogo (`validacion._validar_alternativas`) y, en ejecución, la fusión se descarta con "mezcla espacios útiles y no útiles". `_aplicar` llama a `comprobar_util` después de cada fusión como salvaguarda. |
| B2 | En el catálogo, el `en` de una fusión no puede ser un tipo de `espacios` ni repetirse. En ejecución, el intercambio se descarta si `<a>_1` ya existe. |
| B3 | `Espacio.cubre` y `tipos_cubiertos`: el espacio fusionado cumple el papel de lo que absorbe, y el cambio de fusión gana `cubre: [tipos]`. `comprobar_dependencias(estado, catalogo)` revisa `requiere` y `misma_planta_que` de todo el estado después de cada alternativa (en `_aplicar`). D6b y el `requiere` del tipo nuevo cuentan los tipos cubiertos. |
| B4 | `igual_a` es siempre el id de candidato `-cN`, y el campo nuevo `igual_a_variante` da `-vN` o `null`. |

Efecto en la salida:
- `cubre` aparece en las filas de fusión. En el ejemplo, 20 líneas de `04_variantes.yaml`; en la regresión, 71 de las 83 corridas.
- Fuera de `cubre`, ninguna corrida cambió: no hubo descartes nuevos.
- `igual_a_variante` solo aparece cuando hay duplicados de candidatos (ninguno en el ejemplo).
- `variantes@1` no sube de versión porque aún no está en `main`.

Pruebas: `tests/m4_variantes/test_m4_bugs.py` (11). Comprobé que cada corrección tiene al menos una prueba que falla
si se quita. Total: 154 pruebas.

Recomendación del crítico, implementada después: cada fila de `cambios` empieza con `alternativa: <id del catálogo>`
(`<fusiones[].id>` o `"<de>-><a>"`), para que el módulo 5 no tenga que deducir el tipo de `great_room_1` desde su id.

## Cómo verificar

```bash
source .venv/bin/activate            # Python 3.11 hoy; el proyecto pide 3.12 (recrearlo)
pip install -r requirements.txt      # incluye networkx==3.6.1
python -m pytest -q                  # 154 passed
python -m programa_34.m3_programa proyectos/ejemplo   # solo cambia meta.generado
python -m programa_34.m4_variantes proyectos/ejemplo  # 80 candidatos, 24 variantes
# Regresión contra m4-variantes (el original):
git worktree add /tmp/m4_orig m4-variantes
cp tests/m3_programa/regresion_variantes.py tests/m4_variantes/regresion_variantes.py /tmp/
#   (copiarlos dentro del worktree, en las mismas rutas, y correr desde allí y desde aquí con PYTHONPATH=.)
diff -r /tmp/antes /tmp/despues
```

## Siguientes pasos

1. Subir las ramas y unir a `main`, ya sea solo `m4-refactor` o, si se prefiere historia por partes, primero `m3-refactor` y luego `m4-refactor`.
2. Pendiente desde antes: el adaptador de Lambda (`AlmacenS3` y los handlers de los módulos 3 y 4). Queda fuera de alcance hasta que se pida.
