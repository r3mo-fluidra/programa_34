# Handoff: diseño del módulo 3 (Programa) para AWS Lambda

Estado al 2026-12-07. Aún no se escribe código: primero se acuerda este diseño con el usuario.

**Alcance actual:** solo el código Python del módulo 3, corriendo en local, con el perfil `california` y el brief `familia_tipo`. El handler de Lambda, S3 y CDK quedan para después (las secciones de AWS de abajo son el diseño acordado para esa etapa).

## Dónde estamos

- Repo `r3mo-fluidra/programa_34` (público, rama `main`), último commit `9844a41`.
- Ya existen la estructura de carpetas, los README por módulo y los YAML sintéticos de entrada:
  `datos/perfiles/california/catalogo_espacios.yaml`, `datos/perfiles/california/factores.yaml`, `proyectos/ejemplo/00_brief.yaml`, `proyectos/ejemplo/02_envolvente.yaml`.
- La especificación está en `doc/Workflow de diseño de planta arquitectónica fase de análisis v2.pdf` (módulo 3: págs. 6–8; críticas: págs. 14–16).
- El prototipo `programa.py` que menciona el PDF **no existe** aquí: el módulo 3 se escribe desde la especificación.
- Entorno local: `.venv/` con `pyyaml` (ignorado por git). No hay `gh`: el push se hace con `git push` por HTTPS.

## Decisiones tomadas

1. Los módulos 3 y 4 son independientes: cada uno lee YAML y escribe un solo YAML, sin importar código de otros módulos.
2. Se desarrolla con los YAML sintéticos. Se pueden agregar campos de entrada o de salida; cada cambio se documenta en el README del módulo y sube la versión del esquema.
3. Perfil base **california** (2026-12-07): casa unifamiliar típica de California. El perfil se elige con el campo `perfil` de `00_brief.yaml` y sus datos están en `datos/perfiles/<perfil>/`. El código no conoce ids de espacios, así que después se pueden agregar otros perfiles (Colombia, casa de playa) sin tocarlo. El catálogo colombiano anterior queda en el historial de git (commit `9844a41`).
4. El código debe ser modular y correr en **AWS Lambda** con una arquitectura **stateless**.

## Diseño propuesto (a validar con el usuario)

### Capas

```
adaptadores (I/O)        cli.py · lambda_handler.py · almacen (local | S3)
        │  bytes YAML in / bytes YAML out
nucleo puro (sin I/O)    generar_programa(brief, envolvente, catalogo, factores, generado) -> dict
        │
pasos del motor          validacion · nucleo · forma · banda · plantas · mochila · reparto · salida
comun/                   yaml_io · meta (sha256_12) · errores (ErrorValidacion)
```

- **Núcleo puro y determinista.** Recibe diccionarios y devuelve un diccionario. No toca disco, red, reloj ni variables globales mutables. El timestamp `generado` y los hashes de las entradas los calcula el adaptador y los pasa como parámetros. Con las mismas entradas, la salida es idéntica byte a byte.
- **Adaptadores delgados.** El CLI (`python -m programa_34.m3_programa proyectos/<id>`) y el handler de Lambda hacen lo mismo: leer bytes, calcular `sha256_12`, parsear, llamar al núcleo, serializar y escribir.
- **Almacenamiento como interfaz.** `Almacen` define `leer(ruta) -> bytes` y `escribir(ruta, bytes)`. Hay una implementación local para desarrollo y pruebas, y otra en S3 para Lambda. `boto3` se importa solo dentro de la implementación S3, y el runtime de Lambda ya lo trae.

### Lambda y stateless

- **Evento.** Lleva las rutas S3 de las 4 entradas y la ruta de salida; opcionalmente, el YAML en línea para pruebas. La respuesta devuelve la ruta de salida, el resumen de `factibilidad` y las advertencias.
- **Estado.** No se guarda nada entre invocaciones. Como mucho, se cachea el catálogo ya validado en memoria del contenedor, con su `sha256_12` como clave; es una optimización y no cambia el resultado.
- **Paquete liviano.** El módulo 3 solo depende de `pyyaml`, así que es un zip pequeño, sin layer pesada. Se propone Python 3.12 en arm64. El módulo 4 añadirá `networkx`.
- **Paralelismo.** Cada caso (brief × pisos × nivel) es independiente; la función `resolver_caso(...)` queda expuesta. Por ahora va una invocación por proyecto, porque es rápido (≤16 tipos de espacio). Más adelante se puede repartir con un *Map state* de Step Functions sin cambiar el núcleo.
- **`recalibrar` es pura.** Devuelve el `factores` nuevo más la entrada de `historial`. Escribirlo (con control de concurrencia, por ejemplo una escritura condicional en S3 o el versionado del bucket) le toca al adaptador del módulo 7, no al módulo 3.

### Optimizaciones del motor

- Precalcular una vez por catálogo: el orden topológico de `requiere` (que además detecta ciclos), la clausura de dependencias de cada tipo y la tabla de valores de relación por par.
- **Mochila con búsqueda en haz** (crítica 5). Cada estado es un conjunto inmutable de tipos más el uso de cada piso. Los estados repetidos se eliminan, y el desempate es estable por id para que el resultado sea determinista. Con `ancho_haz: 1` se comporta como el método voraz.
- **Reparto del sobrante** (crítica 6) en forma cerrada por piso: `t = min(1, (capacidad − Σmin) / Σ(nivel − min))` y `area_i = min_i + t·(nivel_i − min_i)`, sin iterar. También se respeta el tope del brief (`tope_construida_m2`).
- **Validación** que junta todos los errores antes de fallar, cada uno con el archivo, el campo y lo esperado.
- Áreas redondeadas a 0,1 m² en la salida, para que el YAML sea estable.

### Pruebas (pytest)

- Una prueba por crítica: `test_pisos`, `test_ancho`, `test_banda_calculada`, `test_recalibrar`, `test_haz_vence_a_voraz`, `test_reparto_sobrante`.
- Pureza: el mismo resultado en dos corridas, sin escrituras a disco desde el núcleo.
- El handler de Lambda se prueba con el almacén local, sin cuenta AWS.
- Ejemplo: solo `familia_tipo` (2 adultos + 2 hijos) hasta confirmar que el módulo 3 funciona con ese brief.

## Respuestas del usuario (2026-12-06)

1. Python 3.12.
2. Flujo de eventos: **S3 → SQS → Lambda**.
3. **Una Lambda por acción** (m3 y m4 separadas). Si un módulo crece, se divide en más Lambdas.
4. Organización en S3: **aprobada** (ver abajo).
5. Infraestructura como código con **CDK**.

## Organización en S3 (aprobada)

Un bucket por entorno (`dev`, `prod`) con las mismas rutas que el repo local, así `meta.entradas` usa rutas relativas idénticas en local y en S3:

```
s3://<bucket-del-entorno>/
  datos/perfiles/<perfil>/catalogo_espacios.yaml   conocimiento, editado por personas
  datos/perfiles/<perfil>/factores.yaml
  proyectos/<id>/00_brief.yaml        entradas
  proyectos/<id>/02_envolvente.yaml
  proyectos/<id>/03_programa.yaml     escribe solo la Lambda m3
  proyectos/<id>/04_variantes.yaml    escribe solo la Lambda m4
```

- **Disparo por sufijo.** Hay tres reglas de notificación de S3 con prefijo `proyectos/` y sufijos que no se solapan (S3 rechaza reglas solapadas del mismo tipo de evento):
  - `00_brief.yaml` y `02_envolvente.yaml` → cola SQS de m3. La Lambda verifica que existan las dos entradas; si falta una, descarta el mensaje sin error.
  - `03_programa.yaml` → cola SQS de m4.
- **Sin bucles.** Ninguna Lambda escribe un sufijo que la dispare a ella misma. Además, Lambda ya detecta bucles S3/SQS de forma nativa.
- **Mínimo privilegio con IAM por ruta.** m3 puede leer `datos/*` y `proyectos/*`, y solo puede escribir `proyectos/*/03_programa.yaml`. m4 lee igual y solo escribe `proyectos/*/04_variantes.yaml`.
- **Historial.** El versionado del bucket guarda el historial sin cambiar las rutas, con una regla de ciclo de vida que borra las versiones viejas después de N días. Los `sha256_12` de `meta` detectan las salidas desactualizadas.
- **Rendimiento.** No hace falta repartir las claves: S3 soporta al menos 3.500 PUT y 5.500 GET por segundo por prefijo, muy por encima de este uso.
- **SQS.**
  - Una cola y una DLQ por Lambda, con `maxReceiveCount` de al menos 5.
  - Timeout de visibilidad de al menos 6 veces el timeout de la Lambda.
  - `ReportBatchItemFailures` activado y lotes de tamaño 1 al inicio.
  - El handler ignora el `s3:TestEvent`.
  - Los mensajes pueden repetirse, pero como la salida es determinista, procesar dos veces produce lo mismo. Si el hash del contenido no cambió, no se reescribe el archivo.
- **Seguridad.** Bloqueo de acceso público, cifrado SSE-S3 y TLS obligatorio.
- **Nombre del bucket:** `programa34-<entorno>-<cuenta>-<region>`.
- **Identificador del proyecto:** `<id>` es un slug que da quien sube los archivos (por ejemplo `2026-12-sanjose-lote-001`).

## Análisis del motor (acordado el 2026-12-06, adaptado a California el 2026-12-07)

Revisado contra los YAML sintéticos con cálculo a mano. El módulo 3 es **determinista**: mismas entradas, misma salida. La variedad la generan los módulos 4 (alternativas) y 5 (recocido simulado).

### Decisiones

- **Garaje (perfil california):** es núcleo, con cantidad = `vehiculos`. Tiene `computa_util: false`: no entra en el área útil, pero ocupa huella del piso 1. Se reconoce por `cuenta_como: parqueadero`, no por su id.
- **El código no conoce ids.** La escalera se reconoce por `planta: todas`; el garaje por `cuenta_como`; lo habitable por `habitable: true`.
- **Errores del catálogo que se corrigen:** la escalera no existe con menos de 2 pisos (`existe_desde_pisos: 2`); el baño principal y el vestier van en la misma planta que el dormitorio principal (`misma_planta_que`).
- **Selección de opcionales:** búsqueda completa si hay `max_opcionales_completa` (12) o menos; haz si hay más. En las pruebas, la búsqueda completa es la referencia del haz.
- **Asignación de `cualquiera`:** al piso que maximiza la suma de relaciones con lo ya ubicado; desempate por espacio libre y luego por número de piso; siempre dentro de la capacidad.

### Reglas que completan el PDF

- Capacidad útil del piso i = `(min(huella_max_m2, área de poligonos_por_piso_m[i]) − área no útil del piso) × factor(pisos)`.
- Espacios con `computa_util: false`: toman el área de su nivel (mín, ópt o máx), sin reparto.
- Tope útil total = `area_construible_m2 × factor`, restando antes el área no útil si `reglas_computo.parqueadero_cuenta_ic` es true.
- Construida = útil / factor + área no útil.
- Tope útil del brief = `(tope_construida_m2 − área no útil) × factor(pisos)`, porque la construida incluye el garaje (corregido el 2026-12-07). El campo se llamaba `presupuesto_construida_m2` en el PDF; se renombró porque es un área, no dinero (`brief@3`).
- Escalera: área por piso (5,5 m² en cada piso), fuera del reparto.
- `nucleo_desde_pisos` por debajo de su número de pisos: el espacio sigue como opcional (el medio baño en 1 piso), salvo si tiene `existe_desde_pisos`.
- Validación del catálogo contra `norma_minimos` del perfil: los espacios con `habitable: true` cumplen el área y el lado mínimos.
- `forzar` pasa por encima de `activa`; excluir un espacio del núcleo da advertencia; el mismo tipo en `forzar` y `excluir` es error.
- Relaciones del puntaje: por par de tipos presentes. Opcionales con `cantidad > 1`: por unidad.
- Orden de asignación: escalera → baja → alta → `misma_planta_que` → `cualquiera` (de mayor a menor área).
- Reparto: llenado por niveles con una fracción común, con el tope de cada piso y el tope del brief; redondeo hacia abajo a 0,1 m².
- Advertencias en cada programa: `parqueaderos_min` sin cumplir, núcleo excluido, monotonía mín ≤ ópt ≤ máx rota.

### Cambios de esquema

- `brief@3`: `perfil` y `tope_construida_m2`.
- `catalogo@2`: `perfil`, `norma_minimos`, y por espacio `existe_desde_pisos`, `misma_planta_que`, `habitable`, `computa_util`, `cuenta_como`; `parametros.max_opcionales_completa: 12`.
- `programa@3`: `perfil` en el encabezado; `no_util_m2` y `construida_m2` por programa; en la escalera, `area_por_piso_m2` y `area_m2` total; `advertencias` y `metodo_seleccion: completa | haz` en cada programa.

### Valores esperados del ejemplo (perfil california, familia_tipo, lote de 50 × 100 ft)

Calculados a mano con las reglas de arriba. Áreas en m²; el garaje (2 autos) es el área no útil.

| Caso | Útil | Garaje | Construida | FAR (sin garaje) | Opcionales elegidos | Nota |
|---|---|---|---|---|---|---|
| p1 min | 80,5 | 36 | 134,2 | 98,2 | — | solo el núcleo |
| p1 opt | 125,2 | 40 | 192,7 | 152,7 | sala_familiar, vestier, medio_bano | todo en su área óptima |
| p1 max | 132,0 | 48 | 209,0 | 161,0 | + despensa, closets | piso al tope (t = 0,385); sala 18,6 |
| p2 min | 93,3 | 36 | 153,4 | 117,4 | — | lavandería en el piso 2 |
| p2 opt | 136,2 | 40 | 211,3 | 171,3 | sala_familiar, vestier | todo en su área óptima |
| p2 max | 206,9 | 48 | 308,3 | 260,3 | + loft, despensa, closets | todo en su área máxima; FAR ≤ 278,7 |

En 2 pisos, la lavandería sube al piso 2: empata en afinidad (dormitorios contra garaje) y desempata por espacio libre. El cuarto de máquinas queda en el piso 1, junto al garaje.

## Siguiente paso

Todas las preguntas abiertas están resueltas. Lo siguiente es crear `programa_34/comun/` y `programa_34/m3_programa/` (núcleo puro y CLI) con sus pruebas, en 6 etapas: (1) comun, modelos y validación; (2) capacidad, espacios, banda y forma; (3) plantas; (4) mochila; (5) reparto; (6) motor, salida y CLI. Lambda, S3 y CDK van después. Antes de mostrar código, confirmar con el usuario.
