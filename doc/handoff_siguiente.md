# Handoff para el próximo chat (programa_34)

> **2026-12-22, pausa:** solo el m5 hasta llevarlo a 8. Empezar en `doc/handoff_m5_a_8.md`.

Fecha: 2026-12-22. **Leer primero la sección «Empezar aquí (2026-12-22, última)».** Lo demás es historia y detalle.

## Empezar aquí (2026-12-22, última): plan de m4 y m5 en curso

Último commit `38fd52a` (local, sin push). Suite: 815 pasan + 1 xfail (p1-max sin planta). Medir siempre con
`python -I herramientas/medir_m4_m5.py <tmp> --json x.json --base base.json` (mediana de 3 semillas; revertir lo que
salga PEOR fuera del rango). Línea base vigente: plantas 13/30, circulación 2 pisos 22,6 %, 1 piso 30,6 %,
sin-puerta 8,6 m², exceso 12,1 %, caen en el 06: 0, pasan el 07: 13.

Plan: `doc/plan_m4_m5_2026-12-22.md`; críticas: `doc/criticas_plan_m4_m5_2026-12-22.md`; decisiones M1–M6 en
`doc/decisiones_pendientes.md`. Hecho: fases 0, A, A2 y B1 (ver la bitácora).

**Siguiente:**
1. Fase B (circulación), lo grande: otro empaque de franja. Los bolsillos interiores (45 % de la circulación) salen
   de satélites chicos en filas propias; probar columnas de satélites contra el muro exterior o junto al pasillo
   (pila con varios anfitriones) y la M1 (planta baja sin pasillo: vestíbulo → great room), con el arnés.
2. M2 (cola del pasillo como vacío): solo rinde junto a un final de franja (casa en L); hoy los finales son el 8 %.
3. M3 no actúa en el m4 (lo decide el m3): llevarla a la sesión de m3 o como regla de geometría en el m5.
4. Fase C: el 04 publica `bano_compartido` y `ala_privada` (M5); cota de huella para p1-max.
5. Fase D: recorte de la planta alta alineado con muros de abajo.

## Historia: Empezar aquí (2026-12-22, noche): tras la ronda 4

**Reglas de siempre:** español, por etapas, nunca créditos (pedir `/usage` antes de algo caro; trabajar bajo el
85 %), no tocar el catálogo sin aprobación, contratos solo aditivos, commit por paso con la suite en verde, push
solo a `m5-distribucion` cuando el usuario lo pida (los commits de hoy están solo en local). Python:
`.venv/bin/python`.

**Estado.** Rama `m5-distribucion`, último commit `d8acef5`. Suite: `.venv/bin/python -m pytest -q -m "lento or
not lento"` → **799 pasan**. Ejemplo regenerado con `--generado 2026-12-22T00:00:00Z`: 17 plantas, **12 pasan**.
Mejores: p1-min-v3 (0,607), p2-opt-v5 (0,527), p2-max-v5 (0,68).

**Hecho:** tercera vuelta de críticos (`doc/criticas_m0_m1_m2_m6_m7_2026-12-22c.md`) y ronda 4: decisiones 17–27
aprobadas, más los S de m7, m6 y m0. El detalle está en `doc/bitacora_10_dias.md` y `doc/decisiones_pendientes.md`.

**Meta: no cumplida.** Notas antes de la ronda 4:

| módulo | nota | estado |
|---|---|---|
| m0 | 7,85 | — |
| m1 | 8,03 | cumple |
| m2 | 8,27 | cumple |
| m3 | 7,67 | nota vieja |
| m4 | 7,33 | — |
| m5 | 6,29 | nota vieja |
| m6 | 7,83 | — |
| m7 | 7,5 | arquitectura 7,0 |

**Siguiente:**
1. Con `/usage`, cuarta vuelta de críticos de m0, m6 y m7 para medir la ronda 4.
2. S que quedan:
   - m6:
     - partir `aberturas.py` (745 líneas) en muros, puertas y ventanas;
     - un validador común del 06 con el m7;
     - carpintería: `acceso_min` 0,6 con plegables, dos hojas con mínimo 1,2, la hoja de la cortafuego que
       bloquea el pasillo, el barrido contra el mueble.
   - m2:
     - huecos interiores en `_normalizar`;
     - coherencia de edificable y pisos en `validar_envolvente`;
     - el aviso del garaje contra 6,40 y uno de «frente justo»;
     - el ancho útil por el mayor lado corto;
     - que m4 use el largo de `borde_m`.
   - m1: pruebas propias de `validar_sitio`, con las zonas.
   - m7: partir `evaluar` y `_fallas_planta` (GeomPlanta).
3. Sesiones de **m5** (lo que más arrastra):
   - circulación > 20 % en 16 de 17 plantas;
   - circulación en piezas;
   - 25b (retiros de 15/20 ft);
   - garaje de 6,6 × 6,6.

   Después, **m3/m4**: las decisiones de catálogo 1–5 y las citas CRC 2025 del catálogo.
4. Decisión 20, segundo nivel (`movilidad_reducida` en el 06); 15 y 28 siguen pospuestas (la 28 es solo un aviso
   del m0).
5. Normas citadas con fuentes secundarias: R328, R309 y R318. Confirmarlas con el texto oficial.

## Historia: Empezar aquí (2026-12-22, tarde): tras la ronda 3

**Reglas de siempre:** español, por etapas, nunca créditos (pedir `/usage` antes de algo caro; trabajar bajo el
85 %), no tocar el catálogo sin aprobación, contratos solo aditivos, commit por paso con la suite en verde, push
solo a `m5-distribucion` cuando el usuario lo pida. Python: `.venv/bin/python`.

**Estado.** Rama `m5-distribucion`. Suite: `.venv/bin/python -m pytest -q -m "lento or not lento"` → **745 pasan**.
Ejemplo regenerado con `--generado 2026-12-22T00:00:00Z`: 17 plantas, **12 pasan** el 07 (las 5 que caen tienen
defectos reales que vienen del m5: circulación en piezas, baños sin acceso o sin dormitorio).

**Hecho hoy (tarde):** segunda vuelta de críticos (notas en `doc/notas_criticos.yaml`, hallazgos en
`doc/criticas_m1_m2_m6_m7_2026-12-22b.md`) y ronda 3 de arreglos S (detalle en `doc/bitacora_10_dias.md`).

**Meta: no cumplida.** Notas vigentes (antes de la ronda 3): m0 7,75 (vieja) · m1 7,75 · m2 7,9 · m3 7,67 (vieja)
· m4 7,33 · m5 6,29 (vieja) · m6 7,53 · m7 6,97. Contratos y dry run en verde para los 8.

**Siguiente:**
1. Con `/usage`, pase de críticos de m0, m1, m2, m6 y m7 para medir la ronda 3 (m1 y m2 están a ≤ 0,25).
2. Sesiones de **m5** (lo que más arrastra: circulación > 20 % en 16 de 17 plantas, circulación en piezas que solo
   se tocan por una esquina, baños compartidos) y **m4** (circulaciones 6,0, normativa 6,5). Luego m3 (normativa 7,0).
3. Decisiones del usuario: 15 y 17–27 de `doc/decisiones_pendientes.md`.
4. Pendiente S del m6: partir `aberturas.py` (> 600 líneas) y README con el contrato del 06; vano a la cocina en las
   plantas con cruces; cumplimiento de luz de la cocina; barrido contra el mueble principal.

## Historia: Empezar aquí (2026-12-22): pase de críticos de m1, m2, m6 y m7

**Reglas de siempre** (memoria del usuario): responder en español; avanzar por etapas. **Nunca usar créditos**: antes de
algo caro (críticos, `verificador-meta`), **pedir la lectura de `/usage`** (solo el usuario la puede correr) y
trabajar solo bajo el 85 % de la sesión de 5 h y de la semana (Team; la semana se reinicia el miércoles a las 3:00).
No tocar el catálogo (`catalogo_espacios.yaml`, `alternativas.yaml`, valores de `factores.yaml`) sin aprobación;
contratos solo con cambios aditivos. Commit por paso, con la suite en verde; push solo a `m5-distribucion`, sin
force-push ni unir PRs. Python: `.venv/bin/python`.

**Estado.** Rama `m5-distribucion`, último commit `4ea6bfe`, **17 commits locales sin push** (el usuario no lo ha
pedido). Pipeline 0 → 7 completo; suite: `.venv/bin/python -m pytest -q -m "lento or not lento"` → **707 pasan**
(~46 s; el dry run 0 → 7 byte a byte es `tests/test_pipeline.py`). Ejemplo regenerado con
`--generado 2026-12-22T00:00:00Z`: 17 plantas, las 17 pasan el 06 y el 07.

**Hecho el 2026-12-22** (detalle en `doc/bitacora_10_dias.md`):
- Pase de críticos en `de8ce90`: m0 7,75, m1 7,4, m2 7,6, m6 7,0, m7 6,4 (`doc/notas_criticos.yaml`; resumen de
  hallazgos en `doc/criticas_m0_m7_2026-12-22.md`). Ninguno llega a la meta (promedio ≥ 8 y ningún crítico < 7,5).
- **Ronda 1** (lo que no pedía decisión): `c5093fc` validadores en `comun/` y entradas mal formadas
  (`tests/test_entradas_malformadas.py`); `f664f46` m6 (vidrio 0,85, egreso, tope R302.1 por muro, garaje nunca a
  dormitorio, bolsillo, manija, closets anchos, garaje satélite, portón centrado, patio); `9fbce19` m7
  (`ajuste_area`, circulación 30 % / alerta 20 %, cocina fuera de habitables, pisos_max, huella de todos los pisos) y
  `frente_m` en m1.
- **Ronda 2** (decisiones 11, 12, 13, 14 y 16): `230b3ae` `frente` en el 02 + aviso en m5 y `lateral_via`;
  `8739019` `bisagra`, `montaje`, `ventilacion_mecanica` en el 06; `cb40418` `recorridos` en el 06;
  `82553f4` severidad dura/blanda en m7 (`lado_catalogo` y `cruce_recorrido` blandas, −0,03).

**Siguiente paso: volver a pasar los críticos** (las notas de m1, m2, m6 y m7 son viejas: son de `de8ce90`).
1. Pedir `/usage` al usuario. Según la lectura de la sesión: bajo ~60 % → pase completo; 60–75 % → solo m6 y m7
   (los que más cambiaron); sobre 75 % (o semana sobre 85 %) → no lanzar nada.
2. Críticos por módulo (los mismos del pase anterior): m1 arquitectura + código; m2 normativa + arquitectura + código;
   m6 normativa + código + circulaciones + carpintería; m7 arquitectura + normativa + código. Lanzarlos en paralelo
   (un mensaje con varias llamadas a Agent). A cada uno: qué cambió desde `de8ce90` (las rondas 1 y 2, arriba), las
   rutas del módulo, sus datos y su salida del ejemplo, y pedir nota de 0 a 10 + hallazgos marcados S (solo
   código/datos) o D (decisión del usuario). No pasarles la conclusión propia.
3. Registrar las notas en `doc/notas_criticos.yaml` con el commit evaluado, resumir los hallazgos en un
   `doc/criticas_*.md` nuevo, y correr `verificador-meta` (también con `/usage`).
4. Proponer al usuario la ronda siguiente (S sin preguntar; D en `doc/decisiones_pendientes.md`).

**Pendiente del usuario:** decisión 15 (`teletrabajo: 1` en el arquetipo: cambia el 00 y todo lo que sigue;
recomendé evaluarla) y las 1–10 de `doc/decisiones_pendientes.md`. Propuesta de mobiliario: recordarla tras unir el
PR #1.

**Avisos útiles.**
- Estimación local de tokens: `/private/tmp/claude-502/s/649369308776/scratchpad/tok.py` (puede no existir en otro
  chat; es solo una estimación, `/usage` manda). Al cierre de este chat: sesión ~65 %, semana ~11 %.
- Fuzz de entradas mal formadas: los casos viven ya en `tests/test_entradas_malformadas.py`.
- Para regenerar el ejemplo: `python -m programa_34.mN_... proyectos/ejemplo --generado 2026-12-22T00:00:00Z` en
  orden m0 → m7 (m5 tarda ~6 s). Al cambiar la normativa o el 02 cambian solo los `meta` de 01–05.
- 16 de 17 plantas tienen circulación > 20 % (advertencia del 07): es el punto débil que más arrastra las notas de
  arquitectura y circulaciones; su arreglo es del m5 (D-M5-14), no de m6/m7.

## Historia: empezar aquí (2026-12-10, D1 del plan de 10 días)

**Leer primero `doc/plan_10_dias.md`.** Decisión del usuario (2026-12-09): **un solo arquetipo** (`familia_tipo`) y
**confirmar el pipeline completo primero**; las decisiones 1–7 del plan siguen pendientes (shapely, normativa
sintética, pendiente fuera, puertas en m6, m7 sin escribir datos/, fuera de v1 de m7, críticos por módulo).
Antes de trabajar: pedir `/usage` al usuario (nunca créditos; parar al 85 % de la sesión de 5 h o de la semana).

**m0 hecho (sin pruebas todavía):** `programa_34/m0_brief/` (`brief.py` núcleo puro, `aplicacion.py`, CLI
`python -m programa_34.m0_brief proyectos/ejemplo`), datos `datos/esquema_brief.yaml` y
`datos/perfiles/california/arquetipos_familia.yaml`, entrada `proyectos/ejemplo/insumos/brief.yaml`. Con la entrada
vacía reproduce los `briefs` del `00_brief.yaml` actual (verificado en un temporal). **El 00 del ejemplo NO se
regeneró** a propósito: se regenera una sola vez cuando existan m0, m1 y m2 (cambian los hashes de 03/04/05).
**Pruebas de m0 hechas (2026-12-21, 37 en `tests/m0_brief/test_brief.py`).**
**m1 v1 hecho (2026-12-21):** ver `doc/bitacora_10_dias.md`. **m2 v1 hecho (2026-12-22).**
**Ejemplo regenerado con m0 → m5 (2026-12-22): solo cambió `meta` en 03/04/05.** **m6 y m7 v1 hechos (2026-12-22); dry run 0 → 7 byte a byte (`tests/test_pipeline.py`).**
**Pase de críticos hecho (m0 7,75, m1 7,4, m2 7,6, m6 7,0, m7 6,4) y ronda 1 aplicada (commits `c5093fc`,
`f664f46`, `9fbce19`) y ronda 2 (11, 12, 13, 14 y 16; commits `230b3ae` a `82553f4`; ver la bitácora).
Siguiente: decidir la 15 (`teletrabajo`) y, con `/usage`, volver a pasar los críticos de m1, m2, m6 y m7.**

## Empezar aquí (2026-12-10, estado de m5)

**Dónde estamos.** Módulo 5 (distribución), etapa 3 cerrada y decisiones a, d, e, g aplicadas.
- Rama de trabajo: **`m5-distribucion`**, con push. Los 5 commits de la tarea en la nube (rama
  `m5-etapa3-decisiones`) se unieron por fast-forward el 2026-12-10 y esa rama se borró.
- PR #1 (`m5-distribucion` hacia `meta-v1`) sigue sin unir; ya incluye estos commits.
- Verificado en la Mac el 2026-12-10: 492 pruebas pasan; el 05 sale igual al regenerarlo.

**Nota del módulo 5: 6,5 medida** (7 críticos al cierre de la etapa 3: arquitectura 6,5, circulaciones 6,
estructura 5,5, carpintería 5,5, mobiliario 6,5, normativa 7, código 7). **~6,7 estimada** con la rama de la nube
(sin pasar críticos): mobiliario ~7, normativa ~7,5, código ~7,5. Meta: 8.

**Métricas actuales** (mediana de 270/300/330 intentos con `herramientas/ruido_etapa3.py`):

| Meta | Hoy | Objetivo |
|---|---|---|
| Plantas | 17 de 30 (p1-max 1 de 6) | ≥ 20; p1-max ≥ 3 |
| Circulación | 26,5 % (1 piso 29,4 %) | 16–20 % |
| Circulación sin puerta | 4,5 % | 0 |
| Directas | 56,3 % | ≥ 70 % |
| Construida sobre el 04 | +13,4 %, 9 plantas > 15 % | ≤ 15 % en todas |
| Cruces (definición nueva / vieja) | 2 pisos 1 / 21; 1 piso 1 / 6 | 0 |
| Baño compartido (puertas) | 3,0 m | ≤ 3 m en todas |
| Apoyo muros altos / apoyo de carga | 54 % / 61,5 % | ≥ 90 % / 100 % |
| Arriostramiento máx. | 7,2 m | ≤ 7,6 m (cumple) |
| Tiempo de una corrida (Mac) | **6,44–6,61 s** | ≤ 6,45 s (**en el límite**) |

**Decisiones del usuario vigentes** (además de D-M5-1 a 23 y `plantas@2`):
- Sí a (a) lado/largo mínimo de dormitorios como aviso, (d) escalera solo por el muro del descanso, (e) apoyo del piso
  alto (quedó como peso `apoyo: 0.1`: como regla perdía 6 plantas), (g) barrido de la reserva (no sirvió: 6–8 % no
  suma p1-max; queda 4 %).
- **No** a `norte_deg` (orientación norte): no agregarlo nunca.
- (b) negativas sala–principal: solo medir `social_contiguo` (catálogo congelado). (c) posición de puertas en el 05:
  etapa 4, junto con las composiciones de mobiliario (tras unir el PR #1).
- **Nunca usar créditos (uso extra).** El usuario pega `/usage` al empezar el día y antes de cada actividad cara;
  se sigue programando mientras quede bajo el 85 % de la sesión de 5 h y de la semana (`doc/presupuesto_tokens.yaml`, `verificador-meta`).
- Reglas de trabajo: avanzar por etapas, un commit por paso con tabla antes/después, revertir lo que empeora (regla de
  entrada del arnés), no tocar el catálogo, contratos aditivos, no hacer push sin permiso.

**Siguiente, en orden:**
1. Revisar p2-opt-v4 (con el paso a: circulación 32,9 → 21,3 %,
   directas 60 → 30 %).
2. **Recuperar tiempo** (hoy en el límite): no llamar a `evaluar` cuando la cota del puntaje no puede superar a la
   mejor planta (propuesta de la crítica de código). Salida idéntica.
3. Lo que más sube la nota (lista completa en «Críticos de cierre», más abajo):
   - circulación: pasada de cierre sobre circulación sin puerta (callejones, pasillos dobles); en planta baja de 2
     pisos, pasillo solo hasta la franja social;
   - cruces: definición intermedia (`tramo_privado_m` ≤ 0,6 para visitas y servicio; familia sin pasar por la sala
     formal) y borrar la cláusula «todas las celdas de puerta»;
   - baño compartido como regla (puerta a la circulación o a cada dormitorio; ≤ 2 puertas en baño < 6 m²);
   - apoyo del piso alto desde la generación (recorte que coincida con un muro de abajo), no como regla;
   - código: servicio por dato y no por texto; monotonía con la tupla (servicio, puntaje); dibujar `vacios_m`;
   - carpintería y normativa: closets para colgar ≥ 0,72 m a ejes; citas CRC 2025; vacío interior no es egress.
4. Pasar los 7 críticos (`doc/criticos.md`) y dar la nota.
5. Después: análisis de los módulos 0, 1, 2, 6 y 7 para el plan de los próximos 10 días. Recordar al usuario la
   propuesta de composiciones de mobiliario cuando se una el PR #1.

**Verificar en 1 minuto:**

```bash
git switch m5-distribucion
source .venv/bin/activate
python -m pytest -q                                   # 492 pruebas
python -m programa_34.m5_distribucion proyectos/ejemplo --generado 2026-12-08T00:00:00Z   # ~6,5 s, 17 plantas
git diff --exit-code proyectos/ejemplo/05_plantas.yaml   # sale igual
python -I herramientas/ruido_etapa3.py /tmp/ruido --json /tmp/ruido/base.json   # línea base del arnés
python -I herramientas/dibujar_plantas.py proyectos/ejemplo/05_plantas.yaml proyectos/ejemplo/04_variantes.yaml /tmp/png
```

**Archivos clave del módulo 5:** `programa_34/m5_distribucion/` (`generador.py` búsqueda y franjas, `casa_en_l.py`
vacíos y recorte, `reglas.py`, `metricas.py`, `recorridos.py` cruces, `metricas_estructura.py`), datos en
`datos/perfiles/california/distribucion.yaml`, contrato en `doc/handoff_modulo5.md` (§3.2, §7, §7 bis), críticos en
`.claude/agents/` y `doc/criticos.md`.

## Corrida en la nube 2026-12-09 (decisiones a, d, e, g)

Rama `m5-etapa3-decisiones` (desde `m5-distribucion`; unida a ella por fast-forward y borrada el 2026-12-10). Tarea programada sin
supervisión. Un commit por paso; el 05 del ejemplo regenerado en cada uno; **492 pruebas** pasan.

| Paso | Commit | Resultado |
|---|---|---|
| a) lado mínimo de dormitorios | `1c11031` | **Entró.** `lado_min_m` dorm/huéspedes 3,0 y principal 3,6; `largo_min_m` (nuevo, opcional) 3,6 y 4,2, con tope por área (`modelos.minimos_mobiliario`). Avisos de mobiliario 14 → 5: se van los falsos (principal 4,8×3,6 y 6,0×3,6; dorm 4,8×3,0 y 4,2×3,0), aparece p1-min-v6 dorm_1 3,0×3,0 (y los principales 3,6×3,6 de p2-min-v1/v2 y p1-min-v5/v6). |
| d) escalera por el muro del descanso | `e3ebb3b` | **Entró.** `reglas.descansos` da el lado corto con descanso; el grafo y la regla `escalera` lo usan; en `adyacencias` el par con vínculo publica solo ese muro y el resto va en otra fila con `null`. Solo cambian filas de `adyacencias`. |
| e1) vacíos de arriba abajo + `apoyo_carga_pct` | `d8a6820` | **Entró, 05 idéntico** (más el campo nuevo). `casa_en_l.py` con funciones puras; sin reversión. `apoyo_carga_pct` media 2 pisos 60,7 %. |
| e2) recorte ≤ 1,2 m y nunca sobre el garaje | `00941bc` | **Regla dura revertida** (17 → 11 plantas; solo el tope de 1,2 m pierde 4, solo el garaje pierde 9). **Entró como peso** `apoyo: 0.1` (en `PESOS_OPCIONALES`): apoyo_carga 60,7 → 61,5, efecto chico. |
| g) `reserva_huella_pct` 6–8 % en 1 piso | — | **No se aplica** (copias en /tmp/r6 y /tmp/r8, módulos 3–5). p1-max útil 136,1 → 133,3 (6 %) → 130,5 m² (8 %); plantas 17 / 17 / 17, p1-max **1 / 1 / 1** de 6 (con 8 % sale v3 en vez de v2), ninguna de 1 piso perdida. Las otras 5 p1-max siguen fallando por `reparto` y `envolvente`. |

Arnés (`herramientas/ruido_etapa3.py`, mediana de 270/300/330 intentos; rango de la línea base entre paréntesis):

| Meta | Línea base | Final |
|---|---|---|
| plantas (p1-max) | 17 (1) | 17 (1) |
| puntaje | 61,5 (0,6) | 63,5 |
| circulación % | 27,2 (0,2) | 26,5 |
| circulación 1 piso % | 29,4 | 29,4 |
| sin puerta % | 5,1 (0,2) | 4,5 |
| sobrante % | 0,7 (0,1) | 0,9 |
| directas % | 57,4 (0,4) | 56,3 |
| construida exceso % (> 15 %) | 13,8 (10) | 13,4 (9) |
| cruces 2 pisos / 1 piso | 21 / 6 | 21 / 6 |
| puertas_privadas_m | 2,6 (0,1) | 3,0 |
| circulación privada extra % | 7,3 | 7,2 |
| apoyo_muros_altos % | 51,2 (2,7) | 54,1 |
| apoyo_carga % | — | 61,5 |
| arriostramiento máx. m | 7,2 | 7,2 |
| una corrida sola (esta máquina) | 14,0 s | 14,0 s |

Notas:
- **Tiempo:** la máquina de la nube es ~2,2 veces más lenta que la Mac (14,0 s contra el tope de 6,45 s); se usó
  como regla «no subir más de ~10 % sobre la base local». Ningún paso la subió.
- **El paso a empeora directas (−1,1), puertas_privadas_m (+0,4, sigue en la meta ≤ 3) y sobrante (+0,2)** más que
  el rango; entró porque circulación, sin puerta, construida > 15 % y apoyo ganan claramente y quita los avisos
  falsos. Casi toda la caída de directas es p2-opt-v4 (circulación 32,9 → 21,3, directas 60 → 30): revisar.
- Ninguna planta sube su circulación > 3 puntos ni gana un cruce de servicio en ningún paso.

**Pendiente:**
1. Apoyo del piso alto: con peso 0,1 la búsqueda casi no lo mueve (61,5 %, meta 100). Probar peso mayor o resolverlo
   en la generación (recorte que coincida con un muro de abajo, garaje bajo la franja con escalera) antes de volver a
   intentarlo como regla.
2. p1-max: la reserva del 03 no es la palanca (6–8 % no suma plantas); el cuello es `reparto`/`envolvente` en el 5.
3. p2-opt-v4: directas 30 % tras el paso a.
4. Lo que seguía de la etapa 3 (circulación 27 %, definición de cruces, baño compartido como regla, carpintería,
   normativa) sin cambios.

## Empezar aquí (nuevo chat, escrito al cierre del 2026-12-09)

**Dónde estamos.** Rama `m5-distribucion`, con push y **PR #1** hacia `meta-v1` sin unir. Lo último:
`d84afd1` (etapa 3.0) y el commit de los críticos especialistas. Nada sin push.

**Hecho hoy** (detalle más abajo, en «Próximo chat: por dónde seguir»):
1. Decisiones D-M5-1 a 23 revisadas: todas aprobadas salvo D-M5-23, que cambió a suite en cadena (dormitorio ↔
   vestier ↔ baño).
2. Etapa 1: suite en cadena (solo datos).
3. Etapa 2: `reserva_huella_pct: 4.0` para 1 piso en el 03; p1-max ya tiene planta.
4. Etapa 3.0: refactor de `generador._piso` con salida idéntica y línea base medida.
5. Siete críticos especialistas con protocolo común (`doc/criticos.md`) y dibujo de plantas en PNG.

**Corrida completa del resto de la etapa 3 (aprobada el 2026-12-09; plan revisado tras arquitectura 6,5,
circulaciones 6,5 y código 6,5).** Decisión del usuario: **`plantas@2`** (anexos y vacíos cambian el significado de
`rect_m` y `huella_m`). Orden:
- **Fase 0 (salida idéntica):** arnés de ruido (`herramientas/ruido_etapa3.py`: intentos 270/300/330, mediana);
  prueba de cobertura de la huella; pesos opcionales (`cruces`, `puertas_privadas`); `Contexto.es_satelite` único.
- **Fase 1 (solo `medido`, peso 0):** `cruces` (definición nueva y vieja), `puertas_privadas_m`,
  `ala_privada_terminal`, `circulacion_exceso_m2`, estructurales.
- **Fase 2:** búsqueda monótona (nueva línea base).
- **Fase 3:** zonificación tract (1 piso: social primero, ala privada al fondo; sala formal a la vía) → huecos con
  tipo → bolsillos (nunca entre dos recintos con vínculo directo) → lado mínimo por tipo (tope automático por área) →
  recorte del pasillo → anexos (útiles: closet frente ≥ 1,2; vestíbulo solo en el principal; medir área efectiva) y
  pasada de cierre (anexo → recinto social → vacío → sobrante ≤ 1,5 %) → casa en L (vacío ≥ 1,8 m de lado y ≥ 4 m²,
  planta baja en la esquina de la vía, arriba solo sobre vacío) → baño compartido → construida 15 % → escalera pegada y
  suite partida (al final, más riesgo) → servicio como regla dura (si deja una variante sin planta, aviso) →
  cobertura (las 14 sin planta).
- **Avance de la fase 3:** zonificación tract probada y **revertida** (sin peso de cruces no cambia ninguna planta de
  1 piso: la franja social manda lo social al fondo; con peso, no baja cruces y cuesta 1,7 de directas). Se adelanta
  el peso `cruces: 0.15` (commit propio): cruces nuevos 1 piso 4 → 2, 2 pisos 6 → 5, directas 54,4 → 53,8.
  Tolerancia de construida 20 % pierde 4 plantas y 15 % pierde 8 (y la p1-max): queda en 25 hasta bajar la
  circulación. Casa en L (`vacios_m`, adelantada): 17 plantas, directas 57,0, cruces 2 pisos 2 y 1 piso 1; la
  circulación media no baja (27,5) y las plantas con construida > 15 % suben de 8 a 10.
  Recorte del pasillo junto al vacío (B1): circulación 27,1, construida +13,5 %, arriostramiento 10,8 → 9,6 m.
  Lado mínimo por mobiliario (`espacios.<tipo>.lado_min_m`, tope automático por área): como regla dejaba sin planta
  3–4 variantes y la p1-max (también solo con el principal); queda como aviso `medido.bajo_lado_mobiliario` y peso
  opcional `mobiliario: 0.1`: dormitorios bajo su lado 20 → 11, circulación 26,4, construida +13,0 %, cruces 2 pisos 1;
  directas 57,0 → 54,2.
  Peso `puertas_privadas: 0.1`: baño compartido 4,0 → 2,6 m (meta ≤ 3), directas 57,4; circulación 27,2, construida
  +13,8 %, dormitorios bajo su lado 13.
  Servicio como regla: entre las válidas gana la que no cruza garaje → cocina; si ninguna, aviso (p2-max-v6). Fachada
  contra un vacío cuenta como exterior. Cobertura: p2-opt-v1/v2 a una falla de fachada (dorm_2 junto al principal),
  p1-min-v4 a la del garaje a la vía; las p1-max por envolvente; p2-min-v5 y p1-min-v1/v2 por construida.
  Cierre: barrido de `reserva_huella_pct` del 03 (copias, módulos 3–5): 0 % y 2 % pierden la p1-max-v2 (16
  plantas); queda en 4 % (no se cumple la regla de retiro). No se hicieron en esta corrida: bolsillos, huecos con
  tipo, anexos, escalera pegada, suite partida (`partes`).
- **Críticos de cierre (2026-12-09), nota del módulo 5: 6,5** (arquitectura 6,5; circulaciones 6; estructura 5,5;
  carpintería 5,5; mobiliario 6,5; normativa 7; código 7). Corregido en el cierre: medición del arriostramiento
  (máx. 9,6 → 7,2 m, todas ≤ 7,6) y vacíos solapados. Pendiente, por impacto:
  1. Circulación 27 % (meta 16–20): pasada de cierre sobre la circulación sin puerta (callejones, pasillos dobles);
     en planta baja de 2 pisos, pasillo hasta la franja social. Sin esto no llega la construida al 15 %.
  2. Definición de cruces: la cláusula «todas las celdas de puerta» premia más pasillo (Goodhart; vieja 2 pisos 21).
     Circulaciones propone `tramo_privado_m` ≤ 0,6 para visitas/servicio y familia sin pasar por la sala formal.
  3. Baño compartido como regla: puerta a la circulación o a cada dormitorio (p2-max-v1, v3, p1-max-v2 dejan un
     dormitorio sin baño); ≤ 2 puertas en baño < 6 m²; `puertas_privadas_m` ≤ 3 en todas (hoy 7,2 en p2-min-v1/v2).
  4. Estructura: bordes del piso alto sobre muro de abajo (recortes de 2,4 m caen dentro del garaje); separar
     `apoyo_carga_pct` (exteriores + pasillo, meta 100) de tabiques; apilados ≥ 67 %.
  5. Código: vacíos decididos de arriba abajo sin mutar ni revertir (`casa_en_l.py`), servicio por dato y no por texto,
     pruebas de `_recorte_pasillo` y monotonía con la tupla (servicio, puntaje); dibujar `vacios_m`.
  6. Carpintería: closets para colgar ≥ 0,72 m a ejes; closet que solo abre por la punta (p2-opt-v6).
  7. Normativa: citas a CRC 2025 (R310→R319, R311→R318, R304→R312, R303→R325); vacío interior no es fachada de egreso;
     medidas `puertas_separacion_garaje` y `habitable_sobre_garaje`.
  **Decisiones para el usuario:** (a) mobiliario dice que el lado mínimo 3,6/4,2 da 13 avisos falsos y empuja a
  cuadrados: propone dorm 3,0 y principal 3,6 más un `largo_min_m` (dorm 3,6); (b) negativas sala–dorm_principal y
  sala_familiar–dorm_principal (catálogo congelado); (c) posición de cada puerta en el 05 (etapa 4); (d) escalera con
  vínculo solo en el muro del descanso (contrato); (e) recorte del piso alto: regla de apoyo (estructura recomienda);
  (f) `norte_deg` en el 02 cuando exista el módulo 6; (g) `reserva_huella_pct` 6–8 % para 1 piso (p1-max por
  envolvente).
  **Resueltas por el usuario (2026-12-09):** sí a (a) dorm 3,0 / principal 3,6 + `largo_min_m` (dorm 3,6; principal 4,2
  donde cabe), (d) escalera con vínculo solo en el muro del descanso, (e) apoyo del piso alto en dos pasos (vacíos de
  arriba abajo + `apoyo_carga_pct`; luego recorte ≤ 1,2 m y nunca sobre el garaje, como regla o peso si pierde
  plantas), (g) barrido de `reserva_huella_pct` 6–8 % en 1 piso. **No** a (f) `norte_deg`: no se agrega. (b) y (c)
  quedan como recomendé: b solo medir `social_contiguo`; c en la etapa 4.
- **Regla de entrada:** la mediana de 270/300/330 intentos no empeora más que el rango de la línea base en ninguna
  meta; por planta, ninguna sube su circulación > 3 puntos ni gana un cruce de servicio; la cobertura neta no baja. Lo
  que no entra se revierte sin commit y va al informe con números.
- **Cierre:** los 7 críticos y nota del módulo. Pronóstico de arquitectura: 7–7,5.

**En curso: etapa 3.1, franjas a medida, rediseñada el 2026-12-09 tras 5 críticos** (circulaciones 6, estructural 6,
mobiliario 6, arquitectura 6,5, código 6,5). Diseño y críticas en el scratch de esa sesión; lo que vale está aquí.
- **Desglose de la circulación (28,2 %):** pasillo 11,2; recintos chicos solos en una fila ~5,4 (closet_blancos,
  cuarto_maquinas, despensa); final de franja ~4,0; filas parciales sociales ~2,9; dormitorios más angostos que su
  franja ~2,7; descanso de la escalera 1,0; sobrante 0,8. `circulacion_max_pct: 20` deja el componente en 0 para
  toda planta > 20 % (con 40: 27,3 %, cruces 2 pisos 18 → 12).
- **Fuera:** la 3.1d (recortar en planta alta el borde exterior de la franja de la escalera): muros de arriba sin
  muro debajo, casa irregular (CRC R301.2.2.6).
- **Commits, en orden** (tabla antes/después en cada uno; tiempo ≤ 6,45 s; no perder ninguna de las 16 plantas):
  1. Medida `circulacion_sin_puerta_m2` (**hecho**, commits `3f01aa0` y 1b tras la crítica de circulaciones 6/10:
     recintos atravesados desde la entrada y el garaje, mínimo exacto por piso, descanso protegido): 204,8 m²,
     5,9 % de la huella sin garaje, > 0 en las 16 plantas.
  2. `circulacion_max_pct: 40` (dato; **hecho**: circulación 27,3 %, sin puerta 5,2 %, cruces 2 pisos 13, 1 piso 9).
  3. `empacar` devuelve sus huecos con tipo (`parcial`, `antes_escalera`, `lado_escalera`, `final`), salida igual.
  4. Bolsillos en `bolsillos.py` (pasada después de `_estirar_franjas` y la franja social, antes de `_absorber`; plan B:
     empaque de hoy). Predicado único `es_bolsillo`: < `SATELITE_M2` (3,0), sin fachada, con vecino con vínculo, no
     húmedo salvo `medio_bano`. Junto a su vecino con vínculo (despensa → cocina, máquinas → garaje o mudroom,
     blancos entre dormitorios); nunca en el descanso, el vestíbulo ni el muro de mesones; abre por su lado largo con
     frente ≥ 0,9; despensa walk-in con lado corto ≥ 1,8 o reach-in de 0,6; máquinas con 0,76 × 0,76 libres delante.
  5. Escalera pegada al pasillo: lado corto de la U al pasillo (el pasillo es el descanso), la escalera es pieza de su
     fila con un compañero (la tira de 0,6 contra la fachada va primero a un bolsillo), franja de la escalera ≥ 4,2 en
     todos los pisos, no toca la fachada, ninguna puerta da solo al descanso.
  6. Lado mínimo por tipo como **dato** en `distribucion.yaml` (campo opcional): `dorm` y `dorm_huespedes` 3,6;
     `dorm_principal` 4,2 en opt y max.
  7. Métricas estructurales en `medido`, sin peso: `apoyo_muros_altos_pct` (≥ 90 %), `descanso_libre`, líneas de
     arriostramiento ≤ 7,6 m (los muros del pasillo son la línea interior).
- **Control de entrada de la 3.1:** circulación media ≤ 24 % (≤ 30 % en 1 piso) y `circulacion_sin_puerta_m2` = 0.
  Pronóstico (arquitectura): 24 ± 1 % con la 3.1; 19–21 % con la 3.2; la meta 16–20 % pide la casa en L.
- **Decisiones del usuario (2026-12-09):** `circulacion_meta_pct` **no por ahora** (crear el campo cuando una planta
  baje de 18 %); lado mínimo por tipo como dato **sí**; **casa en L sí, después de la 3.2**, acotada: un vacío
  rectangular en una esquina de cada huella, primero el garaje adelantado (campo `vacios_m` en `plantas@1`). El
  `recorte` actual (hasta 2,4 m sin muro debajo) no se toca: se mide y se decide en la 3.6. El cuarto de máquinas no
  lleva `exige_fachada`: va junto a su vecino con vínculo (garaje o mudroom).
- **Para la 3.2:** el closet como anexo no debe contarse dos veces (el área de `dorm` ya lo incluye); fondo del closet
  0,6 a ejes contra ≥ 0,72 de mobiliario (decide carpintería); el recorte del pasillo no puede borrar la línea
  interior de arriostramiento (manda estructura). **Para la 3.5:** franja ancha de la planta alta en dos capas
  (con fachada afuera, sin fachada contra el pasillo).

**Cómo trabajar cada paso (reglas acordadas con el usuario):**
1. Antes de cambiar nada, guardar la línea base: copiar el 05 al scratch y medir con
   `python -I herramientas/medir_etapa3.py proyectos/ejemplo/05_plantas.yaml proyectos/ejemplo/04_variantes.yaml --detalle`.
2. Programar el paso y regenerar el 05:
   `python -m programa_34.m5_distribucion proyectos/ejemplo --generado 2026-12-08T00:00:00Z`.
3. Correr `python -m pytest -q` (462 pruebas, ~30 s) y medir de nuevo.
4. Dibujar las plantas: `python -I herramientas/dibujar_plantas.py <05> <04> <carpeta del scratch>`.
5. Pasar los PNG y la tabla a los críticos que tocan según `doc/criticos.md`. Consolidar sus críticas, aplicar lo que
   cabe en el alcance y volver a medir.
6. Hacer un commit por paso, con la tabla antes y después en el mensaje.
7. Si un paso empeora una meta, o pide un dato nuevo, un cambio de contrato o tocar una decisión aprobada,
   **no entra sin el visto bueno del usuario**: mostrárselo con números y una recomendación.

**Preferencias del usuario:**
- Español.
- Avanzar por etapas y mostrar el plan o el diseño antes de programar.
- No ampliar el alcance sin preguntar.
- Al unir el PR #1, **recordarle la propuesta de composiciones de mobiliario** (etapa 4).

**Pendiente abierto:** calibrar la definición de cruce en el paso 3.3. Hoy, en 2 pisos, todos los cruces son del
recorrido familia, que atraviesa la sala formal abierta al comedor.

## Próximo chat: por dónde seguir (escrito el 2026-12-09)

**Dónde está todo:**
- `meta-v1` (en GitHub): m4 v3, la revisión del plan del catálogo, el README con los "Cambios al plan general" y
  **E1a hecha** (`revisar_catalogo()` con 5 avisos y `python -m programa_34.comun.catalogo_cli revisar <perfil>`;
  único aviso de California: `closet_blancos` sin acceso a un atravesable).
- `m5-distribucion` (en GitHub, **PR #1** hacia `meta-v1`, sin unir): el módulo 5 v1. Lo hizo una tarea en la nube la
  noche del 2026-12-08 ([tarea](https://claude.ai/code/routines/trig_014D65vN5D9YP3NMvywdwr9X), ya corrió). Esa
  sesión sigue suscrita al PR: un comentario en el PR la despierta.
- Nada sin push. No hay CI en el repo. `gh` no está instalado en esta Mac.

**Decidido el 2026-12-09** (detalle en `doc/handoff_modulo5.md` §7 bis; no volver a preguntar):
- D-M5-1 a 23 aprobadas, salvo **D-M5-23, que cambia**: suite en cadena `dorm_principal` ↔ `vestier` ↔
  `bano_principal` (directas) y `bano_principal`–`dorm_principal` **indirecta**. D-M5-20: 25 % hoy, meta 15 %.
- **p1-max:** se resuelve aguas arriba, en el 03 (margen de circulación para un piso).
- **PR #1:** otra ronda de calidad y después unir a `meta-v1`.

**Etapas siguientes, en orden** (mostrar el plan o el diseño antes de programar cada una):
1. **Suite en cadena (D-M5-23): hecha, sin commit.** Solo datos: catálogo `dorm_principal–bano_principal:
   indirecta`; en `distribucion.yaml` sale el vínculo dormitorio–baño y `vestier–bano_principal` pasa a `puerta`.
   03, 04 y 05 regenerados; 448 pruebas pasan (1 xfail), sin tocar código. El ejemplo da **15 plantas** (pierde
   `p2-max-v1-d1`). El fusionado `bano_vestier` abre al dormitorio con `vano` (opción A, aceptada).
   Commit en `m5-distribucion`.
2. **p1-max en el 03: hecha** (commits `1039a67` y el siguiente). Dato opcional `reserva_huella_pct` en
   `factores.yaml` (solo `1: 4.0`): capacidad útil = (huella − no útil) × (1 − reserva/100) × factor; solo pesa
   cuando la huella es el tope. 4 % es el menor valor que da planta a p1-max en un barrido de 2 a 6 % (3,5 % no
   alcanza: queda en el borde). Críticos del diseño: arquitectura 6, código 6,5 (corregidos: reserva sin el garaje,
   nombre `reserva_huella_pct` y no `holgura`, campo aparte en `Factores`, dos commits). Efecto: p1-opt y p1-max
   136,1 m² útiles (antes 141,8), construida 202,0; 814 candidatos en el 04; **16 plantas**, una de p1-max
   (`p1-max-v2-d1`), las otras 5 variantes de p1-max fallan por `reparto` y `envolvente` (etapa 3). Pruebas: 462,
   sin xfail. **Regla de retiro:** bajar la reserva a 0 cuando `circulacion_pct` de 1 piso llegue a 13,7 % o el 5
   recorte el pasillo (D-M5-14). Pendiente opcional (crítico de arquitectura): que el 03 marque p1-max como
   «colapsado en opt» en vez de emitir un gemelo; no se hizo (amplía el alcance).
3. **Etapa 3: ronda de calidad del 5. Plan aprobado el 2026-12-09** (tras críticos: arquitectura 6,5, código 6;
   con tres criterios nuevos del usuario). Un commit por paso con tabla de medidas antes/después; si un paso empeora
   una meta, mostrarlo antes de dejarlo entrar.
   - **3.0** Refactor de `generador._piso` por tareas (equilibrar, estirar franjas, pasillo) con salida idéntica;
     medición fuera del repo (scratch) con línea base, incluidas `cruces`, `puertas_privadas_m` y
     `circulacion_privada_pct`.
   - **3.1** Franjas a medida: ancho según el contenido, final de franja sin relleno (hoy 6,6 % de la huella sin
     garaje), escalera pegada al pasillo (el pasillo hace de descanso).
   - **3.2** Recorte del pasillo, decidido antes de estirar las franjas; llega al menos al descanso; no se recorta si
     une la franja social. **Criterio 2 del usuario:** en lo privado la circulación llega solo hasta la entrada de los
     dormitorios; lo sobrante lo absorbe el dormitorio como **anexo** (campo aditivo `anexos` en `plantas@1`: `closet`
     con 0,6 m de fondo, `vestibulo` con ≥ 0,9 m; tope 3 m² o 25 % del dormitorio; `area` y `lado_min` solo sobre el
     rectángulo principal; cuenta en la construida, no en la circulación). Aprobado.
   - **Control:** circulación ≤ 20 % por componente; si los huecos siguen > 6 %, proponer reabrir D-M5-1.
   - **3.3** Zonificación tract: sala formal hacia la vía por defecto (aprobado), franja social obligatoria con cocina
     y familiar, bloque garaje + mudroom (+ lavandería–mudroom), ala privada sin paso de visitas ni de servicio.
     **Criterio 3 del usuario (sin circulaciones cruzadas):** pasillo partido en tramos por puerta; caminos visitas
     (entrada → sala), servicio (garaje → cocina) y familia (dormitorios → cocina/estar); cruce = un recorrido pisa un
     tramo que da a otra zona; métrica `cruces` + puntaje; regla dura solo para el recorrido de servicio. Ya hay cruces
     en `p1-min-v5`, `p1-min-v6` y (leve) `p2-opt-v5`. Después, `obligatorio: true` en `vinculos` solo para los pares
     que ya cumplen en todas las plantas (garaje–mudroom, cocina–familiar, cocina–comedor, cocina–despensa).
   - **3.4** **Criterio 1 del usuario:** bloque dorm–baño–dorm en la misma franja; métrica `puertas_privadas_m`
     (distancia máxima entre los tramos de muro con la circulación: 1 con ≤ 1,2 m, 0 con ≥ 3 m); el baño compartido
     cuenta como cumplido si abre a la misma circulación a ≤ 3 m (aprobado). Puntaje, no regla dura.
   - **3.5** Suite: campo aditivo `partes` en el recinto fusionado (vestier contra el dormitorio, baño al fondo con
     puerta), validado como aviso; vestier de paso ≥ 1,8 m de ancho; sobrante primero al vestier.
   - **3.6** `tolerancia_construida_pct` 15 si no se pierden plantas (D-M5-20).
   - **3.7** Búsqueda monótona (al menos la fase 1; hoy con más intentos baja el puntaje), commit aparte.
   - **3.8** Barrido de la reserva del 03 (0–4 %), críticos (meta 8), cierre; recordar el mobiliario.
   - **Metas:** circulación 16–20 % (12 % no es alcanzable con D-M5-1; aprobado), directas ≥ 70 %, construida ≤ +15 %,
     `cruces` 0 en 2 pisos y ≤ 1 en 1 piso, no perder ninguna de las 16 plantas, cobertura ≥ 20 de 30, p1-max ≥ 2,
     tiempo ≤ 1,5 × línea base (4,3 s en esta Mac).
   - **Críticos especialistas (aprobado el 2026-12-09):** protocolo, dueños de cada tema, prioridades y qué críticos
     van en cada paso en `doc/criticos.md`. Siete críticos en `.claude/agents/`: arquitectura, circulaciones,
     estructura e instalaciones, carpintería (puertas, closets y ventanas), mobiliario, normativa y accesibilidad, y
     código; todos con investigación web (búsquedas genéricas, sin datos del proyecto). Pasarles los PNG de
     `python -I herramientas/dibujar_plantas.py <05> <04> <carpeta del scratch>`.
   - **Línea base (3.0, commit del refactor; medir con `python -I herramientas/medir_etapa3.py
     proyectos/ejemplo/05_plantas.yaml proyectos/ejemplo/04_variantes.yaml --detalle`):** 16 plantas de 30
     (p1-max 1), puntaje medio 48,9; circulación 28,2 % (pasillo 11,2, de ello cola recortable 2,6; huecos y
     final de franja 16,4; sobrante 0,8); directas 54,4 %; construida +15,1 % (9 plantas > 15 %); **cruces:** 2 pisos
     18 en 6 de 12 plantas (todos del recorrido familia que atraviesa la sala formal: revisar en 3.3 si un estar
     abierto al comedor cuenta), 1 piso 8 en 4 de 4 (visitas y servicio cruzan lo privado; máximo 3 por planta);
     **puertas_privadas_m** media 5,5 m en 13 baños, 3 sin circulación común; **circulación privada extra** 7,9 %;
     tiempo 4,5 s (300 intentos, esta Mac).
   - **Fuera de esta etapa:** la U mide 8,64 m² contra 5,5 del catálogo (~2,5 puntos de construida en 2 pisos);
     se arregla en el catálogo (congelado).
4. **Después de unir el PR #1 (recordárselo al usuario): composiciones de mobiliario.** Propuesta anotada el
   2026-12-09, sin diseño aún. Por tipo y nivel (min, opt, max), una composición de muebles con holguras, por ejemplo
   `dorm_principal`: queen + 2 mesas (min), king + cómoda (opt), + zona de estar (max); `bano_principal`: inodoro,
   lavabo y ducha (min) … + tina (max). Sirve para derivar o validar `area_m2` y `lado_min_m` (hoy `fuente: supuesto`,
   sin mobiliario) y para que el 5 compruebe que la composición cabe en el rectángulo, no solo el área. Amplía el
   alcance (catálogo de muebles, empaque chico, cambia el 03, el 04 y el 05) y toca el catálogo congelado por
   `doc/plan_catalogo.md`: mostrar el diseño antes de programar.

**Otros caminos (después):**
1. **Subir la calidad del módulo 5** (es la etapa 3) (pendientes abajo, por impacto): circulación del 28 % → 12–18 %, directas del
   56 % → 70 % (`obligatorio` en `vinculos`), menos de 10 s.
2. **Mejorar las casas del 04 (D20–D22), aún sin empezar.** Hoy son propuestas de una línea. Hay que diseñarlas
   primero (en `programa_34/m4_variantes/evaluacion.py`: `afinidad`, `privacidad`, `equilibrio`; selección en
   `seleccion.py`) y mostrar el diseño antes de programar:
   - **D20:** en 1 piso el puntaje empata (la v2 iguala a la v1): afinidad por pasos y desempate de la v2.
   - **D21:** `social_hacia: lateral` no es creíble con un retiro lateral de 1,52 m: `patio_min_m: 4.5`.
   - **D22:** la suite en planta baja se castiga dos veces: objetivo de proporción propio y privacidad dentro del piso.
   Cambian el 04 y por tanto el 05: hacerlas después de decidir el PR #1.
3. **Catálogo E1b–E6:** siguen en espera de un segundo perfil o arquetipo (`doc/plan_catalogo.md`).

## Estado en una línea (2026-12-09)

**Módulo 5 (Distribución) v1 en la rama `m5-distribucion`** (desde `meta-v1`), con PR hacia `meta-v1` sin unir.
Diseño y decisiones en **`doc/handoff_modulo5.md`** (D-M5-1 a 23, **revisadas el 2026-12-09**, §7 bis). El ejemplo
da **16 plantas válidas de 30 variantes**, con al menos una en los 5 programas (p1-max, con una sola, desde la
reserva de huella del 03). Pruebas: **462 pasan**, en ~30 s. El 03 y el 04 cambiaron por la suite en cadena (D-M5-23)
y por `reserva_huella_pct` (etapas 1 y 2 del 2026-12-09).

Notas de los críticos (meta ≥ 8, **no alcanzada**):

| Ronda | Sobre | Arquitectura | Código |
|---|---|---|---|
| 1 | diseño | 7 | 7 |
| 2 | v1 (`146e1f8`) | 5 | 6 |
| 3 | v1 corregida (`e996f7d`) | 6 | 7 |
| 4 | v1 tras la 2.ª corrección (`c22f9c6`) | 6 | 7 |
| 5 | v1 final (`1acb84c`), solo código | — | 7,5 |

**Por qué no llega a 8:**
- **La casa sale 15–25 % más grande que la construida del 04** en 9 de 16 plantas (queda en `advertencias`).
- **Circulación media del 28 %** sobre la huella sin garaje (la meta de criterio es 12–18 %). Las causas son el
  pasillo de punta a punta (~11 %) y los huecos de las filas parciales: un dormitorio en una franja demasiado ancha
  deja un hueco al lado del pasillo.
- **Relaciones directas cumplidas: 56 % de media** (meta 70 %). Fallan sobre todo el baño compartido con los dos
  dormitorios, entrada–sala (lo social va a la franja del fondo) y garaje–mudroom.
- **p1-max con una sola planta de 6 variantes.** Antes el 04 la dimensionaba en 208,9 de los 209 m²; con la reserva
  del 03 queda en 202,0 y sale `p1-max-v2-d1`. Las otras 5 fallan por `reparto` y `envolvente` (búsqueda del 5).

## Módulo 5 v1: qué hay

- **`programa_34/m5_distribucion/`:**
  - CLI, `aplicacion.ejecutar` y núcleo puro, como m3 y m4.
  - `validacion`, `modelos`, `geometria`, `empaque` (filas de una franja), `zonificacion` (orden guiado por el grafo),
    `generador` (huella, pasillo, escalera, franjas, franja social, búsqueda), `reglas` (validador independiente,
    networkx), `metricas`, `salida`.
- **Datos:** `datos/perfiles/california/distribucion.yaml` (`distribucion@1`, `fuente: supuesto`). Lleva, por tipo,
  `exige_fachada`, `proporcion_max`, `formas`, `en_suite` y `fachada_04`; por par, `vinculos`; y los parámetros del
  algoritmo (grilla 0,6, tolerancia, pesos, `intentos: 300`, `tolerancia_construida_pct: 25`).
- **Salida:** `proyectos/ejemplo/05_plantas.yaml` (`plantas@1`), una planta por variante (`<variante>-d1`), y
  `sin_planta` con el conteo de fallas y `mejor_intento`.
- **Reglas duras:**
  - `completa`, `dentro`, `envolvente`, `construida`, `solape`;
  - `area`, `lado_min`, `proporcion`, `fachada` (con `fachada_04`);
  - `escalera` (misma posición, forma U y descanso de todo el ancho);
  - `conexion` (sin dormitorios de paso, el garaje nunca intermedio, la circulación de menos de 0,91 m no comunica);
  - `suite`.
- **`medido`:** `muros_pct`, `circulacion_pct` (sin garaje), `sobrante_pct`, `relaciones_directas_cumplidas_pct`,
  `negativas_adyacentes`, `construida_exceso_pct`, `fachadas_cumplidas_pct` y `apilados_pct`.

## Decisiones D-M5 (aprobadas el 2026-12-09 salvo D-M5-23; ver `doc/handoff_modulo5.md` §7 bis)

D-M5-1 a 23. Las que más pesan:

| Decisión | Qué fija |
|---|---|
| D-M5-1 | Pasillo longitudinal y dos franjas |
| D-M5-2 | `rect_m` a ejes |
| D-M5-5 | Comunicación por vínculos |
| D-M5-6 y D-M5-18 | Tolerancia y área mínima de la grilla |
| D-M5-16 | La vía en `y` mínima |
| D-M5-17 | Puerta de closet del ancho del closet |
| D-M5-20 | `construida` +25 % hoy; meta: bajar a 15 % sin perder plantas |
| D-M5-21 | `fachada_04` |
| D-M5-22 | Solo escalera en U |
| D-M5-23 | **Cambió:** suite en cadena (dormitorio ↔ vestier ↔ baño); implementada en la etapa 1 |

## Pendientes del módulo 5 (por impacto; **superado por el plan de la etapa 3**, arriba)

1. **Circulación:**
   - bolsillos y pasillos dobles;
   - recortar el pasillo a los caminos que se usan (D-M5-14);
   - una franja más angosta para los dormitorios en la planta alta.
2. **Directas:** `obligatorio: true` en `vinculos` (garaje–mudroom, cocina–comedor) y el baño compartido entre sus
   dos dormitorios.
3. **p1-max:** resuelto en parte en el 03 (reserva 4 %, 1 de 6 variantes); el resto, con la búsqueda del 5.
4. **Rendimiento:** 13 s el ejemplo con 300 intentos (el crítico de código pide menos de 10 s para su 8: es lo único que
   le falta). 200 intentos dan ~9 s pero 14 plantas en vez de 16. Lo que más pesa ahora es `empacar` (44 000 llamadas
   sin repetir). `generador._piso` sigue grande.
5. Prueba de que más intentos no bajan el puntaje.
6. **Fuera de alcance de la v1:**
   - `01_sitio.yaml` y plataformas;
   - SVG;
   - polígonos no rectangulares (shapely);
   - recocido;
   - escalera recta (necesita descansos en los dos extremos).

## Verificar en 1 minuto

```bash
git switch m5-distribucion
source .venv/bin/activate
python -m pytest -q tests/m5_distribucion          # 51 pruebas
python -m programa_34.m5_distribucion proyectos/ejemplo --generado 2026-12-08T00:00:00Z   # ~4 s en esta Mac, 16 plantas
git diff --exit-code proyectos/ejemplo/05_plantas.yaml   # sale igual byte a byte
```

## Antes (2026-12-08)

Los módulos 3 y 4 están completos. El módulo 4 v3 (D12–D19) está en el commit **`2ed169e`** de la rama **`meta-v1`**.
Notas de la segunda ronda de críticos: **arquitectura 8,6 y código 8,7**. El ejemplo usa solo el brief `familia_tipo`
con `visitas: 0`. Los caminos que se ofrecían entonces (E1a del catálogo, ya hecha; mejorar las casas, D20–D22;
empezar el módulo 5, hecho en esta rama) siguen abajo como historia.

## Módulo 4 v3 (2026-12-08, commit `2ed169e` en `meta-v1`)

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

## Catálogo: ver `doc/plan_catalogo.md`

El diagnóstico (tres capas mezcladas en cada espacio), los ejes del dominio, las decisiones C1–C9 y D-A a D-E,
la forma del código y las etapas E0–E6 están allí, con las correcciones de los críticos (7,3 y 7,6).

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
| `doc/criticos.md` | Críticos especialistas: dueños de cada tema, entregable, prioridades y qué críticos van en cada paso |
| `herramientas/medir_etapa3.py`, `herramientas/dibujar_plantas.py` | Medición de la etapa 3 (temporal) y PNG de las plantas para los críticos |
| `doc/handoff_modulo5.md` | Diseño del módulo 5, decisiones D-M5-1 a 23 (revisadas, §7 bis), criterios M5-n y críticas |
| `doc/plan_catalogo.md` | Plan para modularizar el catálogo (E1a aprobada; E2–E6 para cuando haya un segundo perfil) |
| `doc/meta_v1.md` | Criterios M3/M4 y decisiones D1–D19 |
| `doc/handoff_m4_refactor.md` | Refactor del módulo 4 y bugs B1–B4 en detalle |
| `doc/handoff_m3_refactor.md` | Refactor del módulo 3 en detalle |
| `doc/handoff_modulo4.md` | Diseño del módulo 4 (decisiones D1–D7 y sus cambios del 2026-12-07) |
| `doc/reporte_m3.md`, `doc/reporte_m4.md` | Reportes originales de cada módulo |
| `programa_34/m3_programa/README.md`, `programa_34/m4_variantes/README.md` | Uso, arquitectura y esquemas de salida |
