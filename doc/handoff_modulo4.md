# Handoff: módulo 4 (Variantes)

Estado al 2026-12-07. **El diseño está aprobado por el usuario** (todas las decisiones de abajo están cerradas). Todavía no hay código del módulo 4.
Con el usuario se trabaja en español y por etapas.

## Dónde estamos

- Repo `r3mo-fluidra/programa_34`. El módulo 3 está terminado y unido a `main` (commit `23a7b13`).
- El trabajo del módulo 4 va en la rama **`m4-variantes`**, nunca en `main`.
- El módulo 3 escribe `proyectos/ejemplo/03_programa.yaml` (esquema `programa@3`). Ese archivo es la entrada principal del módulo 4.
- Documentos que hay que leer antes de empezar:
  - `doc/Workflow de diseño de planta arquitectónica fase de análisis v2.pdf`, págs. 8–9: especificación original del módulo 4.
  - `doc/handoff_modulo3.md`: decisiones del proyecto que también aplican aquí (perfiles, convenciones, arquitectura).
  - `doc/reporte_m3.md`: cómo quedó el módulo 3. Sirve de modelo para `doc/reporte_m4.md`.
  - `programa_34/m3_programa/`: sirve de modelo de estilo (estructura, validación, CLI, pruebas). **No se importa.**
  - `programa_34/m4_variantes/README.md`: resumen del módulo 4.
- Dependencias: Python 3.12, `pyyaml`, `pytest` y **`networkx==3.6.1` (versión fija)**. Hay que agregar networkx a `requirements.txt` y a `pyproject.toml`.

## Qué debe hacer el módulo 4 (según el PDF)

Crea opciones distintas a partir de cada programa viable y elimina las repetidas, para que el módulo 5 no distribuya dos veces lo mismo.

1. **Eliminar programas idénticos.** La clave es `networkx.weisfeiler_lehman_graph_hash` sobre el grafo del programa, con tipo, área redondeada a 0,5 m² y planta como atributos.
2. **Aplicar las alternativas.** Una fusión contrae nodos: suma las áreas y une las relaciones. Un intercambio reemplaza un tipo por otro.
3. **Combinar con la implantación:** zona social hacia la vía o hacia el fondo; escalera frontal, central o lateral.
4. **Volver a deduplicar** y quedarse con `n_max` variantes por programa.

Los espacios de cada variante no se copian: solo se guardan los `cambios` respecto al programa de origen.

## Reglas heredadas del proyecto (no se discuten)

- **Módulo independiente:** lee YAML y escribe un solo YAML (`04_variantes.yaml`). No importa código de `m3_programa`. Puede usar `programa_34/comun/` (yaml_io, meta, errores).
- **Núcleo puro y determinista:** solo el CLI (`python -m programa_34.m4_variantes proyectos/<id>`) lee y escribe archivos. `generado` y los `sha256_12` los calcula el CLI. Mismas entradas, mismos bytes.
- **El código no conoce ids de espacios.** La escalera se reconoce porque su `planta` es una lista de pisos (en el catálogo, `planta: todas`). Las fusiones, los intercambios y la implantación salen de la sección `alternativas` del catálogo.
- **Perfil:** el campo `perfil` de `03_programa.yaml` elige `datos/perfiles/<perfil>/catalogo_espacios.yaml`. Hoy solo existe `california`.
- **Convenciones:** `meta` con `sha256_12` de cada entrada, comentario "No editar a mano", unidades en el nombre del campo, español y snake_case, ids `<tipo>_<n>`, YAML sin anclas. La validación junta todos los errores, con archivo, campo y qué se esperaba.
- Nada de AWS por ahora: ni Lambda, ni S3, ni CDK.
- Solo el brief `familia_tipo` hasta comprobar que el módulo funciona con él.

## Entradas

| Entrada | Qué se usa |
|---|---|
| `proyectos/<id>/03_programa.yaml` | `perfil`, y de cada programa con `viable: true`: `id`, `pisos`, `nivel`, `puntaje`, `tope_util_m2`, `util_m2`, `plantas` (con `util_m2` y `capacidad_util_m2`), `espacios` y `relaciones` |
| `datos/perfiles/<perfil>/catalogo_espacios.yaml` | `alternativas` (`n_max`, `redondeo_area_hash_m2`, `fusiones`, `intercambios`, `implantacion`), y `espacios` y `relaciones` para los datos del tipo que entra en un intercambio |

## Lo que muestra el ejemplo

| Programa | Puntaje | Fusiones posibles | Intercambios | Implantaciones | Candidatos |
|---|---|---|---|---|---|
| p1 mín | 127,5 | sala_comedor | — | 2 | 2 grafos × 2 = 4 |
| p1 ópt | 152,5 | great_room, sala_comedor | — | 2 | 4 grafos × 2 = 8 |
| p1 máx | 166,0 | great_room, sala_comedor | — | 2 | 8 |
| p2 mín | 147,5 | sala_comedor | — | 6 | 2 × 6 = 12 |
| p2 ópt | 164,0 | great_room, sala_comedor | — | 6 | 4 × 6 = 24 |
| p2 máx | 181,0 | great_room, sala_comedor | — | 6 | 24 |

- Los 4 grafos son: base, great_room, sala_comedor y las dos fusiones juntas (no comparten tipos).
- En total hay **80 candidatos**. Con `n_max: 4` quedan **24 variantes**.
- **Los intercambios no aplican al ejemplo:** familia_tipo no tiene estudio ni dorm_huespedes. Se prueban con datos sintéticos (`teletrabajo: 1`).
- **No se esperan duplicados entre programas en el ejemplo.** La prueba de duplicados se hace con datos sintéticos.
- Las áreas de p1-máx están recalibradas por el módulo 3 (p. ej. sala 18,6 m²): no son las del catálogo.

## Decisiones aprobadas (2026-12-07)

### Fusiones
- **D1.** Solo se fusionan espacios del mismo piso. Si no, la fusión va a `descartadas` con su motivo.
- **D2.** Solo se aplica si cada tipo de la fusión tiene exactamente una unidad en el programa. Si no, va a `descartadas`.
- **D3. Relaciones:** las relaciones internas de la fusión desaparecen. Las externas pasan al espacio fusionado. Si las partes tienen relaciones distintas con un mismo vecino:
  - directa contra negativa → **la fusión se descarta** con motivo "relaciones en conflicto";
  - directa contra indirecta → gana directa; negativa contra indirecta → gana negativa.
- **Datos del espacio fusionado:** `area_m2` = suma de las partes; `zona`, `lado_min_m` y `paso` salen de la fila de la fusión en el catálogo; id `<en>_1`; misma planta que las partes. ~~`computa_util` true si alguna parte lo es~~ **(cambiado el 2026-12-07, B1):** todas las partes deben tener el mismo `computa_util` (el catálogo lo valida; en ejecución, si no coinciden, la fusión va a `descartadas`).
- **Cubre (2026-12-07, B3):** el espacio fusionado cumple el papel de los tipos que absorbe (`cubre` en el cambio y en el modelo): satisface `requiere` y `misma_planta_que` de los demás. Tras cada alternativa se revisan las dependencias de todo el estado contando los tipos cubiertos; si algo queda roto, la alternativa va a `descartadas`.
- **`alternativa` en `cambios` (2026-12-07):** cada fila de `cambios` empieza con el id de la alternativa del catálogo (`<fusiones[].id>` o `"<de>-><a>"`), para que el módulo 5 no dependa del id del espacio nuevo.
- **Ids (2026-12-07, B2):** el `en` de una fusión no puede ser un tipo de `espacios` ni repetirse entre fusiones; un intercambio se descarta si `<a>_1` ya existe.
- **D4.** Las fusiones se combinan entre sí cuando no comparten tipos.

### Intercambios
- **D6.** El tipo nuevo reemplaza al viejo en su misma planta.
  - Área: la del catálogo para el nivel del programa (`area_m2` = [mín, ópt, máx]) **multiplicada por el factor de escala del espacio reemplazado** (área real del espacio viejo ÷ área de catálogo de su tipo en ese nivel).
  - `zona`, `lado_min_m`, `paso`, `computa_util` salen del catálogo del tipo nuevo.
  - Relaciones: se quitan las del espacio viejo; las del nuevo salen de `relaciones` del catálogo, aplicadas a **todas las unidades** del tipo vecino presentes en el programa (como hace el módulo 3).
  - Se descarta (a `descartadas`) si: excede `capacidad_util_m2` de su planta, **o** el `util_m2` total pasa `tope_util_m2`, **o** la restricción `planta` del tipo nuevo (baja / alta / cualquiera) no se cumple, **o** falta algún tipo de su `requiere`.
- **D6b.** No se aplica si el tipo destino ya existe en el programa (respeta `cantidad: 1`).
- Fusiones e intercambios se combinan si no comparten tipos.

### Implantación
- `social_hacia` × `escalera`. La escalera solo combina si el programa tiene 2 pisos o más (con 1 piso solo varía `social_hacia`).

### Clave y duplicados
- **D7.** `clave_grafo` es solo del grafo; un duplicado es la misma clave **y** la misma implantación.
- **Grafo:** undirected. Nodo con un solo atributo de etiqueta `"<tipo>|<area redondeada>|<planta>"` (la escalera con planta `"1-2"`). Arista con atributo `relacion` (directa, indirecta, negativa). Hash con `node_attr` y `edge_attr`, recortado a 12 caracteres.
- **Confirmación exacta:** si dos claves coinciden, se confirma con `nx.is_isomorphic` comparando las etiquetas de nodos y aristas. Solo si es isomorfo es duplicado.
- **Paso 1 (programas):** si dos programas son duplicados, se conserva el de mayor puntaje (empate: id menor); el otro va a `duplicados` y no genera variantes.
- **Duplicados de candidatos (2026-12-07, B4):** `igual_a` es siempre el id de candidato `<programa>-cN`; `igual_a_variante` da el `-vN` del conservado o `null` si quedó fuera por `n_max`.
- **D7b. Paso 4 (variantes):** la deduplicación es **global (entre todos los programas)** y se hace **antes** de recortar a `n_max`, para que un programa no pierda cupos. Si chocan dos candidatos, se queda el de menos `cambios`, luego el de mayor puntaje, luego el de id de programa menor.

### Selección de `n_max` (D5, innovación 1: máxima diversidad)
- Orden canónico de los candidatos: grafos en el orden base → alternativas en el orden del catálogo (fusiones, luego intercambios) → combinaciones (por número de alternativas y luego orden del catálogo); implantaciones en el orden producto del catálogo (`social_hacia` primero, `escalera` después).
- Selección voraz de máxima diversidad (farthest-point): se empieza con el base y su primera implantación; en cada paso se elige el candidato que **maximiza la distancia mínima** a los ya elegidos. Distancia = (alternativas en la diferencia simétrica de los dos conjuntos de cambios) + (parámetros de implantación distintos). Empates: orden canónico. Determinista.
- Resultado esperado en el ejemplo (verificar en las pruebas): todos los grafos aparecen y la implantación varía; p. ej. p2-ópt ≈ base·vía+frontal, great_room·fondo+central, sala_comedor·fondo+lateral (o similar), ambas·…  Lo que se prueba es la propiedad (todos los grafos presentes si caben, sin dos variantes iguales, implantación variada), no un orden exacto escrito a mano.

### Puntaje (D8)
- Cada variante hereda el puntaje del programa en el campo **`puntaje_programa`** (no es el puntaje de la variante: el módulo 4 no vuelve a puntuar; el módulo 7 hará el ranking).
- El archivo lista los programas por `puntaje_programa` descendente (empate: id) y dentro de cada uno en el orden de selección. Los ids de variante `-v1`, `-v2`… siguen ese orden.

### Innovaciones aprobadas para ahora
1. Selección por máxima diversidad (arriba).
2. **`rasgos`** por variante: `{apertura_social: <n de fusiones aplicadas>, intercambios: <n>, social_hacia: ..., escalera: ... | null}`.
3. Confirmación exacta de duplicados con `is_isomorphic` (arriba).

### Trabajo futuro (no hacer ahora)
4. Exportar cada variante como diagrama de burbujas compatible con generadores de plantas por grafos (Graph2Plan, BubbleFormer, LLM con recompensas verificables).
5. Implantación con criterio solar: requiere una orientación del lote en `02_envolvente.yaml`.
6. Filtrar implantaciones imposibles según el ancho del lote (el módulo 4 tendría que leer el 02).

## Diseño

### Archivos

```
programa_34/m4_variantes/
  modelos.py      Programa, Espacio, Alternativas (desde los dicts validados)
  validacion.py   revisa 03_programa.yaml y la sección alternativas; junta todos los errores
  grafo.py        programa -> networkx.Graph; clave_grafo; confirmación isomorfa
  alternativas.py fusiones e intercambios sobre el grafo, con sus `cambios` y `descartadas`
  implantacion.py combinaciones de implantación según el número de pisos
  seleccion.py    deduplicación global y selección de máxima diversidad
  motor.py        generar_variantes(programa_yaml, catalogo, generado, entradas) -> dict
  salida.py       arma 04_variantes.yaml (variantes@1)
  __main__.py     CLI
tests/m4_variantes/
```

### Salida (`variantes@1`)

```yaml
# No editar a mano: lo genera el módulo 4.
meta: {esquema: variantes@1, modulo: 4, generado: ..., entradas: {programa: {archivo: ..., sha256_12: ...}, catalogo: {archivo: ..., sha256_12: ...}}}
perfil: california
resumen: {programas: 6, candidatos: 80, variantes: 24, duplicados: 0, descartadas: 0}
variantes:
  - id: familia_tipo-p2-max-v1
    programa: familia_tipo-p2-max
    clave_grafo: 3f9a1c0e7b22
    puntaje_programa: 181.0
    cambios: []
    implantacion: {social_hacia: via, escalera: frontal}
    rasgos: {apertura_social: 0, intercambios: 0, social_hacia: via, escalera: frontal}
  - id: familia_tipo-p2-max-v2
    programa: familia_tipo-p2-max
    clave_grafo: a81d44f09c3e
    puntaje_programa: 181.0
    cambios:
    - {fusionar: [cocina_1, sala_familiar_1], en: great_room_1, area_m2: 30.0, planta: 1}
    implantacion: {social_hacia: fondo, escalera: central}
    rasgos: {apertura_social: 1, intercambios: 0, social_hacia: fondo, escalera: central}
  # un intercambio se escribe así:
  # - {intercambiar: estudio_1, por: dorm_huespedes_1, area_m2: 11.0, planta: 1}
duplicados: []        # [{programa: ..., igual_a: ...}] y [{variante_candidata: ..., igual_a: ...}]
descartadas: []       # [{programa: ..., alternativa: great_room, motivo: "..."}]
```

## Pruebas

- **Dos programas iguales:** generan una sola serie de variantes y un `duplicado` (datos sintéticos).
- **Colisión de hash sin isomorfismo** no se marca como duplicado (se puede forzar con un hash simulado).
- **Una fusión conserva el área total** y las relaciones externas; las internas desaparecen.
- **D1, D2, D3:** fusión entre pisos, con varias unidades y con directa contra negativa van a `descartadas`.
- **Intercambio** aplica con `teletrabajo: 1`; usa el factor de escala; se descarta si excede capacidad del piso, si excede `tope_util_m2`, si viola la planta del tipo o si el destino ya existe.
- **La escalera no combina implantación en 1 piso.**
- **`n_max`:** nunca hay más de `n_max` variantes por programa; la deduplicación global no le quita cupos a un programa que tiene candidatos de sobra.
- **Diversidad:** en el ejemplo, cada programa ópt/máx tiene sus 4 grafos y al menos 2 implantaciones distintas.
- **Determinismo:** dos corridas con el mismo `generado` dan los mismos bytes.
- **El código no conoce ids:** una prueba busca los ids del catálogo en `programa_34/m4_variantes/` (como en el módulo 3).
- **Ejemplo:** 24 variantes en total (4 por programa) y sin duplicados.

## Plan por etapas

1. Modelos y validación de las entradas (+ networkx fijado en requirements y pyproject).
2. Grafo, `clave_grafo`, confirmación isomorfa; deduplicación de programas.
3. Fusiones.
4. Intercambios.
5. Implantación, deduplicación global y selección de máxima diversidad.
6. Motor, salida, CLI y README; generar `proyectos/ejemplo/04_variantes.yaml`; escribir `doc/reporte_m4.md`.

Al cerrar cada etapa: todas las pruebas en verde (también las del módulo 3), commit en español con `Co-Authored-By` y push a la rama `m4-variantes`. Al terminar cada etapa se marca aquí abajo, en "Avance", para que la siguiente sesión sepa dónde seguir.

## Avance

- [x] Etapa 1 — `modelos.py` (Programa, Espacio, Planta, TipoCatalogo, Fusion, Intercambio, Alternativas, Catalogo) y `validacion.py` (junta errores de 03_programa.yaml y de la sección `alternativas`; también exige el mismo `perfil` en los dos archivos y que cada `tipo` exista en el catálogo). networkx==3.6.1 en requirements y pyproject. Decisión menor: los archivos de prueba del módulo 4 se llaman `test_m4_*.py` para no chocar con los nombres del módulo 3 (las carpetas de pruebas no son paquetes).
- [x] Etapa 2 — `grafo.py` (etiqueta `tipo|área|planta`, `clave_grafo` WL recortado a 12, `isomorfos`) y `seleccion.deduplicar_programas` (mayor puntaje, empate id menor; la función de clave se puede inyectar para simular colisiones). Decisión menor: el área se redondea al múltiplo de 0,5 más cercano con la mitad hacia arriba (sin el redondeo bancario de `round`).
- [x] Etapa 3 — `alternativas.py`: `aplicar_fusion` (D1, D2, D3) y `grafos_de_programa` (base + alternativas solas + combinaciones sin tipos compartidos, en orden canónico). Decisiones menores: (a) si falta algún tipo de la fusión, la fusión *no aplica* y no se reporta (así el ejemplo queda con 0 descartadas: p1-mín y p2-mín no tienen sala_familiar); (b) si el id `<en>_1` ya existe, se descarta; (c) dentro de una combinación se aplican primero los intercambios y luego las fusiones (cada grupo en orden del catálogo) y `cambios` se escribe en ese orden, para que el módulo 5 pueda reproducirla; (d) si las alternativas pasan solas pero la combinación falla, la combinación va a `descartadas` con `alternativa: "a+b"`; (e) los ids de intercambio en `descartadas` son `"<de>-><a>"`.
- [x] Etapa 4 — `aplicar_intercambio` (D6, D6b): área de catálogo del nivel × factor de escala del reemplazado, datos del tipo nuevo, relaciones del catálogo con todas las unidades del vecino, y descarte por capacidad del piso, `tope_util_m2`, planta, `requiere` o destino existente. Decisiones menores: (a) `alta` solo se exige con 2 pisos o más (en el módulo 3 es preferida y con 1 piso todo va al piso 1); (b) un tipo nuevo con `misma_planta_que` debe quedar en el piso de ese tipo; uno con `planta: todas` no se intercambia; (c) si el tipo de origen tiene más de una unidad, se descarta (como D2); (d) `planta_si` se ignora porque el módulo 4 no lee el brief. Pruebas con un programa sintético (p2-opt + estudio, como `teletrabajo: 1`).
- [x] Etapa 5 — `implantacion.py` (producto en orden del catálogo; un parámetro cuyo nombre es un tipo del catálogo solo varía si el programa tiene ese tipo en varios pisos, así el código no nombra la escalera) y `seleccion.py` (candidatos, deduplicación global antes de `n_max`, voraz de máxima diversidad, `generar`). En el ejemplo: 80 candidatos, 24 elegidas, 0 duplicados. **Decisión menor (contradicción resuelta):** el voraz D5 puro con desempate canónico deja fuera un grafo (p. ej. en p1-ópt el 3.er paso empata en distancia 1 y gana `base·fondo`), lo que contradice la propiedad exigida "todos los grafos presentes si caben". Criterio usado en cada paso: 1) grafo aún no elegido, 2) mayor distancia mínima, 3) mayor suma de distancias, 4) orden canónico. Resultado p2-ópt: base·vía+frontal, ambas·fondo+central, great_room·vía+lateral, sala_comedor·fondo+frontal. Los candidatos duplicados se nombran `<programa>-c<n>` (posición canónica); `igual_a` usa el id `-vN` si el conservado quedó elegido.
- [x] Etapa 6 — `motor.py`, `salida.py` (`variantes@1`), `__main__.py`, README y `proyectos/ejemplo/04_variantes.yaml` (6 programas, 80 candidatos, 24 variantes, 0 duplicados, 0 descartadas); `doc/reporte_m4.md` con resultados y decisiones menores. Decisión menor: `resumen.programas` cuenta los programas viables de entrada (antes de quitar duplicados).
- [x] Revisión final — releído el diseño contra el código; `pytest -q` 109 en verde (55 del módulo 3 + 54 del módulo 4); dos corridas del CLI con el mismo `--generado` dan los mismos bytes (`cmp`); 24 variantes (4 por programa), sin duplicados; cada ópt/máx con sus 4 grafos e implantaciones variadas; sin ids del catálogo en `programa_34/m4_variantes/` (ni en comentarios). No hubo nada que corregir; reporte completo en `doc/reporte_m4.md`.

## Siguiente paso

Módulo 4 terminado en la rama `m4-variantes`: queda que el usuario lo revise y decida el merge a `main`.
