# Handoff: llevar el m5 a 8 (2026-12-22)

Pausa en los demás módulos. El trabajo se centra solo en el m5 (`programa_34/m5_distribucion`) hasta que tenga
**promedio ≥ 8 y ≥ 7,5 en cada uno de sus 7 críticos**. Rama `m5-distribucion`, commit de partida `220978d`, sin push.

## Empezar aquí (próximo chat)

**Plan vigente: `doc/plan_m5_zonas_ejes.md`**, aprobado por el usuario el 2026-12-22. El m5 diseña como un
arquitecto: zonas → ejes → envolvente → parqueadero → escaleras → un módulo por zona → unión. Reemplaza el orden
R3 → R4 → R1 de abajo; R2 (medida de vigas) ya está hecho y se mantiene.

1. Rama `m5-rediseno` (en origin). Base del arnés: tabla de «Paso 0 hecho».
2. Leer `doc/plan_m5_zonas_ejes.md` entero. El diagnóstico y las fuentes están en
   `doc/estrategia_m5_2026-12-22.md`.
3. **Z1 hecha (2026-12-22): leer `doc/informe_z1.md`.** Hay un paquete `programa_34/m5_distribucion/esquema/` y una
   sección `esquema` (`activo: false`) en `distribucion.yaml`. La herramienta es `herramientas/dibujar_esquema.py` y
   las pruebas están en `tests/m5_distribucion/test_esquema.py`. Las 30 variantes tienen al menos un esquema válido.
   No cambia ninguna planta; el 05, el 06 y el 07 solo cambian el hash de sus entradas.
4. **Z1 ajustada (E5) y Z2 hecha (2026-12-22).** El piso alto envuelve el garaje; los accesos están en
   `esquema/accesos.py` (sección Z2 de `doc/informe_z1.md`): en las 30 variantes ningún acceso obligatorio falla.
   **Z3 en curso (2026-12-23): `esquema/zona_privada.py` y la casa escalonada rehecha; ver la sección «Z3: avance y
   decisiones del 2026-12-23» del plan.** 27 de 32 zonas privadas se llenan; siguiente: los cinco casos que fallan
   y el sobrante del privado de la escalonada, luego `zona_social` y `zona_servicio`.
5. Dibujos del «antes»: `herramientas/dibujar_plantas.py` sobre el 05 del ejemplo.
6. Reglas de siempre:
   - un commit por paso con la suite en verde (841 pasan, 1 xfail);
   - no tocar el catálogo;
   - contratos aditivos y banderas en `distribucion.yaml`;
   - push solo a `m5-rediseno`, y con permiso;
   - `.venv/bin/python`;
   - sin regla de consumo (el usuario la quitó el 2026-12-23).

Decisión del usuario del 2026-12-22, ya registrada abajo: el punto de corte de R8 es circulación de 1 piso ≤ 20 %.

## Paso 0 hecho (2026-12-22)

Rama `m5-rediseno`, commit `683b56c`: `buscar`, `probar`, `Resultado` y `distribuir` pasan a `busqueda.py`; el 05
del ejemplo queda idéntico byte a byte y la suite sigue en verde (824 pasan, 1 xfail).

**Base del rediseño** (arnés, semillas '', a, b; mediana):

| medida | '' | a | b | mediana |
|---|---|---|---|---|
| plantas | 14 | 14 | 14 | 14 de 30 |
| circulación 2 pisos (máx.) | 23,2 (25,9) | 21,9 (27,7) | 21,6 (29,8) | 21,9 (27,7) |
| circulación 1 piso | 26,1 | 25,1 | 25,1 | 25,1 |
| sin puerta (máx.) | 1,8 | 0,0 | 5,4 | 1,8 (25,9) |
| exceso sobre el 04; plantas > 15 % | 18,5; 8 | 14,5; 7 | 15,4; 7 | 15,4; 7 |
| directas | 55,0 | 60,0 | 57,8 | 57,8 |
| caen en el 06; cruces del 06; partidas | 0; 0; 0 | 0; 0; 0 | 0; 3; 0 | 0; 0; 0 |
| pasan el 07 | 14 | 14 | 14 | 14 |
| apoyo de carga; muros altos con apoyo | 67,4; 57,8 | 62,4; 56,7 | 76,4; 57,6 | 67,4; 57,6 |
| húmedos apilados | 50 | 50 | 50 | 50 |
| `seg_m5` | 7,5 | 7,8 | 7,8 | 7,8 |

Ojo: la circulación de 1 piso ya está en 25,1 % en la base, así que el corte de R8 («si no baja de 25 %, parar antes
de R1») queda casi cumplido de partida. Conviene fijar el corte en una mejora real (propuesta: ≤ 20 %, que es el
criterio de aceptación del paquete). **Decisión del usuario (2026-12-22): corte en ≤ 20 %.**

## R2 hecho: medida de vigas (2026-12-22)

`vigas.py` agrupa los muros de carga altos sin muro debajo en tramos rectos y los clasifica: dintel (≤ 2,4 m, cuenta
como apoyado), viga (≤ 6,6 m, con los dos extremos sobre muro de abajo; una por piso, o dos si una va sobre el garaje)
o sin apoyo (motivo `largo`, `extremos` o `cupo`). Topes en `distribucion.yaml` → `estructura` (opcional). En `medido`
entran `apoyo_carga_vigas_pct`, `vigas`, `dinteles` y `carga_sin_apoyo` (aditivo; ninguna planta cambia).

| medida | '' | a | b | mediana |
|---|---|---|---|---|
| apoyo de carga | 67,4 | 62,4 | 76,4 | 67,4 |
| apoyo con vigas y dinteles | 75,0 | 69,5 | 80,5 | **75,0** (meta R8: ≥ 90) |

Lectura del ejemplo: los tramos que fallan son sobre todo largos de 7–11 m (pasillo alto sobre la sala, `largo`) y
tramos de 3–5 m que terminan sin muro debajo (`extremos`). Ninguna viga cae sobre el garaje. Es lo que R3 + R4 + R1
tienen que resolver.

Pendiente de R2 para R1: «sin arriostramiento alto sobre la viga» (no contar como línea de arriostramiento el muro
que carga una viga).

## Dónde estamos

**Notas registradas** (cierre de la etapa 3, commit `e5c1667`; vencidas desde los pasos A, A2 y B1):

| crítico | nota | falta hasta 7,5 | falta hasta 8 |
|---|---|---|---|
| estructural | 5,5 | 2,0 | 2,5 |
| carpintería | 5,5 | 2,0 | 2,5 |
| circulaciones | 6,0 | 1,5 | 2,0 |
| arquitectura | 6,5 | 1,0 | 1,5 |
| mobiliario | 6,5 | 1,0 | 1,5 |
| normativa | 7,0 | 0,5 | 1,0 |
| código | 7,0 | 0,5 | 1,0 |
| **promedio** | **6,29** | | **1,71** |

Desde esa nota entraron estos pasos, que todavía no ha visto ningún crítico:
- casa en L, pesos y arriostramiento;
- el paso A: el m5 rechaza lo mismo que el m6 (circulación de una pieza, satélite que no es de paso, baño de
  dormitorio);
- el paso A2: cruces medidos con los recorridos del 06;
- el paso B1: el principal con lado corto de 3,6 m como regla.

**Métricas de hoy** (arnés `herramientas/medir_m4_m5.py`, mediana de 3 semillas; base `pasoA2`):

| medida | hoy | meta aprobada (M6) |
|---|---|---|
| variantes con planta | 13 de 30 (43 %); p1-max 0 | ≥ 90 % |
| circulación, 2 pisos | 22,6 % (máximo 34,5) | mediana ≤ 20, máximo ≤ 24 |
| circulación, 1 piso | 30,6 % | ≤ 16 |
| circulación sin puerta | 8,6 m² (máximo 29,5) | ≤ 3 de mediana, ≤ 8 por planta |
| construida sobre el 04 | +12,1 %; 6 plantas > 15 % | ≤ 15 % en todas |
| directas | 55,6 % | críticas 100 %, resto ≥ 60 % |
| apoyo de carga, piso alto | 67,4 % | 100 % (exteriores y pasillo, una viga por piso) |
| muros altos con apoyo | 54,6 % | ≥ 90 % |
| húmedos apilados | 50 % | ≥ 67 % |
| caen en el 06; partidas; cruces del 06 | 0; 0; 1 | 0; 0; 0 |
| tiempo del m5 en el ejemplo | 6,3 s | ≤ 8 s |

## Los errores más significativos, en orden de ataque

El orden pesa la distancia a 7,5 de cada crítico y cuántos críticos toca cada error.

### E1. El piso alto no se apoya en los muros de abajo (estructural 5,5; arquitectura)

- **Qué se ve:** solo el 67 % de los muros de carga altos tiene muro debajo, el 55 % de todos los muros altos, y el
  50 % de los húmedos apilados.
- **Causa:** el recorte de la planta alta (`generador.py`, hasta 2,4 m) se decide sin mirar los muros de abajo. Cae
  dentro de la luz del garaje o deja el pasillo alto sobre la sala. La planta alta se empaca sin referencia a la baja.
- **Ataque directo:**
  1. Que el borde del recorte coincida con una línea de muro de abajo. Si no hay ninguna, no se recorta. Nunca dentro
     del garaje.
  2. Empacar la planta alta con las mismas líneas de franja y pasillo que la baja.
  3. Húmedos altos sobre la franja húmeda de abajo, con el criterio de distancia al muro húmedo, no de solape.
  4. `apoyo_carga_pct` = 100 como regla dura, admitiendo una viga declarada por piso.
- **Riesgo:** perder plantas. La regla de apoyo ya perdió 6 en su momento, por eso hoy es un peso de 0,1. Hay que
  medir primero como peso fuerte y pasar a regla cuando la cobertura lo aguante.

### E2. Closets y puertas que la carpintería no acepta (carpintería 5,5; mobiliario)

- **Qué se ve:**
  - closets para colgar con fondo de 0,6 m a ejes, cuando hace falta ≥ 0,72;
  - closets que solo abren por la punta (p2-opt-v6);
  - el 05 no dice dónde va cada puerta, y el crítico no puede comprobar barridos.
- **Ataque directo:**
  1. `fondo_min_m` y `frente_min_m` por tipo en `distribucion.yaml`, como regla. Closet de colgar: fondo ≥ 0,72 y
     abertura por el lado largo con frente ≥ 0,9. El campo es opcional; el catálogo no se toca.
  2. Regla: un recinto con vínculo de puerta comparte con su vecino un tramo ≥ ancho de puerta + 2 × 0,1 de jamba.
  3. La posición de las puertas en el 05 está diferida a la etapa 4 (decisión c). Se puede proponer adelantarla
     solo como medida, el tramo libre por vínculo, sin cambiar el contrato.

### E3. Demasiada circulación y casa más grande que el 04 (circulaciones 6; arquitectura; mobiliario)

- **Qué se ve:** circulación del 22,6 % en 2 pisos y del 30,6 % en 1 piso; hasta 29,5 m² sin puerta; 6 plantas
  construyen más de 15 % sobre el 04.
- **Causa medida:**
  - el pasillo es el 46 % de la circulación;
  - los bolsillos interiores son el 45 %, sobre todo satélites solos en su fila (closet de blancos 60 m², cuarto de
    máquinas 45, baño 30, closet de abrigos 26, despensa 20);
  - el final de franja es el 8 %.
- **Lo que ya no funciona:** tres pruebas de empaque local, medidas y revertidas (ver la bitácora). El problema está
  en el modelo, no en un ajuste fino.
- **Ataque directo:**
  1. **Planta baja sin pasillo (M1, ya aprobada como prueba):** vestíbulo → great room repartidor. Solo entra si la
     circulación sigue en una pieza y las visitas dan 0 cruces del 06.
  2. **Satélites agrupados en una banda de servicio:** closets, cuarto de máquinas, despensa y medio baño en una fila
     propia de fondo 0,6–1,2 junto al pasillo o al garaje, en vez de uno por fila. No es una pila junto al anfitrión,
     que se probó y alarga la franja.
  3. **Bolsillos junto al pasillo como guardado:** necesita un tipo de espacio nuevo. Es una **decisión del usuario
     (D)**.
  4. **Cola del pasillo como vacío (M2):** la cola sale de la huella como muesca. Baja la construida, no solo la
     circulación.

### E4. Pocas variantes con planta (arquitectura; todos indirectamente)

- **Qué se ve:** 13 de 30 variantes tienen planta. La p1-max no tiene ninguna.
- **Causas:**
  - p1-max: no cabe en la envolvente por el factor de circulación (M3/C2, del m3);
  - otras se pierden por construida, por fachada (dorm_2 junto al principal) o por el garaje a la vía.
- **Ataque:** cada bajada de circulación de E3 devuelve plantas. Medir la cobertura en cada paso y no aceptar nada que
  la baje (regla del arnés). La p1-max es una decisión del m3 y queda fuera de esta pausa, salvo que el usuario la
  abra.

### E5. Recorridos del ala privada (circulaciones 6)

- **Qué se ve:** directas al 55,6 % y 1 cruce del 06. Falta saber qué baño es compartido y qué es el ala privada.
- **Ataque:**
  1. El 04 publica `bano_compartido` y `ala_privada` (C4, aprobado como M5; cambio aditivo del 04). El m5 los usa
     como regla: el baño compartido abre a la circulación del ala.
  2. Directas críticas como regla: cocina–comedor, garaje–mudroom, entrada–escalera y principal–vestier.

### E6. Normativa (7,0)

Puntos chicos y directos:
- una sola fuente para 0,914 m;
- garaje–dormitorio sin abertura (R302.5.1) como regla del m5;
- altura libre de la escalera (R318.7.2);
- un vacío interior no es fachada de egreso;
- medidas `puertas_separacion_garaje` y `habitable_sobre_garaje`;
- corregir la vigencia de R328.

### E7. Código (7,0)

- Partir `generador.py` (565 líneas) y crear un dataclass `Planta`.
- Usar el servicio por dato y no por texto.
- Pruebas de `_recorte_pasillo`.
- Monotonía con la tupla (servicio, puntaje).
- Mantener el tiempo ≤ 8 s.

## Orden de trabajo propuesto

1. **E1 estructura:** recorte alineado y planta alta sobre las líneas de la baja. Es el crítico más bajo y el cambio
   también ordena la circulación alta.
2. **E3.1 planta baja sin pasillo (M1).** Si entra, rehacer la medición del E3.
3. **E3.2 banda de servicio para satélites.**
4. **E2 carpintería:** fondo, frente y tramo de puerta como datos y reglas.
5. **E5:** `bano_compartido` y `ala_privada` desde el 04; directas críticas como regla.
6. **E6 y E7:** cambios chicos, al final, antes de pasar a los críticos.
7. **Críticos:** pasar los 7 del m5 (`doc/criticos.md`) con `/usage` del usuario por debajo del 85 %. Primero uno
   barato (estructural o carpintería) a mitad de camino, para confirmar la dirección.

**Decisiones abiertas para el usuario:**
- (D1) bolsillos como closets de guardado, un tipo nuevo;
- (D2) adelantar a la etapa 4 la medida de tramos de puerta;
- (D3) si la p1-max entra en esta pausa, porque se resuelve en el m3.

## Cómo trabajar cada paso

```bash
S=/private/tmp/claude-502/s/596836975811/scratchpad      # o cualquier carpeta temporal
.venv/bin/python -I herramientas/medir_m4_m5.py $S/arnes --json $S/paso.json --base $S/pasoA2.json
.venv/bin/python -m pytest -q -m "lento or not lento"    # 815 pasan, 1 xfail (p1-max)
for m in m5_distribucion m6_aberturas m7_evaluacion; do
  .venv/bin/python -m programa_34.$m proyectos/ejemplo --generado 2026-12-22T00:00:00Z; done
```

- Antes del primer paso, rehacer la base: `--json $S/base_m5.json`, sin `--base`.
- Un commit por paso, con la suite en verde y la tabla antes/después en el mensaje.
- Lo que sale PEOR que la base se revierte sin commit y va a la bitácora con sus números.
- No tocar el catálogo. Contratos solo aditivos. Sin push sin permiso.

## Decisiones del usuario (2026-12-22)

- **D1 sí:** los bolsillos junto al pasillo pueden ser closets de guardado (tipo de espacio nuevo).
- **D2 sí:** se adelanta la medida de tramos de puerta (tramo libre por vínculo de puerta).
- **D3 sí:** la p1-max entra en esta pausa, aunque su causa está en el m3.
- Tokens: el usuario confirma que hay presupuesto para seguir.

## Avance (2026-12-22, tarde)

Commits, cada uno con el arnés contra la base del anterior:

| commit | paso | efecto principal |
|---|---|---|
| `b664142` | D1: bolsillos de circulación como guardado (`anexos`); el m5 aplica `bano_de_habitable` | circulación de 2 pisos 22,6 → 21,6 %, máximo 34,5 → 27,9; sin puerta 8,6 → 0 m²; directas 55,6 → 60 |
| `41a3346` | E4: entrada y garaje primero en su franja (fila de la vía) | plantas 13 → 14 en las tres semillas; 1 piso 29,0 → 26,1 % |
| `384739c` | E2: closets de 0,6 m abren por su lado largo (preferencia, `medido.closets_por_la_punta`) | 13 de 14 plantas sin closets por la punta |
| `f3a93da` | M2 como guardado: la cola del pasillo pasa a ser anexo | 1 piso 26,1 → 25,1 %; sin puerta 5,0 → 1,8 m² |

**Medidas de hoy** (mediana de 3 semillas, contra el inicio de la pausa):

| medida | inicio | hoy | meta |
|---|---|---|---|
| plantas | 13 de 30 | 14 de 30 | ≥ 27 |
| circulación, 2 pisos (mediana / máximo) | 22,6 / 34,5 % | 21,9 / 27,7 % | ≤ 20 / ≤ 24 |
| circulación, 1 piso | 30,6 % | 25,1 % | ≤ 16 |
| sin puerta | 8,6 m² | 1,8 m² | ≤ 3 |
| directas | 55,6 % | 57,8 % | críticas 100, resto ≥ 60 |
| apoyo de carga | 67,4 % | 67,4 % | 100 |
| caen en el 06 | 0 | 0 | 0 |
| tiempo del m5 | 6,7 s | 7,8 s | ≤ 8 |

**Probado y revertido** (todo medido con el arnés):
- **Estructura:**
  - sin recorte del piso alto: 13 → 10 plantas;
  - peso del apoyo de 0,1 a 0,4 o a 0,3 con 360 intentos: no cambia el apoyo;
  - piso alto estirado hasta una línea de abajo: 13 → 10 plantas;
  - vacío sobre el garaje en vez de recortar sobre él: apoyo de carga 67 → 79 %, pero 13 → 9 plantas;
  - caja de dos pisos (piso alto hasta el muro de la franja social): apoyo +2–4 puntos, marginal.
- **Carpintería:** fondo de 1,2 m del closet de abrigos como regla: 14 → 10 plantas. El nivel mínimo del catálogo
  pide 0,6 m², y 1,44 m² se sale de su tolerancia. Es una **decisión del usuario** (catálogo).

**Lo que frena la cobertura.** Diagnóstico del intento más cercano de cada variante sin planta:
- 6 p1-max con la huella entre 230 y 238 m², sobre el máximo de 209;
- 6 casas mínimas que construyen más de 25 % sobre el 04;
- el resto, una regla de fachada.

Las dos primeras piden bajar área, es decir, circulación de planta baja.

**Lo que queda y por qué es grande.** Lo que falta para la meta no sale de ajustes locales:
- apoyo al 100 %, que hoy está en 67;
- circulación de 1 piso de 16 %, que hoy está en 25;
- cobertura del 90 %, que hoy está en 47.

Los ajustes ya probados lo muestran. Hace falta rediseñar el generador:
- (a) planta baja sin pasillo (M1): el vestíbulo reparte a la sala grande;
- (b) los dos pisos comparten las líneas de crujía (filas alineadas entre franjas y entre pisos), para que el piso
  alto apoye por construcción.

## Decisiones propuestas para el rediseño (2026-12-22, por aprobar)

| Id | Decisión | Recomendación | Qué ataca |
|---|---|---|---|
| R1 | **El piso alto se arma sobre las líneas de la planta baja.** Su borde lateral (el recorte) y su fondo solo pueden caer donde abajo hay un muro continuo en ese tramo. Si no hay línea, el intento no sirve. | Sí, como regla del generador; se mide la pérdida de plantas y se compensa con R3 y R4. | estructura (5,5) |
| R2 | **Una viga declarada por piso**, como en la meta M6: el tramo recto sin apoyo más largo, hasta 6,6 m (la luz de un garaje), cuenta como viga. Se publica en `medido.vigas` con largo y piso. Lo demás tiene que apoyar. | Sí; tope de 6,6 m como dato en `distribucion.yaml`. | estructura |
| R3 | **Planta baja sin pasillo largo (M1).** En 2 pisos, la planta baja lleva siempre franja social al fondo y el pasillo solo llega hasta ella; la sala grande reparte. En 1 piso, el pasillo solo recorre el ala privada; entrada, social y servicio se comunican por el vestíbulo y la sala grande. | Sí. Se acepta solo con la circulación en una pieza y 0 cruces de visitas en el 06. | circulación de 1 piso (25 → ≤ 16 %), construida, cobertura |
| R4 | **Filas alineadas entre las dos franjas (crujías).** El largo de cada fila es el mismo en las dos franjas, así las líneas de muro cruzan la casa de lado a lado. El sobrante de cada fila va a guardado (D1) o al recinto si cabe en su tolerancia. | Sí, pero solo en las filas donde el piso alto apoya (las que pide R1), no en toda la planta. | estructura y arriostramiento |
| R5 | **p1-max (tu D3):** si la huella no cabe en la envolvente, el m5 lo informa con el área que sobra y el m3 recorta opcionales (prioridad más baja) hasta que quepa. Cambia el m3 de forma aditiva: un campo `recorte_por_envolvente`. | Sí, al final del paquete, porque toca el m3. | cobertura (6 variantes) |
| R6 | **Closet de abrigos con fondo para colgar:** sube a 1,2 m² el mínimo del catálogo (hoy 0,6) y vuelve la regla de 1,2 m de fondo. | Sí (es catálogo: necesita tu aprobación explícita). | carpintería (5,5), mobiliario |
| R7 | **Tiempo:** el tope sube de 8 s a 10 s mientras dure el rediseño. Al final se vuelve a bajar con optimización. | Sí. | — |
| R8 | **Cómo se acepta el rediseño:** como paquete, no paso a paso, porque R1 baja la cobertura antes de que R3 y R4 la recuperen. Se compara contra la base de hoy (`50f5ecf`). Condiciones: plantas ≥ 14, apoyo de carga ≥ 90 % con la viga de R2, circulación de 1 piso ≤ 20 %, 2 pisos ≤ 20 % de mediana, 0 caen en el 06. Cada paso sigue con su commit y su medición; si el paquete no llega, se revierte entero a `50f5ecf`. | Sí. | método |
| R9 | **Al final:** los 7 críticos del m5 sobre el commit final, con `/usage` del usuario antes. | Sí. | nota |

Orden propuesto: R7 → R2 (medida) → R3 → R4 → R1 → R6 → R5 → críticos (R9).

## Decisiones del usuario sobre el rediseño (2026-12-22)

Aprobadas una por una, con el análisis de su crítico (`doc/criticas_rediseno_m5_2026-12-22.md`):
- **R1:** sí, con los cambios del estructural:
  - tolerancia de 0,6 m;
  - luz entre líneas de apoyo de abajo ≤ 4,9 m (≤ 6,6 m con vigueta en I);
  - un vano > 2,4 m en el muro de abajo cuenta como viga.
- **R2:** sí; hasta 2 vigas por piso si una es del garaje. Además:
  - tope de 6,6 m como dato;
  - extremos de la viga sobre muro o pilar;
  - los tramos ≤ 2,4 m son dinteles y van aparte;
  - sin arriostramiento alto sobre la viga.
- **R3:** sí, con los cambios de circulaciones y arquitectura. Decisión (a): el great room es camino de familia
  declarado, no cruce. Decisión (b): en 1 piso, lo social puede quedar entre la entrada y el ala privada.
- **R4:** sí, con los cambios de los dos críticos:
  - alineación ± 1,2 m, solo bajo el piso alto, más una fila cada ≤ 7,6 m;
  - `lineas_transversales_ok`;
  - el sobrante va primero a las dos franjas dentro de su tolerancia, luego al recinto y al final a guardado
    (≥ 0,6 × 0,9 m, tope del 2 % de la útil, nunca a un húmedo).
- **R5:** `factor_util` por número de pisos en `factores.yaml` (0,76 en 1 piso, 0,80 en 2; se calibra después de
  R3). Sin lazo m5 → m3; el m5 solo informa el sobrante.
- **R6:** versión sin catálogo:
  - `fondo_min_m` 0,72 libre y `frente_min_m` 0,9 por tipo en `distribucion.yaml`;
  - un closet de abrigos de 0,6 m queda como aviso «no apto para colgar»;
  - los anexos cuentan como closet de blancos.
- **R7:** tope de 10 s, medido como la mediana `seg_m5` del arnés, durante el paquete; vuelve a 8 s al cerrarlo. Sin
  subir `intentos`.
- **R8:** todo lo que propone código:
  - rama `m5-rediseno`;
  - paso 0 de refactor (`busqueda.py`);
  - cada parte en su módulo con bandera en `distribucion.yaml`, apagada hasta aceptar y luego retirada;
  - R5 y R6 fuera del paquete;
  - criterios del paquete: plantas ≥ 14 en la peor semilla; 0 caen en el 06 en las 3; apoyo y circulación por
    mediana; `seg_m5` ≤ 10 s; ni `exceso_15` ni `pasan_07` empeoran;
  - punto de corte tras R3 + R4: si la circulación de 1 piso no baja de 25 %, parar antes de R1.
- **R9:** los 7 críticos del m5 al final, con `/usage` antes.

Orden: paso 0 (rama y refactor) → R2 (medida) → R3 → R4 → corte → R1 → aceptación del paquete. Aparte: R6, R5.
