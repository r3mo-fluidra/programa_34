# Críticas al plan de m4 y m5 (`doc/plan_m4_m5_2026-12-22.md`, commit `35c71eb`)

Revisaron el plan cinco críticos: arquitectura, circulaciones, estructural, normativa y código. S = solo código o
datos del módulo; D = decisión del usuario.

## Notas estimadas si el plan se cumple tal cual

| crítico | m4 | m5 | qué falta para ≥ 8 |
|---|---|---|---|
| arquitectura | 7,5 | 7,0–7,5 | planta baja sin pasillo; planta alta sobre el garaje; directas críticas al 100 %; principal ≥ 3,6 m como regla dura |
| circulaciones | 7,5 | 7,5 (8 con circulación de una pieza y cruces del 06 = 0) | publicar `bano_compartido` y `ala_privada` (C4) |
| estructural | — | 6,5 | recorte alineado como regla; muros de carga protegidos en B1 y B3; luces; apilado por distancia; arriostramiento |
| normativa | 7,0 | 7,8 | una sola fuente de 0,914; garaje–dormitorio como regla dura; altura libre de escalera; R328 en el m5 |
| código | 8,3 → 8,4 | 7,5 | partir `generador.py`; `comun/acceso.py`; dataclass `Planta`; arnés con semillas y con el m6 |

## Correcciones al diagnóstico (lo que cambia del plan)

1. **A1 tal como está escrita no cambia nada** (código y circulaciones coinciden). Con la grilla de 0,6 m, un borde
   mide 0,6 o al menos 1,2: los dos criterios rechazan 0,6 y aceptan 1,2. Las causas reales son estas:
   - **Puente por recinto.** El m5 deja que un recinto atravesable (planta abierta, sala familiar, escalera) una
     dos piezas de circulación (`reglas.py:51-69`). El m6 abre una sola abertura por par recinto–circulación
     (`aberturas.py:229`) y camina la circulación como un solo espacio. Resultado: `sin_recorrido` en p2-min-v2,
     p2-opt-v3 y p2-max-v3. Hay 6 plantas con la circulación de planta baja en 2 o 3 piezas.
   - **Satélite usado como paso.** En p2-opt-v4, `bano_1` solo se alcanza a través de `closet_blancos_1`, que en
     el m6 es `una_abertura`.
   - **Cruces.** El m5 mide 0 cruces en todas las plantas; el m6 encuentra cruces de servicio por `sala_1` y de
     visitas por `mudroom_1`. Las listas `evitar` no son las mismas.
2. **Pasillo doble.** Junto al pasillo quedan columnas de circulación de 1,2 m (`generador.py:310-321`); en la
   planta alta de p2-opt-v3 hay 28 m² sin puerta. B2 tiene que cubrir este caso.
3. **B1 baja la circulación, pero no la construida.** Las celdas que se liberan (2 de ancho) no caben en la
   tolerancia del recinto vecino y quedan como `sobrante`. La huella no cambia. Para bajar la construida, la cola
   del pasillo tiene que salir de la huella, como un vacío de `casa_en_l` (D: deja una muesca en la fachada).
   `_ajustar_a_la_huella` supone el pasillo entero, y `reserva_huella_pct: 4` de `factores.yaml` se contaría dos
   veces.
4. **B3 casi ya está.** El pasillo ya termina donde empieza la franja social. Arquitectura propone ir más lejos:
   que la planta baja no tenga pasillo (vestíbulo junto al garaje → great room) y que eso sea la regla, no la
   excepción (D, cambia D-M5-14). Circulaciones advierte del riesgo: el estar que reparte es justo lo que hoy
   produce puentes y cruces. Solo se admite si la circulación sigue en una pieza y las visitas dan 0 cruces.
5. **C1 no es aditivo** (código). `muros_y_circulacion_m2` sale del `factor_util` del 03, y cambiarlo mueve
   `construida_m2`, que usan el m5 y el m7. Propuesta: un campo nuevo `circulacion_prevista_m2`, o directamente C3
   (factores medidos después de la fase B), como prefiere arquitectura.
6. **C2 hoy no descarta nada.** p1-max pide 202 m² y la huella es de 209. La causa de que no quepa es el factor
   de circulación; solo actúa junto con C1 o C3. Arquitectura prefiere que el 03 recorte los opcionales del
   p1-max hasta que quepa (D).
7. **C5 es D.** Un componente nuevo del puntaje del m4 obliga a cambiar los pesos de `alternativas.yaml`.
8. **D3 ya es un dato.** `distribucion.yaml` pide 3,6 m al principal, pero como aviso. Hay que volverlo regla dura.
9. **Estructura.**
   - El recorte de la planta alta (`generador.py:270-273`) deja muros altos sobre la luz del garaje.
   - B1 y B3 pueden dejar los muros del pasillo alto sobre la sala.
   - Faltan luces (`luz_max_m`), apilado medido por distancia al muro húmedo y arriostramiento con las aberturas
     del 06.
   - Arquitectura apunta a la causa de fondo: la planta alta mide 66–70 % de la baja. En California lo típico son
     dormitorios sobre el garaje (D).
10. **Normativa.**
    - Usar una sola fuente para 0,914 (hoy está en el catálogo como 0,91, en `aberturas.yaml` y en los pesos).
    - Garaje–dormitorio sin abertura (R302.5.1) como regla del m5.
    - Altura libre de la escalera (R318.7.2).
    - El retiro 25b es zonificación local y el garaje de 6,6 × 6,6 es práctica, no CRC.
    - Corregir la vigencia de R328 en el repo: «Effective July 1, 2024», según la fuente secundaria.

## Metas corregidas

| meta | plan | propuesta de los críticos |
|---|---|---|
| circulación, 2 pisos | mediana ≤ 22 % | mediana ≤ 20 % y máximo ≤ 24 % (circulaciones) |
| circulación, 1 piso | mediana ≤ 22 % | ≤ 16 % (arquitectura) |
| sin puerta | ≤ 3 m² de mediana | ≤ 3 m² de mediana y ≤ 8 m² por planta |
| variantes con planta | ≥ 20–22 (había una incoherencia) | ≥ 90 % de las publicadas |
| directas | ≥ 70 % | críticas al 100 % (cocina–comedor, garaje–mudroom, entrada–escalera, principal–vestier) y el resto ≥ 60 % |
| apoyo | muros altos ≥ 75 %, carga ≥ 85 % | 100 % en exteriores y pasillo, con una viga declarada por piso, medido solo sobre muros de carga y de corte (estructural) |
| aceptación de cada paso | — | `circulacion_partida` = 0, cruces del 06 = 0, ninguna planta que caiga en el 06 |

## Medición y rendimiento (código)

- Hoy el ejemplo tarda 6,7 s: `construir` ~40 %, grafo y validación ~33 %, `evaluar` ~22 %.
- El arnés de 270, 300 y 330 intentos no mide ruido, porque las secuencias son prefijos unas de otras. Hay que
  pasar a 3 semillas × 300 intentos y añadir la corrida del m6.
- `circulacion_sin_puerta` cuesta ~2 ms: dejarla en `evaluar`.
- `descansos` se calcula dos veces por intento.
- Techo: el ejemplo en 8 s o menos.
- Criterio compartido con el m6: un `comun/acceso.py` con `piezas`, `dormitorios_sin_bano` y `una_abertura`, y
  los datos leídos de `aberturas.yaml` como entrada aditiva del 05.
