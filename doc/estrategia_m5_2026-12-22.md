# Estrategia para rehacer cómo el m5 define las plantas (2026-12-22)

Propuesta para discutir. No cambia nada de lo aprobado (R1–R9) hasta que el usuario decida.

## 1. Por qué los errores solo se ven en el dibujo

Las plantas de hoy (p1-min-v4, p2-min-v3, p2-opt-v5, dibujadas el 2026-12-22) muestran errores que ninguna métrica
señala con nombre y lugar: pasillos que siguen después de la última puerta, bandas grises al fondo, la visita que
llega a la sala por el pasillo de los dormitorios, el garaje que llega a la cocina cruzando el pasillo. Las causas
están en cómo se construye la planta.

1. **La circulación es un residuo, no un diseño.** El m5 pone un pasillo recto de la vía al fondo
   (`generador._pasillo`), empaca los recintos en dos franjas y lo que no se llena queda como circulación: final de
   franja, filas parciales, bordes de la franja social. Nada decide para qué sirve cada metro de circulación.
2. **Nadie conoce la posición de las puertas mientras se arma la planta.**
   - El m5 supone que la puerta de un recinto puede ir en cualquier celda donde toca la circulación
     (`recorridos.py`), así que un recorrido siempre parece corto.
   - El m6, después, pone cada puerta en la primera posición libre desde la esquina del muro
     (`aberturas._candidatos`): no mira por dónde llega la gente ni dónde queda el mueble.
   - Por eso la circulación no tiene en cuenta la ubicación de las puertas, como señaló el usuario. El pasillo
     se dimensiona sin saber de qué puerta a qué puerta va.
3. **Los accesos de la casa no ordenan la planta.** Entrada, portón del garaje, puerta al patio y llegada de la
   escalera son consecuencias del empaque (el recinto que quedó en la fila de la vía) y no puntos fijos desde los
   que se organiza el resto.
4. **Las métricas son promedios.** `circulacion_pct`, `apoyo_carga_pct` o `directas` dicen cuánto, no dónde. Un
   crítico, o el usuario, tiene que mirar el dibujo para encontrar el defecto, y un arreglo que mejora el promedio
   puede empeorar otra parte de la planta sin que se note.
5. **Todo se decide a la vez.** Un combo (ancho, pasillo, escalera, franja social, recorte) fija la estructura, la
   zonificación y la circulación al mismo tiempo. Cuando algo falla, no se sabe en qué decisión estuvo el error.

## 2. Lo que dice la investigación

- **Circulación como árbol que toca cada puerta.** Shiksha, Anand, Shekhawat y Agrawal (2025) generan primero una
  *circulación de cobertura*, un corredor que llega a cada recinto, y luego la minimizan. Distinguen lo público
  (se puede atravesar) de lo privado (solo se entra desde lo público o desde un corredor). Es el modelo de
  «el great room reparte» de R3, formalizado.
- **El corredor como camino mínimo entre las puertas que lo necesitan.** Lopes et al. (2010) trazan con A* el
  camino más corto que visita los recintos sin acceso y lo convierten en corredor; luego corren los recintos.
  Mirahmadi y Shami (2012) parten el espacio con treemaps, arman el grafo de conexiones y ponen corredor solo donde
  dos recintos no se pueden comunicar directamente.
- **La puerta principal es una entrada del problema.** En Graph2Plan y en GFLAN (2025), la posición de la puerta de
  entrada se fija antes de generar, y cambiarla cambia toda la planta.
- **Profundidad desde afuera (space syntax).** El grafo de acceso justificado ordena los recintos por cuántas
  puertas hay desde la calle: entrada, lo social, lo privado. Es la «gradiente de intimidad»: sirve como regla de
  generación y como medida.
- **Medir con recorridos reales.** HouseBench (2026) mide la circulación moviendo un disco del ancho de una persona
  por los muros y las puertas reales. GFLAN marca como mala una ruta más larga que 1,5 × la distancia recta e invalida
  pasar por un dormitorio para llegar a lo común. Un repaso de 2025 (arXiv 2504.09694) cuenta los errores de puertas
  como métrica propia.

Conclusión: los métodos que funcionan fijan primero los accesos, generan la circulación como caminos entre puertas
y miden con esos caminos. El m5 hace lo contrario: dibuja primero el pasillo y deja las puertas para el final.

## 3. La estrategia: cuatro cambios

### A. Ver es medir: un catálogo de defectos con detector

Cada error que hoy se ve en el dibujo pasa a ser un **defecto con nombre, lugar y detector**. El detector devuelve
la lista de defectos de una planta con su rectángulo, para pintarlo en el dibujo y contarlo en el arnés.

Primera lista, sacada de las tres plantas dibujadas y de los críticos:

| defecto | cómo se detecta |
|---|---|
| circulación muerta | celdas de circulación que no están en ningún camino entre dos puertas |
| cola de pasillo | tramo de pasillo después de la última puerta que sirve |
| banda residual | rectángulo de circulación sin ninguna puerta en su borde |
| visita por lo privado | el camino entrada → sala pasa frente a la puerta de un dormitorio o un baño privado |
| servicio largo | garaje → cocina > 1,5 × la distancia recta, o cruza el pasillo de las visitas |
| recinto atravesado | camino que entra por la puerta de un recinto que no es origen ni destino |
| puerta en mal lugar | barrido contra el muro del mueble principal (cama, cocina) o a menos del marco de la esquina |
| muro alto sin apoyo | tramo de `carga_sin_apoyo` de R2, con su motivo |
| húmedo suelto | húmedo alto sin húmedo debajo a ≤ 1,5 m de muro húmedo |
| closet por la punta | ya existe (`closets_por_la_punta`) |

Con esto:
- el dibujo muestra las puertas reales, los caminos de visitas, servicio y familia, y cada defecto marcado;
- el arnés suma los defectos por tipo; ningún cambio se acepta si un tipo empeora;
- se eligen **plantas testigo**, como las tres de hoy, con sus defectos anotados por el usuario. Son pruebas de
  regresión: el detector tiene que encontrar lo que el usuario vio.

### B. Las puertas se deciden en el m5

- La lógica de ubicar puertas pasa del m6 a `comun/`, para que la use el m5.
- El m5 decide la posición de cada puerta como parte de la planta. No toma la primera libre desde la esquina:
  elige la más cercana al camino de llegada, con el barrido libre y sin tapar el muro del mueble.
- El 05 publica `puertas` por piso: muro, posición, ancho y lado de apertura. Es un cambio aditivo del contrato.
- El m6 respeta las puertas del 05, verifica los barridos y sigue a cargo de las exteriores y de las ventanas.
- Los recorridos del m5 se miden de puerta a puerta, igual que en el m6. Deja de haber dos medidas que no coinciden.

### C. Accesos primero, circulación como caminos entre puertas

1. **Accesos fijos antes de empacar:**
   - la puerta principal, en la fachada a la vía y en el lugar que da el 01/02 (acceso desde la calle);
   - el portón del garaje;
   - la puerta de servicio o al patio;
   - la llegada de la escalera en cada piso.
2. **Zonas por profundidad desde la entrada:**
   - nivel 1: entrada y vestíbulo;
   - nivel 2: lo social (el great room reparte);
   - nivel 3: el ala privada, con un solo acceso.
   - El servicio sale del garaje y no cruza el nivel 2.
3. **Recintos dentro de cada zona**, con el empaque de hoy, que sirve bien dentro de un bloque.
4. **Puertas de cada vínculo** (punto B).
5. **Circulación = la unión de los caminos mínimos entre puertas**, con el ancho mínimo (pasillo 1,2 m, paso por
   un recinto 0,9 m). Lo que queda fuera de un camino no es circulación: pasa al recinto vecino, a guardado (D1),
   o sale de la huella si está en el borde.

Así la circulación tiene un propósito medible, y `circulacion_pct` baja porque no hay residuo, no por un ajuste
del empaque.

### D. Generar por capas, con control en cada capa

| capa | qué decide | control al salir |
|---|---|---|
| 1. esqueleto | huella y líneas de muro de carga comunes a los pisos (R4 y R1) | luces ≤ 4,9 m, una viga por piso (R2) |
| 2. accesos | entrada, portón, escalera, patio | en la fachada correcta; escalera sobre la misma línea en los dos pisos |
| 3. zonas | bloques público, servicio y privado por profundidad (R3) | gradiente de intimidad; servicio sin cruzar lo público |
| 4. recintos | empaque dentro de cada bloque | áreas, lados por mobiliario, húmedos apilados |
| 5. puertas | posición, ancho y barrido de cada vínculo | barridos, mueble, egreso |
| 6. circulación | caminos entre puertas | una pieza, sin circulación muerta, recorridos sin cruce |
| 7. evaluación | detectores y puntaje | catálogo de defectos |

Cada capa falla con su propio motivo, que va a `fallas` y al arnés. Así se sabe en qué decisión está el error.
La búsqueda de hoy sigue: prueba combinaciones de las capas 1–3 y, para cada una, construye las capas 4–6.

## 4. Orden de trabajo propuesto

Incremental, sin reescribir de golpe. Cada etapa con commit, suite en verde, arnés y dibujo de las plantas testigo.

| etapa | qué | cambia plantas | criterio para seguir |
|---|---|---|---|
| E0 | **Ver:** dibujo con puertas del 06, caminos y defectos; detectores de la tabla A; plantas testigo anotadas por el usuario | no | los detectores encuentran lo que el usuario marcó en las testigo |
| E1 | **Puertas en el m5:** mover la ubicación a `comun/`; el m5 la corre sobre las plantas válidas y publica `puertas`; el m6 las respeta | no (solo agrega `puertas`) | 0 caen en el 06; el 06 da los mismos recorridos que el m5 |
| E2 | **Puertas bien puestas:** elegir la posición cerca del camino de llegada y lejos del mueble | puertas sí, recintos no | defectos de puerta → 0 en las testigo |
| E3 | **Circulación desde las puertas:** recortar la circulación muerta y las colas, y pasar lo que sobra a recinto, guardado o vacío | sí | circulación 2 pisos ≤ 20 %, 1 piso ≤ 20 %; cobertura ≥ 14 |
| E4 | **Accesos y zonas por profundidad** (incluye R3) | sí | visitas sin pasar por lo privado; servicio directo |
| E5 | **Esqueleto estructural** (R4 + R1, con la medida R2 ya hecha) | sí | apoyo con vigas ≥ 90 %; arriostramiento ≤ 7,6 m |
| E6 | Críticos del m5 (R9), con `/usage` antes | — | promedio ≥ 8 y ≥ 7,5 por crítico |

Cómo encaja con lo aprobado:
- R2 ya está hecho y queda como detector.
- R3 pasa a E4 y R4 + R1 a E5. R5 y R6 siguen aparte. R7 y R8 (tope de tiempo, banderas, aceptación por paquete) se
  mantienen.
- El cambio de fondo es el orden: **primero ver y poner las puertas (E0–E2), después cambiar la forma (E3–E5)**. Así
  cada paso de forma se juzga con defectos localizados y con puertas reales, no con promedios.

## 5. Decisiones para el usuario

1. **Adelantar la posición de las puertas al m5** (E1). Cambia la decisión (c), que la difería a la etapa 4: el 05
   publica `puertas` y el m6 las respeta. Es aditivo.
2. **Redefinir circulación** como «caminos entre puertas, con su ancho». Lo que no está en un camino deja de contarse
   como circulación y se resuelve (recinto, guardado o vacío).
3. **Reordenar el rediseño:** E0–E2 antes de R3. R3, R4 y R1 siguen aprobados, pero se hacen sobre la nueva base.
4. **Plantas testigo:** el usuario marca sobre las tres de hoy (o las que elija) los defectos que ve. Es la
   referencia de los detectores.
5. **Accesos desde el sitio:** confirmar que la puerta principal se toma del lado de la vía del 01 y que su posición
   a lo largo de la fachada la elige el m5 (no la fija el usuario).

## Fuentes

- Shiksha, Anand, Shekhawat y Agrawal, «Automated generation of circulations within a floorplan», AI EDAM, 2025:
  https://www.cambridge.org/core/product/17830B95C3A0B8120CE87C6F8610AA66
- Lopes, Tutenel, Smelik, de Kraker y Bidarra, «A constrained growth method for procedural floor plan generation»,
  GAME-ON 2010: https://graphics.tudelft.nl/~rafa/myPapers/bidarra.GAMEON10.pdf
- Mirahmadi y Shami, «A novel algorithm for real-time procedural generation of building floor plans», 2012: https://arxiv.org/abs/1211.5842v1
- Graph2Plan (Hu et al., 2020): https://arxiv.org/pdf/2004.13204
- GFLAN: Generative Functional Layouts (2025): https://arxiv.org/pdf/2512.16275
- HouseBench (2026): https://arxiv.org/pdf/2612.01873
- Computer-Aided Layout Generation for Building Design: A Review (2025): https://arxiv.org/html/2504.09694v1
- Justified plan graph y profundidad: https://link.springer.com/content/pdf/10.1007/s00004-011-0075-3.pdf
- Merrell, Schkufza y Koltun, «Computer-generated residential building layouts», SIGGRAPH Asia 2010:
  https://www.cs.princeton.edu/courses/archive/spring11/cos598A/pdfs/Merrell10a.pdf
