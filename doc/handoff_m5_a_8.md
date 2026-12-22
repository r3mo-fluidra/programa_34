# Handoff: llevar el m5 a 8 (2026-12-22)

Pausa en los demás módulos. El trabajo se centra solo en el m5 (`programa_34/m5_distribucion`) hasta que tenga
**promedio ≥ 8 y ≥ 7,5 en cada uno de sus 7 críticos**. Rama `m5-distribucion`, commit de partida `220978d`, sin push.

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
