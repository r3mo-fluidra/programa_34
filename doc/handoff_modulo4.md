# Handoff: módulo 4 (Variantes)

Estado al 2026-12-07. Todavía no hay código del módulo 4: primero se acuerda este diseño con el usuario.
Con el usuario se trabaja en español, por etapas y sin mostrar código hasta que lo pida.

## Dónde estamos

- Repo `r3mo-fluidra/programa_34`, rama `main`. El módulo 3 está terminado y unido a `main` (commit `23a7b13`).
- El módulo 3 escribe `proyectos/ejemplo/03_programa.yaml` (esquema `programa@3`). Ese archivo es la entrada principal del módulo 4.
- Documentos que hay que leer antes de empezar:
  - `doc/Workflow de diseño de planta arquitectónica fase de análisis v2.pdf`, págs. 8–9: especificación original del módulo 4.
  - `doc/handoff_modulo3.md`: decisiones del proyecto que también aplican aquí (perfiles, convenciones, arquitectura).
  - `doc/reporte_m3.md`: cómo quedó el módulo 3 y qué decidió por su cuenta.
  - `programa_34/m4_variantes/README.md`: resumen del módulo 4.
- Entorno local: `.venv/` con `pyyaml` y `pytest`. **Falta instalar `networkx`.** No hay `gh`: el push se hace con `git push` por HTTPS.

## Qué debe hacer el módulo 4 (según el PDF)

Crea opciones distintas a partir de cada programa viable y elimina las repetidas, para que el módulo 5 no distribuya dos veces lo mismo.

1. **Eliminar programas idénticos.** La clave es `networkx.weisfeiler_lehman_graph_hash` sobre el grafo del programa, con tipo, área redondeada a 0,5 m² y planta como atributos.
2. **Aplicar las alternativas.** Una fusión contrae nodos: suma las áreas y une las relaciones. Un intercambio reemplaza un tipo por otro.
3. **Combinar con la implantación:** zona social hacia la vía o hacia el fondo; escalera frontal, central o lateral.
4. **Volver a deduplicar** y quedarse con `n_max` variantes por programa, ordenadas por el puntaje del módulo 3.

Los espacios de cada variante no se copian: solo se guardan los `cambios` respecto al programa de origen.

## Reglas heredadas del proyecto (no se discuten)

- **Módulo independiente:** lee YAML y escribe un solo YAML (`04_variantes.yaml`). No importa código de `m3_programa`. Puede usar `programa_34/comun/` (yaml_io, meta, errores).
- **Núcleo puro y determinista:** solo el CLI (`python -m programa_34.m4_variantes proyectos/<id>`) lee y escribe archivos. `generado` y los `sha256_12` los calcula el CLI. Mismas entradas, mismos bytes.
- **El código no conoce ids de espacios.** La escalera se reconoce porque su `planta` es una lista de pisos (en el catálogo, `planta: todas`). Las fusiones, los intercambios y la implantación salen de la sección `alternativas` del catálogo.
- **Perfil:** el campo `perfil` de `03_programa.yaml` elige `datos/perfiles/<perfil>/catalogo_espacios.yaml`. Hoy solo existe `california`.
- **Convenciones:** `meta` con `sha256_12` de cada entrada, comentario "No editar a mano", unidades en el nombre del campo, español y snake_case, ids `<tipo>_<n>`, YAML sin anclas. La validación junta todos los errores, con archivo, campo y qué se esperaba.
- **Dependencias:** Python 3.12, `pyyaml`, `networkx` y `pytest`. Nada de AWS por ahora: ni Lambda, ni S3, ni CDK.
- Solo el brief `familia_tipo` hasta comprobar que el módulo funciona con él.

## Entradas

| Entrada | Qué se usa |
|---|---|
| `proyectos/<id>/03_programa.yaml` | `perfil`, y de cada programa con `viable: true`: `id`, `pisos`, `nivel`, `puntaje`, `plantas` (con `capacidad_util_m2`), `espacios` y `relaciones` |
| `datos/perfiles/<perfil>/catalogo_espacios.yaml` | `alternativas` (`n_max`, `redondeo_area_hash_m2`, `fusiones`, `intercambios`, `implantacion`), y `espacios` y `relaciones` para los datos del tipo que entra en un intercambio |

## Lo que muestra el ejemplo (revisado el 2026-12-07)

| Programa | Fusiones posibles | Intercambios | Implantaciones | Candidatos |
|---|---|---|---|---|
| p1 mín | sala_comedor | — | 2 | 2 grafos × 2 = 4 |
| p1 ópt | great_room, sala_comedor | — | 2 | 4 grafos × 2 = 8 |
| p1 máx | great_room, sala_comedor | — | 2 | 8 |
| p2 mín | sala_comedor | — | 6 | 2 × 6 = 12 |
| p2 ópt | great_room, sala_comedor | — | 6 | 4 × 6 = 24 |
| p2 máx | great_room, sala_comedor | — | 6 | 24 |

Los 4 grafos son: base, great_room, sala_comedor y las dos fusiones juntas (no comparten tipos).

- En total hay **80 candidatos**. Con `n_max: 4` quedan como máximo **24 variantes**.
- **Los intercambios no aplican al ejemplo:** familia_tipo no tiene estudio ni dormitorio de huéspedes (teletrabajo 0 y visitas 0). Para probarlos hace falta un brief de prueba con `teletrabajo: 1`.
- **No se esperan duplicados entre programas:** hay un solo brief y los niveles tienen áreas distintas. La prueba de duplicados del PDF (dos briefs con el mismo programa) se hace con datos sintéticos en las pruebas.
- Las dos fusiones del ejemplo juntan espacios del mismo piso.

## Diseño propuesto (a validar)

### Pasos por programa viable

1. Construir el grafo: un nodo por espacio con `tipo`, `area_m2` redondeada a `redondeo_area_hash_m2` y `planta`, y una arista por relación con su tipo como atributo.
2. Calcular `clave_grafo`: el hash de Weisfeiler-Lehman, recortado a 12 caracteres. Programas con la misma clave van a `duplicados` y solo se conserva el de mayor puntaje.
3. Generar los grafos alternativos: cada fusión aplicable, cada intercambio aplicable y las combinaciones que no comparten tipos.
4. Combinar cada grafo con las implantaciones. La escalera solo combina si hay 2 pisos o más.
5. Deduplicar por (`clave_grafo`, implantación), ordenar y quedarse con `n_max`.

### Archivos

```
programa_34/m4_variantes/
  modelos.py      Programa, Espacio, Alternativas (desde los dicts validados)
  validacion.py   revisa 03_programa.yaml y la sección alternativas; junta todos los errores
  grafo.py        programa -> networkx.Graph; clave_grafo (Weisfeiler-Lehman)
  alternativas.py fusiones e intercambios sobre el grafo, con sus `cambios`
  implantacion.py combinaciones de implantación según el número de pisos
  motor.py        generar_variantes(programa_yaml, catalogo, generado, entradas) -> dict
  salida.py       arma 04_variantes.yaml (variantes@1)
  __main__.py     CLI
tests/m4_variantes/
```

### Salida propuesta (`variantes@1`)

```yaml
meta: {esquema: variantes@1, modulo: 4, generado: ..., entradas: {programa: {...}, catalogo: {...}}}
perfil: california
variantes:
  - id: familia_tipo-p2-opt-v1
    programa: familia_tipo-p2-opt
    clave_grafo: 3f9a1c0e7b22
    puntaje: 164.0                        # el del programa de origen
    cambios: []
    implantacion: {social_hacia: via, escalera: central}
  - id: familia_tipo-p2-opt-v2
    programa: familia_tipo-p2-opt
    clave_grafo: a81d44f09c3e
    puntaje: 164.0
    cambios: [{fusionar: [cocina_1, sala_familiar_1], en: great_room_1, area_m2: 30.0, planta: 1}]
    implantacion: {social_hacia: fondo, escalera: lateral}
duplicados: []                            # [{programa: ..., igual_a: ...}]
descartadas: []                           # alternativas que no se pudieron aplicar, con su motivo
```

## Decisiones abiertas (preguntar al usuario)

Cada una lleva la recomendación.

1. **Fusión entre pisos distintos.** → Solo se fusionan espacios del mismo piso. Si no, la fusión se descarta y queda en `descartadas`.
2. **Fusión de un tipo con varias unidades** (por ejemplo, 2 dormitorios). → Solo se aplica si cada tipo tiene una sola unidad.
3. **Relaciones en conflicto al fusionar.** Si dos espacios que se fusionan tienen relaciones distintas con un mismo tercero (A–X directa y B–X negativa), el espacio fusionado necesita un solo valor. En el ejemplo no pasa (great_room y sala_comedor no comparten vecinos), pero otro perfil puede tenerlo. → Gana la relación más fuerte por valor absoluto (directa sobre negativa sobre indirecta), y las relaciones internas de la fusión desaparecen.
4. **Combinar fusiones.** → Sí, siempre que no compartan tipos.
5. **Cuáles `n_max` quedan.** Las variantes de un programa tienen el mismo puntaje, así que hace falta un orden propio. → Primero el grafo base y luego cada alternativa, cada una con su primera implantación. Las implantaciones restantes van después, en orden. Así las 4 que quedan son lo más distintas posible.
6. **Intercambio que no cabe.** El tipo nuevo puede ser más grande que el que reemplaza. → Usar su área del nivel del programa y verificar contra `plantas.capacidad_util_m2` del 03. Si no cabe, se descarta. También se exige que estén sus `requiere`.
7. **¿La implantación entra en la clave?** → `clave_grafo` es solo del grafo. Un duplicado es la misma clave con la misma implantación.
8. **Puntaje de las variantes.** → Heredan el del programa de origen: el módulo 4 no vuelve a puntuar. El módulo 7 hará el ranking real.

## Pruebas propuestas

- **Dos programas iguales:** generan una sola variante base y un `duplicado` (datos sintéticos).
- **Una fusión conserva el área total** y las relaciones externas.
- **Un intercambio aplica con `teletrabajo: 1`** y se descarta si no cabe.
- **La escalera no combina implantación en 1 piso.**
- **`n_max`:** nunca hay más de `n_max` variantes por programa.
- **Determinismo:** dos corridas con el mismo `generado` dan los mismos bytes.
- **El código no conoce ids:** una prueba busca los ids del catálogo en `programa_34/m4_variantes/`.
- **Ejemplo:** 24 variantes en total (4 por programa) y sin duplicados.

## Plan por etapas (como en el módulo 3)

1. Modelos y validación de las entradas.
2. Grafo y `clave_grafo`; deduplicación de programas.
3. Fusiones.
4. Intercambios.
5. Implantación y selección de `n_max`.
6. Motor, salida y CLI, con `04_variantes.yaml` del ejemplo.

Al cerrar cada etapa: pruebas en verde, commit en español con `Co-Authored-By` y push a una rama `m4-variantes` (no a `main`).

## Siguiente paso

Mostrarle al usuario las 8 decisiones abiertas, en partes y con ejemplos del caso familia_tipo. Cuando las apruebe, actualizar este documento y empezar la etapa 1.
