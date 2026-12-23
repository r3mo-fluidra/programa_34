# Informe de la etapa Z1: esquema de zonas y ejes (2026-12-22)

Rama `m5-rediseno`. Plan: `doc/plan_m5_zonas_ejes.md` (Z1, S1–S12, D1–D4, E1–E4). Z1 no cambia ninguna planta ni
escribe en el 05 (E2).

## Qué se hizo

- Paquete `programa_34/m5_distribucion/esquema/`. La entrada es `esquemas(ctx, poligonos, frente, config, lote=None,
  huella_max_m2=None)` y devuelve los 3 mejores esquemas de la variante: primero los válidos y uno por tipología. No usa
  azar y tarda menos de 0,01 s por variante.
  - `modelos.py`: `ConfigEsquema` (sección `esquema` de `distribucion.yaml`), `Eje`, `Bloque`, `Conexion` y `Esquema`
    (con `a_dict()` para Z4).
  - `dimensionar.py`: asigna el bloque de cada espacio. Primero manda `bloque_de`, después `flex_piso_1` y por último
    la zona. Arriba, el servicio va al privado. El área objetivo es programa × 1,03 + pasillo estimado, con circulación
    por partes (D1). Solo el privado lleva pasillo: (lado largo − 3,0) × 1,0. La escalera usa el área de la U.
  - `tipologias.py`: árboles de guillotina fijos con el reparto por área y el lado mínimo en la grilla. El garaje mide
    11 × 10 celdas (6,6 × 6,0) por S4. También elige la huella alta sobre los ejes del piso 1.
  - `ejes.py`: los ejes son los bordes de los bloques de los dos pisos, sin el borde interior de una L. Mide la luz
    solo donde hay piso encima (S8) y agrega ejes si hace falta. Agrega arriostramiento a ≤ 7,6 m en los dos sentidos
    (S7). Marca los tramos de eje sin muro debajo y los muros altos sin muro debajo.
  - `reglas.py`: conexiones y descartes (conexiones obligatorias, S1, S5, S10, S11, bloque partido, huella máxima) y el
    puntaje.
- Sección `esquema:` en `datos/perfiles/california/distribucion.yaml` con `activo: false` y la fuente o el criterio de
  cada valor. Se valida en `validacion.py`.
- Herramienta `herramientas/dibujar_esquema.py`, que reutiliza el lienzo de `dibujar_plantas.py` (ahora importable).
- Pruebas: `tests/m5_distribucion/test_esquema.py` (11). La suite da 841 pasan y 1 xfail.
- 05, 06 y 07 del ejemplo: solo cambia la línea del hash de la entrada (distribucion → 05 → 06 → 07). La prueba
  `test_con_activo_false_el_05_no_cambia` genera el 05 sin la sección `esquema` y comprueba que es idéntico salvo esa
  línea.

## Tipologías

Cada tipología se prueba también en espejo (garaje a la izquierda o a la derecha). El ancho de la huella se dimensiona
de 12,0 m hacia abajo y la huella queda pegada al lateral del garaje. Salen ≤ 16 tipologías por variante.

- **Privado arriba** (2 pisos): `fondo_l`, `fondo_banda`, `lateral`, `lateral_l`, `tres_columnas`, y las que llevan la
  escalera detrás del servicio, abierta a lo social: `fondo_escalera_atras`, `lateral_escalera_atras` y
  `tres_columnas_escalera_atras`. En las primeras, la escalera va junto a la entrada.
- **Privado en el piso 1** (1 piso, o el principal abajo): `ala_lateral`, `ala_lateral_l`, `ala_tras_servicio`,
  `ala_frente`, `ala_frente_l`, `ala_fondo` y `ala_fondo_escalera` (esta solo en 2 pisos). Todas tienen una sola ala
  privada (D4).
- **E4:** la pasada con habitable sobre el garaje solo corre si ninguna tipología pasa los descartes. En el ejemplo no
  hizo falta nunca.

## Resultado por variante (mejor esquema)

Columnas: «vál.» son los válidos entre los candidatos guardados; «área» es la suma de las diferencias de área entre
bloques (%); «circ.» es la circulación por partes (%); el porcentaje de «envolvente» es el piso alto sobre el bajo.

| variante | vál. | mejor tipología | puntaje | área | circ. | envolvente |
|---|---|---|---|---|---|---|
| p2-max-v1, v6 | 3/3 | fondo_escalera_atras, 11,4 m | 75,6 | 9,4 | 19,3 | escalonada 58 % |
| p2-max-v2, v4 | 3/3 y 2/2 | fondo_escalera_atras, 12,0 m | 69,8 | 10,2 | 17,0 | escalonada 54 % |
| p2-max-v3, v5 | 1/1 | fondo_escalera_atras, 11,4 m | 70,6 | 9,4 | 19,3 | escalonada 58 % |
| p2-opt-v1 | 2/3 | fondo_escalera_atras, 10,2 m | 73,0 | 6,3 | 20,7 | escalonada 57 % |
| p2-opt-v2, **v5** | 1/3 | fondo_escalera_atras, 10,8 m | 68,7 | 10,9 | 20,4 | escalonada 52 % |
| p2-opt-v3 | 2/3 | fondo_escalera_atras, 10,8 m | 68,6 | 6,1 | 20,3 | escalonada 55 % |
| p2-opt-v4 | 1/2 | fondo_escalera_atras, 11,4 m | 66,1 | 8,9 | 18,8 | escalonada 50 % |
| p2-opt-v6 | 1/2 | fondo_escalera_atras, 11,4 m | 18,6 | 22,9 | 30,7 | escalonada 48 % |
| p2-min-v1, **v3** | 2/3 | fondo_escalera_atras, 8,4 m | 57,2 | 13,1 | 24,7 | escalonada 50 % |
| p2-min-v2 | 2/3 | fondo_escalera_atras, 9,6 m | 39,0 | 22,4 | 33,6 | escalonada 47 % |
| p2-min-v4 | 1/1 | ala_fondo, 11,4 m | 27,6 | 24,5 | 37,9 | escalonada 27 % |
| p2-min-v5 | 2/3 | fondo_escalera_atras, 9,0 m | 43,4 | 19,7 | 31,9 | escalonada 50 % |
| p2-min-v6 | 1/1 | ala_fondo, 11,4 m | 31,5 | 22,7 | 35,8 | escalonada 29 % |
| p1-max-v1, v2, v3, v5, v6 | 3/3 | ala_frente_l, 12,0 m | 72,7 | 12,1 | 10,8 | rectangular |
| p1-max-v4 | 1/1 | ala_fondo, 12,0 m | 38,4 | 37,6 | 29,0 | rectangular |
| p1-min-v1, v3, v5, v6 | 3/3 | ala_frente_l, 12,0 m | 68,7 | 14,6 | 14,3 | rectangular |
| p1-min-v2 / **v4** | 3/3 | ala_frente_l, 12,0 m | 71,3 / 66,3 | 13,7 | 16,6 | rectangular |

Las 30 variantes tienen al menos un esquema sin descarte. Ninguna crujía con piso encima pasa la luz y ninguna
habitable queda sobre el garaje. Los candidatos descartados caen casi siempre por S1 (borde servicio–social de 1,8 o
2,4 m, menos de 2,7 m).

## Dibujos

En `proyectos/ejemplo/planos/esquema_z1/` están el primero (`-e1`) y el segundo (`-e2`) esquema de `p1-min-v4`,
`p2-min-v3` y `p2-opt-v5`. El `-e2` de `p2-opt-v5` está descartado y lo muestra en rojo. Para rehacerlos:
`python herramientas/dibujar_esquema.py proyectos/ejemplo <carpeta> [--n N] [ids]`.

## Qué falló o quedó pendiente

1. **El piso alto queda corto en varias casas de 2 pisos.** Al privado de arriba le falta 22–30 % de su objetivo en
   p2-min-v1, v2, v3 y v5 (p2-min-v3: 40,3 de 52,0 m²) y 12–17 % en p2-max-v2 y v4, p2-opt-v2, v4, v5 y v6 y
   p2-min-v4 y v6. Las demás quedan entre −6 % y +2 %. La causa es que la huella alta no pisa el garaje (E4) y solo usa ejes del piso 1. En
   Z3 puede no caber un dormitorio. Ver la duda 1.
2. **La escalera va al fondo, en la esquina del patio,** en todos los mejores esquemas de 2 pisos
   (`fondo_escalera_atras`). En este lote de 12,2 m es la única forma de que el piso alto contenga la escalera sin pisar
   el garaje. El bloque escalera queda además más grande que la U (10–12 m² contra 8,6): el sobrante es descanso o
   paso en Z3.
3. **p2-min-v4 y v6 (principal abajo) y p1-max-v4 (estudio):** tienen una sola tipología válida y un puntaje bajo
   (28–38), con mucha diferencia de área y circulación de 29–38 %. Con lo social de 4,2 m de lado mínimo, un garaje de
   6,6 m, el flex y el privado no caben en 12 m de ancho.
4. **No implementado en Z1:**
   - split-bedroom (D4);
   - S6 (fachada de los dormitorios: se mide en Z2 y Z3);
   - los paños llenos de S7 (hacen falta las puertas);
   - S9 (headroom y chase);
   - S12, porque el 04 no trae `movilidad_reducida` (queda en `medido.s12`);
   - la tipología de garaje adelantado;
   - el chequeo de que la cocina tenga campana al exterior.

   S3 (forma) solo puntúa. No se corrió el arnés `medir_m4_m5.py` porque Z1 no cambia plantas.
5. **El largo mínimo de conexión va como dato:** el m6 no tiene una función suelta de ancho + marcos + manija (está
   dentro de `m6_aberturas/aberturas.py`). Los valores del YAML muestran la suma con los datos de `aberturas.yaml`.
6. **Espejos empatados:** el garaje a la derecha gana por orden alfabético (`der` < `izq`). Se guarda un esquema por
   tipología.
7. **Exteriores:** `esquemas` recibe el lote del 01 como parámetro opcional; si no se pasa, el antejardín y el patio no
   tienen fondo. La circulación exterior es el retiro lateral del lado sin garaje.

## Dudas para el usuario

1. **Piso alto corto en 2 pisos (sobre todo p2-min).** ¿Se acepta que el piso alto pise parte del garaje, con viga
   declarada, cuando sin eso al privado le falta más de 15 %? Hoy E4 solo lo permite si ninguna tipología pasa los descartes.
2. **Escalera al fondo, abierta al social y junto al patio.** ¿Vale como tipología principal de 2 pisos, o se prefiere
   junto a la entrada aunque el piso alto deba pisar el garaje?
3. **`social_hacia: via`** (p1-min-v4, p2-opt-v4). Con el patio siempre al fondo (E1), lo social va al fondo y pierde 5
   puntos por no dar a la vía. ¿Debe tocar la vía y el fondo a la vez (franja de punta a punta)?
4. **S5 «ni debajo» y E4.** Lo leí así: habitable sobre el garaje es la última opción de E4, no un descarte de S5.
   ¿Es correcto?
5. **Puntaje.** Los pesos de `esquema.puntaje` son criterio mío y están por calibrar: área 1 por punto de %,
   implantación 5, apilar 3, sobre el garaje 30. ¿Algún peso a cambiar después de ver los dibujos?

## Ajustes tras la revisión del usuario (2026-12-22)

El usuario aprobó las cinco respuestas a las dudas de arriba. Cambios:

1. **El piso alto envuelve el garaje.** La huella alta es un rectángulo que contiene la escalera, menos el garaje: así
   pasa por encima del paso y de la entrada en vez de quedarse sobre el fondo. El privado puede tener hasta 3
   rectángulos (cuenta como forma en el puntaje). Solo si aun así al privado le falta más de
   `esquema.faltante_alto_max_pct` (15 %), se prueba cubrir parte del garaje con viga declarada (E4); los esquemas
   con faltante > 15 % van detrás de los demás. El exceso de área alta se acota a 1,2 × el objetivo (antes 1,35).
   Faltante del privado alto: p2-min-v1/v3 de 23 % a 2 %, p2-min-v2 de 29 % a 1 %, p2-min-v5 de 25 % a 7 %,
   p2-opt-v2/v5 de 17 % a −4 %. Sigue p2-opt-v6 con 21 % (puntaje 15,5; ya era la peor).
2. **Escalera junto a la entrada:** ya existía en las tipologías con el grupo de la entrada (`fondo_l`,
   `fondo_banda`, `lateral`, `tres_columnas`). Compite por puntaje: gana en p2-opt-v3 (`fondo_l`); en las demás
   pierde por diferencia de área (25–30 %) y circulación. `fondo_escalera_atras` sigue siendo la mejor casi siempre.
3. **`social_hacia: via`:** lo social cumple si toca el patio (E1); no tiene que tocar la vía (p1-min-v4 sube de
   66,3 a 71,3).
4. S5 «ni debajo» como última opción de E4: confirmado, sin cambio.
5. Pesos del puntaje: se calibran después de estos ajustes.

Además, el dibujo rotula la segunda parte de cada L; en lo social se llama **paso** (entrada → social).
Dibujos de las testigo rehechos en `proyectos/ejemplo/planos/esquema_z1/`.

| testigo | tipología | puntaje | faltante privado alto | circulación |
|---|---|---|---|---|
| p1-min-v4 | ala_frente_l-der | 71,3 | — | 16,6 % |
| p2-min-v3 | fondo_escalera_atras-der-9,0 m | 60,5 | 2 % | 20,6 % |
| p2-opt-v5 | fondo_escalera_atras-izq-10,8 m | 66,5 | −4 % | 22,3 % |

Pendiente: en 1 piso el privado de p1-min-v4 sigue corto (45,7 de 53,8 m²); la escalera de 2 pisos sigue al fondo;
p2-opt-v6, p2-min-v4/v6 y p1-max-v4 con puntaje bajo.

## Z2: accesos (2026-12-22)

Módulo `programa_34/m5_distribucion/esquema/accesos.py`. Cada conexión obligatoria del esquema pasa a ser un acceso
con tipo, ancho, tramo sobre su borde, lado de barrido, zona libre (≥ 0,9 m de fondo) y margen para deslizarlo en
Z3. Anchos y marcos de `aberturas.yaml`; lo propio en `esquema.accesos` de `distribucion.yaml`. `esquemas(...,
accesos_datos)` los calcula para los esquemas que devuelve; sin ese argumento, Z1 queda igual. No toca el 05 (E2).

Decisiones del usuario: cortafuego garaje–casa que abre hacia el servicio; cocina–social vano (o abierto si la
variante fusiona en great room o planta abierta), guardado en el ancla de la cocina (`cocina_social`); puerta de
servicio al retiro lateral opcional, si el servicio toca ese lado.

Orden y objetivo de cada acceso: portón centrado; puerta principal centrada en la entrada; mudroom → cocina (vano)
lo más cerca del garaje; cortafuego junto a ese vano; entrada → social alineado con la principal; patio en el fondo,
del lado lejos del servicio; llegada de la escalera cerca de la principal; acceso único al ala privada de 1 piso;
llegada alta hacia el centro del privado. Cada uno evita las zonas libres de los que ya están puestos.

Resultado en las 30 variantes (mejor esquema): **ningún acceso obligatorio falla**. Avisos: en 17, la puerta
principal tiene 0,29 m de margen (entrada de 1,8 m de frente; pide 0,3). El primer intento ponía la llegada de la
escalera y el vano de la cocina en la misma esquina de lo social (15 variantes); se resolvió haciendo que cada acceso
evite las zonas libres ya puestas.

Pendiente para Z3: la llegada de la escalera abajo y arriba quedan en extremos opuestos de su bloque, coherente con
un tramo recto, pero la forma de la escalera aún no se verifica contra esas llegadas.
