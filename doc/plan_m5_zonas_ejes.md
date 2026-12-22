# Plan del m5 por zonas y ejes (2026-12-22)

Aprobado por el usuario el 2026-12-22. Reemplaza el orden R3 → R4 → R1 del rediseño y las capas de
`doc/estrategia_m5_2026-12-22.md` (esa estrategia queda como diagnóstico y fuentes). R2 (medida de vigas) se mantiene.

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
  (mudroom), social–patio, escalera–entrada o social en el piso bajo, escalera–privado en el alto.

**Reglas del esquema** (todas como dato en `distribucion.yaml`, sección nueva `esquema`):
1. Área del bloque = suma de las áreas del programa de esa zona y ese piso × (1 + holgura de la zona). Holguras de
   partida, a calibrar: privado 0,12 (pasillo del ala), social 0,05, servicio 0,08, entrada 0. El garaje sale del
   servicio con su área del programa.
2. **Ejes:**
   - siempre los muros exteriores;
   - longitudinales interiores de modo que ninguna crujía pase de `luz_max_m` (4,9 m; 6,6 m solo sobre el garaje,
     con vigueta en I);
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

**Cómo se genera:** se enumeran pocas tipologías, no una búsqueda al azar:
- garaje a la izquierda o a la derecha;
- social al fondo o al lateral (lo da el 04);
- franja privada arriba completa o escalonada;
- 1 o 2 ejes longitudinales interiores.

Cada tipología se dimensiona con las áreas y se ajusta a la grilla y a los ejes. El puntaje castiga:
- la diferencia de área de cada bloque;
- una crujía mayor que la luz;
- un muro alto sin eje debajo;
- una conexión que falta.

**Dibujo:** extender `herramientas/dibujar_plantas.py` (o un `dibujar_esquema.py`) para pintar bloques por zona,
ejes como líneas de trazo y punto, conexiones como marcas, antejardín y patio.

**Criterio para pasar a Z2:**
- el usuario mira los esquemas de las tres plantas testigo (p1-min-v4, p2-min-v3, p2-opt-v5) y los aprueba o
  corrige;
- todas las variantes del ejemplo tienen al menos un esquema sin conexión faltante;
- ninguna crujía pasa la luz.

### Z2. Accesos y conexiones

Posición concreta de cada acceso sobre su borde: puerta principal en la fachada a la vía, portón del garaje,
puerta al patio, llegada de la escalera y los pasos entre bloques (`conexiones` de Z1). Son los datos de entrada de
los módulos de zona.

### Z3. Módulos de zona (paso 6)

Un módulo por zona, con la misma interfaz:
- **recibe** su bloque (rectángulo o L), su programa (los espacios de esa zona y piso) y sus accesos;
- **devuelve** recintos, circulación interna y puertas, o un motivo de falla.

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
(`reglas.py`), las métricas (`metricas.py`, con R2) y el m6. Lo que hoy hace `busqueda.py` pasa a buscar entre
esquemas y variantes de cada zona.

### Z5. Aceptación y críticos

Criterios de R8 contra la base de `55aa3f5` (handoff): plantas ≥ 14 en la peor semilla, 0 caen en el 06, apoyo con
vigas ≥ 90 %, circulación ≤ 20 % en 1 y 2 pisos, `seg_m5` ≤ 10 s. Luego los 7 críticos del m5 con `/usage` antes
(R9). R5 (`factor_util` por pisos) y R6 (closets) siguen aparte.

## Decisiones abiertas (preguntar al usuario cuando toque)

1. Holguras de circulación por zona (0,12 / 0,05 / 0,08): ¿partir de esas?
2. Patio: ¿área mínima propia en el perfil (hoy 0 en el 02) o solo «el fondo del lote»?
3. Luz máxima: 4,9 m como regla y 6,6 m solo sobre el garaje (lo aprobado en R1/R2). ¿Se admiten columnas en lo
   social para partir una luz?
4. En 1 piso: ¿una sola ala privada o dos (split-bedroom, pedido por el crítico de arquitectura)?
