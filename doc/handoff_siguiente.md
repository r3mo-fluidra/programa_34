# Handoff para el próximo chat (programa_34)

Fecha: 2026-12-08. **Leer esto primero.** Los detalles están en los documentos de la tabla final.

## Estado en una línea

Los módulos 3 y 4 están completos. El módulo 4 v3 (decisiones D12–D19) está en la rama **`meta-v1`**, **sin commit**
hasta que el usuario lo apruebe. Notas de la segunda ronda de críticos: **arquitectura 8,6 y código 8,7** (meta 8,5
cumplida). El ejemplo usa solo el brief `familia_tipo` con `visitas: 0`.

## Módulo 4 v3 (2026-12-08, rama `meta-v1`, sin commit sobre `7ce496b`)

- **Ejemplo:** solo `familia_tipo`, `visitas: 0` (D12). 6 programas, 806 candidatos, 30 variantes, 3 descartes.
- **Contratos:** `alternativas@3` y `variantes@5`.
- **Puntaje (D13, D17):** afinidad 0,3, privacidad 0,2 (gradiente de profundidad ponderado por área, con la
  referencia social medida en el 03), zonificación 0,2, equilibrio entre pisos 0,15, implantación 0,15.
  `banda` pasó a regla dura.
- **Pisos (D14, D18):** regla dura `proporcion_min: 0.25` y puntaje hacia `proporcion_objetivo: 0.75`.
- **Fusiones (D15):** gana la relación negativa sobre la indirecta.
- **Selección (D16):** v1 es siempre el programa base; v2 es la alternativa con mejor puntaje; luego MMR.
- **Datos para el módulo 5 (D19):** `pisos` (útil, no útil, muros y circulación, construida) y `apilar` por
  variante; eje `principal_hacia`; `social_hacia: lateral`; `humedos` en `alternativas.yaml`.
- **Código:**
  - `alternativas.py` pasó a un subpaquete;
  - claves de falla con sentido (`proporcion max|min piso N`, `banda min|max id`);
  - `combinaciones_omitidas`;
  - `Generacion`;
  - fila de descarte cuando no cabe ninguna implantación;
  - `TOL`;
  - tipado.
- **Pruebas:** 394 (unos 15 s); `META_BARRIDO=completo` pasa. Criterios hasta M4-23 en `doc/meta_v1.md`.

**Pendiente según los críticos (opcional, para ~9,0):**
- **Arquitectura:**
  1. En 1 piso, el puntaje empata (la v2 iguala a la v1). Propuesta: afinidad por pasos en 1 piso y desempate de la v2.
  2. `social_hacia: lateral` no es creíble con un retiro lateral de 1,52 m. Propuesta: `patio_min_m: 4.5`.
  3. La suite en planta baja se castiga dos veces (privacidad y equilibrio). Propuesta: objetivo de proporción
     propio y privacidad dentro del piso.
  4. `apilar` sin orden; el great room cuenta entero como húmedo.
- **Código:**
  1. ~~`fallas_nuevas` no detecta que una variante empeore una falla del base~~: corregido antes del commit
     (`Evaluacion.excesos`, prueba `test_empeorar_una_falla_del_base_es_nueva`).
  2. `humedos` pasa por tres firmas; mejor pasar el `Catalogo` a `salida.construir`.
  3. Tipado de `espacios`, `_espacio_de` y `referencia_social`.
  4. `planta` como `int` y `__version__` perezoso.
  5. Ordenar `apilar`.
  6. Construir los grafos una sola vez en `evaluar` (rendimiento, no urge).

## Próximo tema: modularizar el catálogo (y los perfiles)

**Objetivo del usuario:** que agregar un nuevo arquetipo de familia, o un nuevo perfil, reutilice espacios ya
definidos en otros perfiles en vez de copiar el catálogo.

**Cómo está hoy** (`datos/perfiles/california/`, todo en un archivo por perfil):
- `catalogo_espacios.yaml` (`catalogo@4`, 128 líneas) mezcla tres cosas distintas en cada espacio:
  1. **qué es el espacio** (casi universal): `zona`, `paso`, `habitable`, `computa_util`, `grupo`,
     `misma_planta_que`, `requiere`, `cuenta_como`, `agrupar`;
  2. **cómo es en ese mercado** (perfil): `area_m2 [min, opt, max]`, `lado_min_m`, `planta`, `prioridad`,
     `norma_minimos`, `parametros`;
  3. **qué necesita ese hogar** (arquetipo): `nucleo` / `nucleo: {campo, min, max}`, `cantidad: {campo}`,
     `activa`, `planta_si` — hoy son reglas sobre campos del brief dentro del espacio.
- Las `relaciones` (46) también mezclan lo universal (dorm-baño directa) con lo del mercado (great room,
  mudroom entre garaje y cocina).
- `alternativas.yaml` (solo m4) y `factores.yaml` (muros y circulación) nombran tipos del catálogo o son del
  perfil.
- El código no conoce ids de espacios (todo sale del catálogo); `comun/perfil.py` resuelve
  `datos/perfiles/<perfil>/<archivo>`; `comun/catalogo.py` valida; m3 y m4 hashean el catálogo para la
  vigencia (`meta.entradas.catalogo.sha256_12`).

**Preguntas a decidir con el usuario (formato D-n con recomendación, como D1–D11):**
- Capas y herencia: ¿biblioteca común de espacios (`datos/espacios/`) + perfil que la extiende y sobrescribe
  campos? ¿herencia entre perfiles (p. ej. `casa_playa` extiende `california`)? ¿cómo se quita un espacio?
- Arquetipos: ¿archivo propio (`datos/arquetipos/familia_tipo.yaml`) con núcleo, cantidades y opcionales, o
  siguen como reglas `{campo}` en el catálogo? ¿el brief elige arquetipo además de perfil?
- Relaciones: ¿universales en la biblioteca + ajustes por perfil (agregar, quitar, cambiar tipo)?
- Resolución: ¿un "catálogo resuelto" que arma `comun` antes de m3/m4 (los módulos no cambian), y qué se
  hashea para la vigencia (el resuelto o cada archivo de origen)? ¿se escribe el resuelto para auditar?
- Contratos: `catalogo@5` (y quizá `arquetipo@1`, `brief@4`); compatibilidad con los 03/04 existentes.
- Restricciones que se mantienen: módulos independientes (leen YAML y escriben un YAML), Lambda stateless con
  almacén local o S3, el código no conoce ids, salida determinista byte a byte, `fuente:` en cada valor.

**Cómo arrancar:** leer el catálogo y `comun/catalogo.py` / `comun/perfil.py`, proponer las decisiones (sin
código) y esperar aprobación; luego implementar por etapas con el dry run idéntico como regresión (el catálogo
resuelto de `california` debe dar exactamente el mismo 03 y 04).

## Verificar en 1 minuto

```bash
git switch meta-v1
source .venv/bin/activate                 # el venv es 3.11; el proyecto pide 3.12 (sin numpy)
python -m pytest -q                       # 394 pruebas, ~15 s
python -m programa_34.m3_programa proyectos/ejemplo --generado 2026-12-08T00:00:00Z   # 6 programas (familia_tipo)
python -m programa_34.m4_variantes proyectos/ejemplo --generado 2026-12-08T00:00:00Z # 806 candidatos, 30 variantes
```

Visor de las variantes como grafos (página privada del usuario, posiciones con `nx.kamada_kawai_layout`):
https://claude.ai/artifact/ND7Q1wvusjsNioKZBSRvcg. El script que arma sus datos quedó fuera del repo
(scratchpad); si se quiere conservar, pasarlo a `herramientas/` (necesita numpy y scipy).

## Módulo 4 v2.1 (2026-12-08, rama `meta-v1`)

Correcciones de la crítica de la v2 (arquitectura 7,8 y código 8,0), antes del commit:
- **H1:** ningún piso queda sin habitable (regla dura). `requiere_en_planta` es condición, no descarte.
- **H2:** el módulo 4 lee `02_envolvente.yaml` (vigencia incluida): frente ≤ ancho útil y holgura del garaje
  lateral. En el ejemplo (2 autos) el garaje va siempre a la vía; con 1 auto el lateral cabe.
- **H3:** puntaje = afinidad (sin pares internos de fusión), privacidad (puerta directa), banda de catálogo e
  implantación preferida; lo no medible es `null` y se renormaliza.
- **H4:** `area_a` se reparte en varios receptores con tope en el máximo del catálogo.
- **H6:** la regla de planaridad con fachadas solo se exige si alguna implantación base es planar.
- **Código:** `Elegida` en lugar de diccionarios por `id()`, `clave_topologia`, oráculo independiente en M4-9,
  M4-16 a M4-18 y marcador `lento`.
- **Tras la crítica de la v2.1** (arquitectura 8,0, código 8,3): `comun/envolvente.py` es el único validador
  del 02 (un lote no edificable ya no rompe el módulo 4) y las fallas estructurales llevan el piso en la clave
  (una falla del 03 en un piso no tapa la de una variante en otro).
- **Ejemplo:** 635 candidatos, 66 variantes, 36 descartes. **Pruebas:** 365 (unos 19 s; 9 s con
  `-m "not lento"`).
- **Pendiente para llegar a 8,5** (críticas de la v2.1):
  - **arquitectura:**
    - huéspedes en planta 1 sin baño completo;
    - una fusión pierde la negativa de una parte (great room y medio baño);
    - el puntaje casi no discrimina (`privacidad` y `banda` constantes; `afinidad` 1,0 en 1 piso);
    - proporción entre pisos sin control;
    - 23 % de topologías repetidas entre programas hermanos;
  - **código:**
    - dividir `alternativas.py` en un subpaquete;
    - tipado de `Candidato` y `Resultado`;
    - fila en `descartadas` cuando a un grafo no le cabe ninguna implantación;
    - `max_cambios` sin `_ent`;
    - exigir `entradas.envolvente` cuando se pasa `envolvente`.

## Módulo 4 v2 (2026-12-08, rama `meta-v1`, sobre `7e18512`)

El módulo 4 se rediseñó con networkx según las decisiones D1–D11, que el usuario aceptó en bloque. Están en
`doc/meta_v1.md`.

- **Contratos:** `alternativas@2` y `variantes@4`.
- **networkx genera, valida y elige.**
  - Genera: reubicaciones entre pisos y fusiones solo de recintos contiguos.
  - Valida: planaridad de las `directa`, conexidad por piso y recorrido garaje → cocina.
  - Elige: puntaje por distancias (afinidad, privacidad y área) y diversidad por subárboles Weisfeiler-Lehman,
    con umbral y selección MMR.
- **Implantación:** las fachadas son nodos del grafo. Ejes: estar hacia el fondo o la vía, garaje de frente o
  lateral.
- **Programas casi iguales** (misma topología, útil a menos del 3 %): no generan variantes.
- **Ejemplo:** 1612 candidatos y 66 variantes (6 por programa en 11 programas; `familia_tipo-p1-opt` queda como
  casi igual de `p1-max`).
- **Pruebas:** 350, en unos 19 s. La meta tiene 28 pruebas; `META_BARRIDO=completo` barre los 192 briefs
  también en el módulo 4, unos 40 s. `FUZZ_MUESTRAS` vale 150 por defecto.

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
