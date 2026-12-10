# Plan de 10 días (2026-12-10 a 2026-12-19)

**Aprobado por el usuario el 2026-12-09** (un solo arquetipo; decisiones 1–7 de §4 según la recomendación; corre
solo en la nube, una tarea al día, con Sonnet; push autorizado a `m5-distribucion`).
**Cancelado lo programado (2026-12-09):** el usuario decidió no dejar el trabajo programado. La tarea en la nube está
desactivada; el plan se trabaja en sesiones con el usuario. §5 queda solo como referencia. Meta y reglas: `doc/presupuesto_tokens.yaml`,
`.claude/agents/verificador-meta.md`. Orden decidido: **pipeline completo primero** (m0, m1, m2, m6, m7 en versión
básica con contratos y dry run) y después subir las notas.

## 1. Presupuesto (manda sobre el calendario)

Calibración con `/usage` del 2026-12-09 21:56: ~11,7 M equivalentes por sesión de 5 h y ~70 M por semana.

| Periodo | Días | Margen hasta el 85 % | Ritmo |
|---|---|---|---|
| Semana actual (reinicio mié 16, 3:00) | D1–D6 (10–15) | ~40 M | **~6,5 M/día** |
| Semana siguiente | D7–D10 (16–19) | ~59 M | **~15 M/día** |

Consecuencia: los días baratos (módulos nuevos chicos, sin pases grandes de críticos) van primero; el trabajo caro
(m4 y m5, pases completos) va después del reinicio. Cada día empieza con `/usage` y cierra con `verificador-meta`.
**Nunca créditos.**

## 2. Análisis de los módulos que faltan

Fuente: `doc/Workflow de diseño de planta arquitectónica fase de análisis v2.pdf` (spec), README (cambios al plan) y
los YAML sintéticos de `proyectos/ejemplo/`. Regla común: **v1 mínima que reproduce las entradas sintéticas
actuales**, para que 03, 04 y 05 no cambien (salvo los hashes de `meta.entradas`).

### m0 Brief → `00_brief.yaml` (`brief@3`, ya existe como contrato)
- **Hace:** valida la entrada (tipos, rangos, campos desconocidos como aviso), resume miembros en conteos, completa
  faltantes (usuario > inferido > familia tipo) con `origen` por campo, copia `forzar`/`excluir`/`tope_construida_m2`,
  detecta contradicciones (p. ej. `movilidad_reducida` con principal forzado arriba). Modos `default`, `dado`, `catalogo`.
- **Datos nuevos:** `datos/esquema_brief.yaml`, `datos/perfiles/california/arquetipos_familia.yaml` (el PDF habla de 8).
- **Criterio de contrato:** con una entrada vacía en modo `default` sale el `00_brief.yaml` actual byte a byte (salvo `generado`).
- **Tamaño:** chico. Sin dependencias nuevas.

### m1 Sitio → `01_sitio.yaml` (`sitio@1`, nuevo)
- **Hace:** valida el polígono del lote, área, frentes, fondo y ancho mínimo; clasifica lados (`via`, `vecino`,
  `patio`) con azimut; árboles conservados → zonas `no_construible`; accesos y acometidas.
- **Fuera de la v1 (propuesta):** pendiente con malla y plataformas (necesita numpy/scipy y el m5 no usa
  plataformas); queda `pendiente: null`. Orientación: el usuario dijo **no** a `norte_deg` → el azimut no se usa para
  "favorable" (solo se informa si viene).
- **Criterio de contrato:** el lote de 50 × 100 ft del ejemplo da 464,5 m² y un lado `via`.
- **Tamaño:** chico–medio. **Decisión: shapely** (ver §4).

### m2 Envolvente → `02_envolvente.yaml` (`envolvente@1`, ya existe como contrato)
- **Hace:** retiros por tipo de lado, resta zonas `no_construible`, `huella_max_m2`, `area_construible_m2`, polígono
  por piso, `ancho_util_m`, `edificable: false` con motivo.
- **Datos nuevos:** `datos/normativa/<municipio>.yaml`. Propuesta: `california_generico.yaml` con los supuestos que
  ya tiene el 02 (20/15/5 ft, 45 %, FAR 0,6, 2 pisos), `fuente: supuesto`.
- **Criterio de contrato:** m1 + m2 sobre el lote del ejemplo reproducen el `02_envolvente.yaml` actual (salvo
  `meta.entradas`, que ahora tendrá sitio y normativa).
- **Tamaño:** medio. Usa shapely (offset de polígonos).

### m6 Aberturas → `06_aberturas.yaml` (`aberturas@1`, nuevo)
- **Hace:** clasifica muros (exterior a vía/retiro/patio, interior); puertas desde `adyacencias` + vínculos de
  `distribucion.yaml` (ancho por tipo, separada de esquinas, sin choque de barridos); ventanas solo en muros
  exteriores; cumplimiento de luz y ventilación (CRC 2025 R325: 8 % y 4 % del piso) y egress de dormitorios (R319);
  recintos sin fachada a `fallas`.
- **Relación con m5:** la decisión (c) puso la posición de puertas en la "etapa 4" del 05. Propuesta: **la posición
  va en el 06**, no en el 05 (el 05 queda como está; el 06 lee sus adyacencias).
- **Criterio de contrato:** lee `plantas@2` sin cambios; las 17 plantas del ejemplo producen un 06 válido; un
  dormitorio sin fachada aparece en `fallas`.
- **Tamaño:** medio–grande. Sin dependencias nuevas.

### m7 Evaluación → `07_evaluacion.yaml` (`evaluacion@1`, nuevo)
- **Hace:** filtro duro (norma, lados y áreas mínimas, accesibilidad, luz/ventilación, escalera), métricas blandas
  normalizadas 0–1 con pesos (`datos/perfiles/california/pesos_evaluacion.yaml`), ranking por brief y nivel,
  `factores_medidos` por número de pisos, diagnóstico si ninguna pasa.
- **Recalibrar:** `m3_programa/recalibrar.py` ya existe. El PDF dice que el 7 actualiza `datos/factores.yaml`, pero
  el README dice "nada generado vive en `datos/`". Propuesta: el 07 **propone** los factores nuevos y el usuario los aplica.
- **Fuera de la v1 (propuesta):** costo (en el PDF es en COP), DXF, calibración con proyectos reales (crítica 8).
- **Tamaño:** medio.

### Críticos por módulo (propuesta, para el verificador)
| Módulo | Críticos |
|---|---|
| m0 | arquitectura, código |
| m1 | arquitectura (implantación), código |
| m2 | normativa, arquitectura, código |
| m3 | arquitectura, normativa, código |
| m4 | arquitectura, circulaciones, normativa, código |
| m5 | los 7 |
| m6 | carpintería, normativa, circulaciones, código |
| m7 | arquitectura, normativa, código |

Con 2 críticos, la meta (promedio 8, mínimo 7,5) exige que ambos lleguen a 7,5 y sumen 16.

## 3. Calendario

| Día | Fecha | Trabajo | Críticos | Presupuesto |
|---|---|---|---|---|
| D1 | jue 10 | m0 v1 (validar, normalizar, completar, modos; reproduce el 00) | — | ~5 M |
| D2 | vie 11 | m1 v1 + `datos/normativa/california_generico.yaml` | — | ~6 M |
| D3 | sáb 12 | m2 v1 (reproduce el 02); dry run 0 → 5 | m0, m1 (Sonnet/Opus mixto) | ~6,5 M |
| D4 | dom 13 | m6 v1 (puertas, ventanas, cumplimiento) | — | ~6,5 M |
| D5 | lun 14 | m7 v1 (filtro, ranking, factores propuestos); **dry run 0 → 7** | m2 | ~6,5 M |
| D6 | mar 15 | Arreglos baratos de m3 (pruebas byte a byte y de contrato, citas CRC 2025 en `distribucion.yaml`); **lista de decisiones para el usuario** en `doc/decisiones_pendientes.md` (catálogo congelado y contratos: 7 de m3/m4 + las de m6/m7), sin aplicarlas | m6, m7 | ~5 M |
| — | mié 16 3:00 | **Reinicio semanal** | | |
| D7 | mié 16 | m4: circulación prevista desde el grafo y camino de familia sin la sala (lógica, sin tocar catálogo; campos nuevos solo aditivos); regenerar 04 y 05 | m4 | ~15 M |
| D8 | jue 17 | m5: recuperar tiempo; circulación, cruces y baño compartido | m5 (circulaciones, código) | ~15 M |
| D9 | vie 18 | m5 estructura y carpintería; arreglos de críticos de m6 y m7 | m5 (estructura, carpintería), m6 | ~15 M |
| D10 | sáb 19 | Pase final de críticos de los 8 módulos; verificación; handoff | todos | ~12 M |

**Riesgo principal:** m5 debe pasar de 6,3 / 5,5 a 8 / 7,5 en tres días (D8–D10). Es improbable completo; la meta
de contratos y dry run sí es alcanzable para los 8 módulos el D5. Si el D7 se alarga, se recorta m4 antes que m5.

## 4. Decisiones (1–7 aprobadas según la recomendación; 8: un solo arquetipo, `familia_tipo`)

1. **shapely** como dependencia para m1 y m2 (offset y resta de polígonos; existe como capa de Lambda). Alternativa:
   solo lotes rectangulares sin dependencias (limita el producto). Recomiendo shapely.
2. **Normativa sintética** `california_generico.yaml` con los supuestos del 02 actual (`fuente: supuesto`), en vez
   de un municipio real. Recomiendo sí (como las demás entradas sintéticas).
3. **Pendiente y plataformas fuera de la v1** del m1 (`pendiente: null`). Recomiendo sí.
4. **Posición de puertas en el m6**, no en el 05 (cambia la decisión c). Recomiendo sí.
5. **m7 propone los factores, no escribe `datos/`.** Recomiendo sí.
6. **Fuera de la v1 del m7:** costo, DXF y calibración con proyectos reales. Recomiendo sí.
7. **Tabla de críticos por módulo** de §2. Recomiendo aprobarla tal cual.
8. **Arquetipos del m0:** uno solo (`familia_tipo`), decisión del usuario. Primero confirmar el pipeline.

## 5. Protocolo de la corrida diaria (tarea en la nube, sin supervisión)

Cada mañana (8:00 America/Bogota, 2026-12-10 a 2026-12-19) una tarea en la nube con Sonnet hace esto:

1. **Ubicarse.** `git switch m5-distribucion && git pull`. Leer este plan, `doc/bitacora_10_dias.md` (qué hizo cada
   corrida y qué quedó pendiente), `doc/handoff_siguiente.md` («Empezar aquí» de arriba) y la memoria de reglas abajo.
   El día del plan sale de la fecha (D1 = 2026-12-10). **Primero se termina lo que quedó pendiente del día anterior**;
   después el trabajo del día. Si es después del 2026-12-19, solo escribir «plan terminado» en la bitácora y salir.
2. **Entorno.** `python3 -m venv .venv && source .venv/bin/activate && pip install -e ".[pruebas]"` (más `shapely`
   desde el D2, agregándolo a `pyproject.toml`). `python -m pytest -q` debe pasar antes de empezar.
3. **Trabajar** en pasos chicos: un commit por paso, con las pruebas pasando; `git push` al cerrar cada paso (así,
   si la corrida se corta, el trabajo no se pierde).
4. **Cerrar:** correr `verificador-meta` (sin la parte de tokens: en la nube no hay registros ni `/usage`), agregar
   su bloque a `doc/verificaciones.yaml`, las notas de críticos a `doc/notas_criticos.yaml`, y una entrada a
   `doc/bitacora_10_dias.md` (hecho, tabla antes/después, pendiente, decisiones para el usuario). Commit y push.

**Reglas (todas obligatorias):**
- **Nunca créditos.** Presupuesto por diseño: una sola corrida por día, sin tareas adicionales, sin relanzar críticos
  que ya dieron nota sobre el mismo commit, **máximo 3 críticos por día** (en paralelo), cada uno con ≤ 3 búsquedas
  web. Si la corrida se alarga, cortar en un punto con commit y dejar el resto como pendiente.
- **No tocar el catálogo** (`catalogo_espacios.yaml`, `alternativas.yaml`, `factores.yaml`): congelado. Lo que lo
  necesite va a `doc/decisiones_pendientes.md` con recomendación. Contratos: **solo cambios aditivos**; un campo
  borrado o renombrado es una decisión del usuario.
- **No reabrir decisiones aprobadas** (`doc/handoff_siguiente.md`, `doc/meta_v1.md`, `doc/handoff_modulo5.md`).
  **No** a `norte_deg`. Un solo arquetipo.
- Revertir lo que empeora (regla de entrada del arnés del m5): tabla antes/después en cada paso que toque el 05.
  Tiempo del m5: no subir más de ~10 % sobre la base medida en la misma máquina de la corrida.
- El `00_brief.yaml` y el `02_envolvente.yaml` del ejemplo se regeneran **una sola vez**, cuando existan m0, m1 y m2
  (D3), y en el mismo commit se regeneran 03, 04 y 05 (solo deben cambiar `meta`; comprobarlo).
- Solo push a `m5-distribucion`. Nunca force-push, nunca unir PRs, nunca borrar ramas.
- Ante una duda que sea del usuario: elegir la opción conservadora, anotarla en `doc/decisiones_pendientes.md`, seguir.
