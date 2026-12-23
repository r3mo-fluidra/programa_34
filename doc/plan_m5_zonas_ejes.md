# Plan del m5 por zonas y ejes (2026-12-22)

Aprobado por el usuario el 2026-12-22. Reemplaza el orden R3 → R4 → R1 del rediseño y las capas de
`doc/estrategia_m5_2026-12-22.md` (esa estrategia queda como diagnóstico y fuentes). R2 (medida de vigas) se mantiene.

Revisado el 2026-12-22 con cinco críticos (arquitectura, circulaciones, estructura, normativa y carpintería). El
usuario aprobó todo lo que proponen: las reglas S1–S12 de Z1, la cocina anclada a un acceso y las decisiones D1–D4
del final. Las citas de norma de los críticos de normativa y estructura se tratan como criterio hasta cotejarlas con
el texto vigente.

## La idea

El m5 diseña como un arquitecto: primero lo grueso y después cada zona por separado.

1. **Distribución general de las grandes áreas:** privada, social, servicio, antejardín y patio.
2. **Ejes guía** transversales y longitudinales, donde van los muros estructurales o las columnas.
3. **Envolvente rectangular o escalonada.**
4. **Parqueadero.**
5. **Escaleras**, si hacen falta.
6. **Espacios dentro de cada zona:** un módulo por zona la resuelve, y al final se une todo.

Los pasos 1–5 dan un **esquema**: bloques de zona alineados a ejes, con sus puntos de conexión. El paso 6 llena
cada bloque con su módulo de zona y une el resultado. Las puertas y los accesos entre zonas son **datos de entrada**
de cada módulo, no un resultado: así la circulación se traza entre accesos conocidos.

## Qué existe hoy para cada paso

| paso | hoy | dónde | estado |
|---|---|---|---|
| 1. zonas | Cada espacio trae `zona` (social, privado, servicio, circulacion) y el 04 trae `implantacion` (`social_hacia`, `garaje`, `principal_hacia`) y `fachadas`. No hay geometría de zonas: el m5 solo ordena cada recinto de 0 (vía) a 1 (fondo). | m4; `zonificacion.objetivo` | parcial |
| 1. antejardín | Es el retiro frontal del 02 (la huella del ejemplo empieza a 6,1 m de la vía). No se diseña. | m2 | solo norma |
| 1. patio | No tiene área ni posición. Es lo que queda al fondo; el m6 abre ahí una puerta. `exigencias.patio_min_m2` del 02 vale 0 en el ejemplo. | m2, m6 | falta |
| 2. ejes | No existen como decisión. Los únicos ejes son los muros del pasillo. R2 mide qué muros altos no apoyan. | `metricas_estructura.py`, `vigas.py` | solo medida |
| 3. envolvente | El 02 da un rectángulo por piso. El m5 escalona de rebote: recorte alto de hasta 2,4 m y casa en L sobre un final de franja vacío. | `generador.combos`, `casa_en_l.py` | sin decisión |
| 4. parqueadero | El garaje es un espacio del m3 (zona `servicio`, `agrupar`), con fachada a la vía en el 04. El m5 lo pone en la primera fila de una franja. | m3, m4, `generador._por_zonas` | recinto más |
| 5. escaleras | El m5 prueba forma, lado y altura por combo; la escalera queda en el mismo lugar en los dos pisos. Es zona `circulacion`. | `generador._escaleras` | sin rol de ancla |
| 6. espacios | El empaque en filas funciona bien dentro de un rectángulo; hoy llena franjas a los lados del pasillo. | `empaque.py` | reutilizable |

Áreas del ejemplo (04, m² de programa sin circulación), para dimensionar los bloques:

| variante | piso 1 | piso 2 |
|---|---|---|
| p2-max-v1 | social 93,0; servicio 70,7 (con garaje); circulación 5,5 | privado 74,0; servicio 1,2; circulación 5,5 |
| p2-min-v4 | social 37,5; servicio 46,4; privado 23,0 | privado 24,0 |
| p1-max-v3 | social 66,3; servicio 49,3; privado 56,5 | — |

El garaje cae dentro de `servicio`: el esquema lo separa como bloque propio (paso 4).

## Etapas

Rama `m5-rediseno`. Cada etapa: commit, suite en verde, arnés (`herramientas/medir_m4_m5.py`) y dibujo. Todo
nuevo entra con bandera en `distribucion.yaml`, apagada hasta aceptar; contratos aditivos; el catálogo no se toca.

### Z1. Esquema: zonas y ejes (pasos 1, 2 y 3). **Empezar aquí.**

Módulo nuevo `programa_34/m5_distribucion/esquema/` (o `esquema.py` si cabe en ~300 líneas). No cambia ninguna
planta: produce el esquema y lo dibuja.

**Entrada:** el contexto de la variante (espacios con zona, área, piso y fachada; `implantacion`; `apilar`), los
polígonos por piso del 02, el frente (lado de la vía) y la grilla de 0,6 m.

**Salida, por variante** (una lista corta de esquemas candidatos, con puntaje):
- `ejes`: coordenadas de los ejes longitudinales (paralelos a la profundidad vía → fondo) y transversales, en la
  grilla, comunes a los pisos;
- `bloques` por piso: rectángulos alineados a ejes para `entrada`, `social`, `servicio`, `privado`, `garaje` y
  `escalera`, cada uno con su área objetivo y su área real;
- `exteriores`: `antejardin` (retiro frontal) y `patio` (rectángulo del lote detrás de la huella, o junto a lo social
  si `social_hacia: lateral`);
- `envolvente`: `rectangular` o `escalonada`, con el recorte del piso alto sobre un eje;
- `conexiones`: los bordes compartidos que tienen que llevar paso: entrada–social, garaje–servicio
  (mudroom), **servicio–social (mudroom → cocina)**, social–patio, escalera–entrada o social en el piso bajo,
  escalera–privado en el alto. Cada una con su largo mínimo (S4).

**Reglas del esquema** (todas como dato en `distribucion.yaml`, sección nueva `esquema`):
1. Área del bloque = suma de las áreas del programa de esa zona y ese piso + su circulación **por partes** (D1):
   pasillo = largo estimado por tipología × 1,0 m; escalera y descansos en su propio bloque; vestíbulo en el bloque
   `entrada`; holgura residual ≤ 3 %. Meta de circulación total 16–20 %, calibrada con las tres plantas testigo.
   El garaje sale del servicio con su área del programa. Qué bloque recibe cada tipo lo dice el mapa `bloque_de`
   (S2), no la zona del catálogo.
2. **Ejes:**
   - siempre los muros exteriores;
   - longitudinales interiores de modo que ninguna crujía **con piso habitable encima** pase de `luz_max_m`
     (4,9 m; 6,6 m solo sobre el garaje, con vigueta en I). Bajo cubierta (1 piso, o la parte baja que deja el
     recorte) hay cerchas y no se fuerzan ejes (S8);
   - líneas de arriostramiento a ≤ 7,6 m en **los dos sentidos** (S7);
   - transversales en los bordes de los bloques;
   - cada borde de bloque cae sobre un eje, con tolerancia de 0,6 m (R1).
3. **Garaje (paso 4):** junto a la vía (`fachada_04`), contra un lateral, con su luz entre dos ejes. Nunca
   habitable encima salvo con la viga declarada de R2.
4. **Escalera (paso 5):** entre dos ejes, junto a la entrada o lo social abajo y en el borde del bloque privado
   arriba; misma posición en los dos pisos.
5. **Zonas (paso 1):**
   - entrada en la vía;
   - social hacia `implantacion.social_hacia` y con borde al patio;
   - servicio entre el garaje y lo social (garaje → mudroom → cocina);
   - privado: arriba en 2 pisos, sobre los ejes de abajo; en 1 piso, el ala con un solo acceso desde lo social o
     la entrada;
   - lo que `apilar` pide (húmedos) queda en bloques que se superponen entre pisos.
6. **Envolvente (paso 3):** rectangular si el área del piso alto ≥ 85 % de la baja; si no, escalonada, con el
   recorte sobre un eje transversal o longitudinal y nunca dentro de la luz del garaje.

**Reglas añadidas por los críticos** (S1–S12, aprobadas; también como dato en `esquema`):

| # | regla | criterio verificable |
|---|---|---|
| S1 | Conexión servicio–social obligatoria (mudroom → cocina) | borde servicio–social ≥ 2,7 m (lado mín. de la cocina) en el 100 % de los esquemas; sin él se descarta |
| S2 | Mapa `esquema.bloque_de: {tipo: bloque}` en `distribucion.yaml`, sin tocar el catálogo | closet_abrigos y medio_bano → `entrada`; closet_blancos → `privado`; estudio y dorm_huespedes en piso 1 → `flex` junto a la entrada |
| S3 | Forma de los bloques | lado ≥ el `lado_min` mayor de su programa; proporción 1:1 a 1:2,5; como máximo una L por piso (dos rectángulos sobre ejes) |
| S4 | Largo mínimo de cada conexión, con la misma función de ancho + marcos + manija que usa el m6 | puerta interior ≥ 1,2 m en grilla; principal ≥ 1,51 m; patio ≥ 2,43 m; portón: frente − portón ≥ 2 × 0,6 m (4,9 m → 6,1 m); 0,6 m entre portón y puerta principal |
| S5 | Garaje–vivienda | el garaje no comparte borde con `privado` (ni en planta ni debajo); su única puerta a la casa va a `servicio` |
| S6 | Fachada | todo dormitorio con borde exterior ≥ 1,5 m a ≥ 0,9 m del lindero; bloque privado con N dormitorios → fachada libre ≥ N × 1,5 m; social con borde al patio ≥ 2,43 m que no sea cocina ni servicio; Z2 reserva los tramos de puertas sin quitárselos a los dormitorios |
| S7 | Arriostramiento | ejes ≤ 7,6 m en ambos sentidos; por línea ≥ 2 paños llenos de ≥ 1,2 m, el primero a ≤ 3 m del extremo, ≤ 6,1 m entre paños; muro alto sobre muro bajo o vuelo ≤ 1,2 m |
| S8 | Luz solo con entrepiso | `luz_max_m` se mide solo en crujías con bloque arriba; borde de bloque sin muro y con bloque arriba ⇒ viga declarada (≤ 6,6 m) o la crujía ≤ 4,9 m |
| S9 | Escalera | hueco libre de voladizo y de la viga del garaje (headroom 2,03 m); ancho libre ≥ 0,914 m; lado del hueco perpendicular a las viguetas ≤ 3 m; chase ≥ 0,6 × 0,6 m junto a la escalera o al núcleo húmedo |
| S10 | Grafo de bloques por recorrido | visitas (entrada → social) no pasan por `privado`; evacuación de cada dormitorio a la escalera o salida sin pasar por otro dormitorio |
| S11 | Entrada | bloque `entrada` ≥ 2,25 m² (≥ 1,5 × 1,5 m), con salida a social sin pasar por privado |
| S12 | Movilidad reducida | con `movilidad_reducida = 1` el esquema exige bloque privado en piso 1 |

Húmedos: el eje húmedo superpuesto entre pisos lleva muro continuo; el apilado de baños se busca primero sobre
mudroom, lavandería o medio baño, y solo sobre la cocina si no hay otra opción.

**Cómo se genera:** se enumeran pocas tipologías, no una búsqueda al azar:
- garaje a la izquierda o a la derecha;
- social al fondo o al lateral (lo da el 04);
- franja privada arriba completa o escalonada;
- 1 o 2 ejes longitudinales interiores;
- en 1 piso, una sola ala privada o split-bedroom (D4);
- lote angosto (frente de 10–12 m) y garaje adelantado o al ras, si el 02 lo permite.

Cada tipología se dimensiona con las áreas y se ajusta a la grilla y a los ejes. Las reglas S1, S5, S10–S12 y las
conexiones obligatorias descartan el esquema; el resto puntúa. El puntaje castiga:
- la diferencia de área de cada bloque;
- una crujía con piso encima mayor que la luz;
- un muro alto sin eje debajo;
- una conexión más corta que su mínimo;
- una línea de arriostramiento sin paños llenos.

**Dibujo:** extender `herramientas/dibujar_plantas.py` (o un `dibujar_esquema.py`) para pintar bloques por zona,
ejes como líneas de trazo y punto, conexiones como marcas, antejardín y patio.

**Criterio para pasar a Z2:**
- el usuario mira los esquemas de las tres plantas testigo (p1-min-v4, p2-min-v3, p2-opt-v5) y los aprueba o
  corrige;
- todas las variantes del ejemplo tienen al menos un esquema sin conexión faltante ni regla de descarte;
- ninguna crujía con piso encima pasa la luz;
- ningún bloque es inviable por lado mínimo (se confirma en Z3).

### Z2. Accesos y conexiones

Posición concreta de cada acceso sobre su borde: puerta principal en la fachada a la vía, portón del garaje,
puerta al patio, llegada de la escalera y los pasos entre bloques (`conexiones` de Z1). Son los datos de entrada de
los módulos de zona.

Cada acceso guarda además:
- `tipo`: puerta batiente, corrediza o vano. Cocina–social es **vano** (o abierto si pasa de `vano_ancho_max_m`);
  garaje–casa, puerta cortafuego de 0,81 m con autocierre;
- `lado_barrido` y `zona_libre`: la puerta abre hacia el recinto que no lleva mueble principal contra ese borde, y
  su barrido cae en un área libre ≥ 0,9 × 0,9 m que el módulo de zona no puede ocupar;
- `margen_m`: ≥ 0,3 m de borde sobrante para poder deslizar el acceso sin cambiar de borde.

### Z3. Módulos de zona (paso 6)

Un módulo por zona, con la misma interfaz:
- **recibe** su bloque (rectángulo o L), su programa (los espacios de esa zona y piso) y sus accesos;
- **devuelve** recintos, circulación interna y puertas, o un motivo de falla.

Además recibe **anclas** (`anclas: {acceso_id: tipo}`): recintos que deben tocar un acceso concreto. El empaque
coloca primero los recintos anclados; si no puede, devuelve un motivo de falla. Así se fija la cocina (ver abajo).

| módulo | reglas propias |
|---|---|
| `zona_privada` | pasillo solo del ala, de la escalera o del acceso a los dormitorios; baño compartido al pasillo; principal con vestier y baño en suite; un solo acceso |
| `zona_social` | great room que reparte (decisión (a): camino de familia declarado); paso de 0,9 m pegado a un lado y `paso_en_sala_m2`; cocina junto al servicio; borde al patio |
| `zona_servicio` | garaje → mudroom → cocina sin cruzar lo social; lavandería, despensa y cuarto de máquinas en banda |
| `entrada` | vestíbulo, closet de abrigos y conexión a la escalera y a lo social |

Por dentro reutilizan `empaque.py`. Se prueban de a uno, empezando por `zona_privada`, que es la que más
circulación genera hoy.

### Z4. Unión y validación

Se juntan los bloques. Se verifica que cada conexión tenga su puerta en los dos lados y se corren las reglas
(`reglas.py`), las métricas (`metricas.py`, con R2) y el m6.

**Segunda verificación, por recinto y no por bloque.** Lo que Z1 y Z2 prometen solo se sabe cumplido cuando las
zonas están llenas. Métricas nuevas (en `medido`):
- `cocina_toca_acceso_servicio = 1` y `cocina_adyacente_estar = 1` (con sala familiar, comedor o el recinto
  fusionado);
- garaje → cocina solo por garaje, mudroom y cocina (`servicio_pasa_social = 0`), ≤ 8 m;
- cocina → comedor directo o ≤ 3 m; cocina → patio ≤ 8 m solo por social; entrada → cocina ≤ 10 m;
- `visitas_pasan_privado = 0`, `evac_pasa_dormitorio = 0`;
- el vano cocina–social deja ≥ 0,9 m de paso libre contra encimera o isla (≥ 1,07 m entre isla y encimera);
- ninguna puerta barre sobre un mueble principal.

Si algo falla, se reintenta Z3 con otro orden; si sigue fallando, cuenta como caída del esquema y se prueba el
siguiente candidato de Z1. Lo que hoy hace `busqueda.py` pasa a buscar entre
esquemas y variantes de cada zona.

### Z5. Aceptación y críticos

Criterios de R8 contra la base de `55aa3f5` (handoff): plantas ≥ 14 en la peor semilla, 0 caen en el 06, apoyo con
vigas ≥ 90 %, circulación ≤ 20 % en 1 y 2 pisos, `seg_m5` ≤ 10 s. Luego los 7 críticos del m5 con `/usage` antes
(R9). R5 (`factor_util` por pisos) y R6 (closets) siguen aparte.

## La cocina entre servicio y social (aprobado 2026-12-22)

La cocina es zona `social` en el catálogo, pero tiene que tocar el servicio (garaje → mudroom → cocina). No es un
bloque propio: multiplicaría combinaciones y choca con las fusiones (great room, planta abierta). Se resuelve así:

1. **Z1:** la cocina (o el recinto fusionado que la cubre) pertenece al bloque social; el borde servicio–social
   ≥ 2,7 m es obligatorio (S1).
2. **Z2:** fija el acceso mudroom → cocina sobre ese borde, como vano, con margen de 0,3 m.
3. **Z3:** el módulo social recibe el ancla «cocina toca ese acceso» y el de servicio «mudroom toca el mismo
   acceso».
4. **Z4:** re-verifica por recinto (métricas de arriba) y reintenta o descarta.

Notas: una cocina interior es válida, pero la campana tiene que salir al exterior (muro exterior o ducto previsto;
si no, falla blanda). Puerta directa garaje–cocina: no está prohibida, pero es falla blanda; se prefiere el
mudroom. Muro cocina–garaje con yeso de 1/2 in.

## Decisiones tomadas (2026-12-22, a partir de los críticos)

- **D1. Circulación:** por partes, no por porcentaje fijo por zona (regla 1 de Z1). Meta 16–20 %.
- **D2. Patio:** sin área mínima en el perfil. Lado mínimo `patio_lado_min_m` 4,5 m y borde con lo social
  ≥ 2,43 m (criterio); el retiro posterior sigue viniendo del 02.
- **D3. Luz:** 4,9 m y 6,6 m sobre el garaje, solo con piso encima. Sin columnas sueltas en lo social: viga
  embutida (LVL o glulam) declarada como en R2, ≤ 6,6 m. Columna solo en el borde cocina–estar junto a la isla, y
  cuenta como apoyo en `vigas.py`.
- **D4. Un piso:** una sola ala por defecto. Split-bedroom es tipología enumerada cuando hay suite principal y
  ≥ 2 dormitorios, y solo si la circulación queda ≤ 20 %. Cada núcleo húmedo a ≤ 9 m del calentador o con
  recirculación.

## Diseño del módulo `esquema` aprobado (2026-12-22)

Paquete `programa_34/m5_distribucion/esquema/` (`modelos`, `dimensionar`, `tipologias`, `ejes`, `reglas`), tipologías
fijas cortadas en franjas (guillotina) y dimensionadas con las áreas, ≤ 16 por variante, se guardan las 3 mejores.
Herramienta `herramientas/dibujar_esquema.py` y pruebas en `tests/m5/test_esquema.py`. Decisiones del usuario:

- **E1. El patio va siempre al fondo.** No hay patio lateral, aunque el 04 diga `social_hacia: lateral`: en ese caso
  lo social va contra el lateral **y** toca el fondo. El retiro lateral sirve de circulación exterior para llegar al
  patio desde la vía.
- **E2.** En Z1 el esquema no se escribe en el 05 (solo herramienta y pruebas); en Z4 entra como campo aditivo
  `esquema`.
- **E3. Los baños no tienen que quedar sobre la cocina.** El esquema busca el apilado primero sobre mudroom,
  lavandería o medio baño; lo que pide `apilar` del 04 es preferencia que puntúa, no regla de descarte.
- **E4. Construir sobre el garaje es la última opción.** Las tipologías sin habitable encima del garaje van primero;
  la que lo cubre solo entra si ninguna otra pasa los descartes, y con viga declarada (R2).
- **E5 (revisión de los dibujos de Z1).** El piso alto primero envuelve el garaje por encima de la entrada; solo si
  al privado le falta > 15 %, cubre parte del garaje con viga (última opción de E4). Escalera junto a la entrada como
  tipología que compite por puntaje. Con `social_hacia: via`, lo social toca el patio y no tiene que tocar la vía.
  S5 «ni debajo» = última opción de E4. Pesos del puntaje: calibrar después.
- **Z2 hecho (2026-12-22).** Decisiones: cortafuego que abre hacia la casa (servicio); cocina–social vano ≤ 1,2 m o
  abierto si hay fusión en great room o planta abierta (dato del ancla de la cocina); puerta de servicio al retiro
  lateral opcional. Detalle en `doc/informe_z1.md`, sección Z2. Siguiente: Z3, empezando por `zona_privada`.

## Z3: decisiones aprobadas tras seis críticos (2026-12-22)

Críticos: arquitectura, circulaciones, mobiliario, carpintería, estructura y normativa (propuesta y respuestas
resumidas en esta sección).

- **Z3-1. p1 escalonada (`ala_fondo_escalonada`, cambio en Z1).** Al frente solo garaje y entrada; servicio detrás
  del garaje como tapón; privado al fondo detrás del servicio; lo social del otro lado, de la entrada hacia atrás; el
  patio entra junto al privado (entrante ≥ 4,5 m de ancho y ≥ 30 m²) y lo social tiene ≥ 3,6 m de borde al patio.
  0 m de muro entre garaje y dormitorio. Ventanas de dormitorios secundarios al fondo o al entrante, no al retiro
  lateral. El muro del escalón es línea de arriostramiento y la esquina entrante lleva poste lleno.
- **Z3-2. Pasillo privado de 1,07 m** (42 in), como dato.
- **Z3-3. Uno o dos lados según el fondo**, con umbral calculado de los lados mínimos + pasillo + muros; entre 6 y
  7,6 m compite también un vestíbulo. Pasillo ≤ 8 m, sin tramo muerto tras la última puerta; el candidato con
  circulación del ala sobre la meta se descarta.
- **Z3-4. Medidas mínimas (eje):** dorm 3,0 × 3,6; dorm principal 3,6 × 4,2; baño 1,5 × 2,4 libre; baño principal
  1,8 × 2,4; vestier 1,5 (barra a un lado); lavandería 1,6 × 2,4. Dormitorios con proporción ≤ 1:1,5. Datos solo de
  `zona_privada`; el catálogo no se toca.
- **Z3-5. Puertas:** abren hacia el recinto; enfrentadas, desfasadas; la del dormitorio junto al pie de la cama; baño
  compartido y blancos a ≤ 3 m de los dormitorios que sirven.
- **Z3-6. Suite** al extremo más lejos de la escalera; si así no cumple la fachada del 04, el candidato se descarta;
  con movilidad reducida o mayores en el brief, la suite va en el piso 1.
- **Z3-7. Lavandería alta** junto a los baños, sobre húmedos de abajo, nunca contra la cabecera de un dormitorio.
- **Z3-8. Estructura como puntaje:** un muro del pasillo alto sobre el eje interior de abajo (≤ 0,3 m); baños
  apilados (≥ 0,6 m² sobre un húmedo) con el inodoro a ≤ 1,8 m de la bajante.

Notas: el retiro lateral es la ruta de egreso a la vía (el cerco lleva portón). Las secciones de norma citadas de
memoria por los críticos quedan por cotejar.

## Z3: avance y decisiones del 2026-12-23

Decisiones del usuario:

- **Opción (a)**: Z1 dimensiona el ala privada con los mínimos de sus recintos (Z3-4) y no solo con el área del
  programa; el privado del piso alto no deja brazos más angostos que el dormitorio mínimo (3,0 m), salvo 3 m² (el
  paso junto a la escalera).
- **Casa escalonada rehecha** (reemplaza la de Z3-1): el garaje sale al frente y el escalón lo absorbe un antejardín
  delante de la entrada; el servicio va detrás del garaje, en su misma banda; lo social del otro lado y en L detrás
  del servicio (L sala–comedor–cocina, siempre planta abierta); el privado ocupa todo el fondo. Lo social sale al
  patio por el retiro lateral (E1), porque el fondo es del privado. Escalón: fondo mínimo 1,8 m (criterio).
- Se quita la regla de consumo de tokens.

Cómo quedó (rama `m5-rediseno`):

- `zona_privada.py`: pasillo de 1,07 m desde el acceso (hasta dos tramos), remate para la suite, bandas a los dos
  lados, puertas, descartes Z3-3/Z3-6 y puntaje Z3-5/7/8. Caché por geometría y franjas calculadas por bordes.
- Z3 en el bucle de Z1: por tipología se prueban anchos y filas de más del privado (`anchos_zona`,
  `filas_privado_extra`) y se toma el primero cuya zona se llena; la pasada sobre el garaje (E4) también corre si
  ningún esquema llena la zona.
- Z1: el reparto solo sube el objetivo del privado o de lo social cuando quedan cortos; el garaje y la escalera no
  crecen con los sobrantes; el faltante de área de un bloque y del privado alto penaliza (`faltante_bloque_pct`,
  `faltante_alto_pct`).
- Resultado en el ejemplo: 27 de 32 zonas privadas se llenan. Fallan p2-max v2 y v4 (el segundo dormitorio) y
  p1-max v2 a v4 (el privado de 12 × 7,2 m pasa la huella máxima de 209 m²). 9 de las 18 variantes p2 construyen
  sobre el garaje para que el ala alta quepa.
- Pendiente: afinar el sobrante del privado de la escalonada (sale de 78 a 91 m² para 60 de objetivo), los cinco
  casos que fallan, el rótulo de la parte en L de la cocina en el dibujo y la prueba de rendimiento (la suite tarda
  más por Z3).
