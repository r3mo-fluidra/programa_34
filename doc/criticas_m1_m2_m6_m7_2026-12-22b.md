# Críticas de m1, m2, m6 y m7: segunda vuelta (commit 58aea6d, 2026-12-22)

Tras las rondas 1 y 2. Notas en `doc/notas_criticos.yaml`. S = se arregla con código o datos sin decisión;
D = pide decisión del usuario (va a `doc/decisiones_pendientes.md`).

## Notas

| Módulo | Críticos (antes → ahora) | Promedio | Mínimo | Meta (≥ 8 y ≥ 7,5) |
|---|---|---|---|---|
| m1 | arquitectura 7,0 → 7,5 · código 7,8 → 8,0 | 7,75 | 7,5 | no (promedio) |
| m2 | normativa 8,2 → 8,3 · arquitectura 7,0 → 7,6 · código 7,6 → 7,8 | 7,9 | 7,6 | no (promedio) |
| m6 | normativa 7,2 → 7,8 · código 7,0 → 7,3 · circulaciones 6,8 → 7,4 · carpintería 7,0 → 7,6 | 7,53 | 7,3 | no |
| m7 | arquitectura 5,5 → 6,0 · normativa 7,0 → 7,5 · código 6,6 → 7,4 | 6,97 | 6,0 | no |

Todos subieron; ninguno llega. m1 y m2 están cerca (les falta promedio); m7 es el más lejano por arquitectura.

## Hallazgo grave confirmado (comprobado a mano)

**Baño compartido inaccesible en el ganador opt.** En `familia_tipo-p2-opt-v4-d1`, `bano_1` (piso 2) solo tiene la
puerta A6 hacia `closet_blancos_1`, y ese closet no tiene otra puerta (`06_aberturas.yaml`, bloque de la planta). El 05
ya lo marca (`bano_compartido_sin_circulacion: true`, `05_plantas.yaml:611`; también en otras 2 plantas), pero el
control de acceso del m6 no lo detecta y el m7 no lee el campo. Esa planta gana el grupo opt con 0,469. **S** en m6
(acceso: todo recinto alcanzable desde `principal` por el grafo de aberturas) y en m7 (falla dura
`bano_compartido_sin_acceso` / `conectividad`).

## m1_sitio

- **S** Frente de esquina = vía más larga (`sitio.py:166`); la norma municipal más común en California usa la más corta.
  Lote 15,24 × 30,48 en esquina: 118 m² edificables hoy contra 211 m² con la vía corta. Lo señalan arquitectura de m1
  y de m2 por separado. Ajustar las pruebas que fijan el comportamiento actual (`test_sitio.py:84-90`,
  `test_envolvente.py:252-258`).
- **S** Vías mal clasificadas por ángulo: tramos de un frente curvo o colineal y vía opuesta (lote pasante) quedan como
  `lateral_via` (`sitio.py:171-176`).
- **S** Vértice colineal en el lote rebaja el retiro de frente en el m2 (y = 4,83 en vez de 6,10): rechazar vértices
  colineales en `validar_entrada`.
- **S** `validar_sitio` (`comun/sitio.py:43-51`): ids de lado únicos, lados = anillo del lote, `lateral_via` solo en
  vías, coordenadas y áreas finitas; prueba `validar_sitio(analizar_sitio(x)) == []`.
- **S** Determinismo: fijar `shapely==2.2.0` (y declarar `numpy`); orden canónico de vértices de las zonas.
- **S** `validar_entrada` de 79 líneas: dividir y reutilizar `poligono_simple`.
- **D** Campo opcional `frente: L<n>` en la entrada (restricciones del tract, doble frente, empate de vías).
- **D** `accesos` se copian al 01 pero nadie los lee: publicar la fachada del acceso vehicular para el portón del m5.
- **D** Lado `vecino` orientado al frente (lote bandera): qué retiro aplica.

## m2_envolvente

- **S** Aviso R302.1 cuando un retiro lateral es < 5 ft (pendiente desde el pase anterior; hoy el lateral es 1,52 m
  justos). Constante en `comun/normativa.py`.
- **S** Aviso «edificable sin garaje posible»: `parqueaderos_min ≥ 2` y `ancho_util_m < 6,10`.
- **S** `validar_envolvente` se cae con `frente.borde_m` mal formado (`comun/envolvente.py:51`): validar el tipo
  primero. Afecta a m3–m7.
- **S** Números no finitos y `area_m2` sin contrastar con el polígono en la cadena 01 → 02.
- **S** Duplicados: `_normal_exterior` (m1 y m2) y `COS_FRENTE` / `COS_VIA` (m2 y m5) → `comun/sitio.py`.
- **S** Comentar `ancho_min_habitable_m: 4.0` como criterio, no norma.
- **D** Edición de la norma sin declarar (CRC 2022 en comentarios; el 2025 rige desde 2026-01-01): campo
  `norma_ref` en la normativa.
- **D** Retiro frontal distinto para garaje (20 ft) y habitable (15 ft).
- **D** Polígono del piso 2 y altura máxima o plano de luz (la v1 los excluye: se deja como riesgo).
- **D** `frente.vias_secundarias` en el 02 para lotes de esquina.

## m6_aberturas

- **S** Control de acceso: recinto alcanzable solo a través de un closet (ver hallazgo grave).
- **S** Recorridos que atraviesan muros (`recorridos.py:35-39`): Manhattan entre puertas de un mismo espacio. En 5
  plantas la circulación del piso 1 está en piezas que solo se tocan por una esquina (50 pares unidos sin camino real);
  peor caso `p1-min-v6` A9–A14, 4,6 m frente a 9,46 m. Grafo por bordes compartidos ≥ 0,6 m.
- **S** La circulación nunca cuenta como cruce (`recorridos.py:81`): medir tramo compartido visitas/servicio.
- **S** 3 cruces por falta de acceso directo (`max-v6`, `min-v2`, `p1-min-v3`): abrir un vano a la cocina cuando
  colinda con la circulación.
- **S** Cortafuego abre hacia el garaje en 11 de 17 plantas (`aberturas.py:282`): siempre hacia la casa.
- **S** `dos_hojas` en hojas de 0,61 m (25 aberturas) y puerta de baño–vestier de 0,71 m: `dos_hojas` solo con ≥ 1,0 m;
  toda puerta de baño ≥ 0,76.
- **S** Marco de 0,10 m contra esquina en puertas exteriores: `marco_exterior_m` ≥ 0,30.
- **S** Ventana abatible ancha contada como una hoja (egreso de V6 de 1,70 m): neto por hoja.
- **S** Barrido contra el mueble principal (WC, calentador), pendiente desde el pase anterior.
- **S** Luz y ventilación de cocina sin `cumplimiento`; corregir citas del extractor (R325.2.1, CALGreen 4.506.1).
- **S** Aviso de planta alta sobre garaje o dormitorio contra garaje (R302.6).
- **S** Entradas aceptadas sin aviso: errata en `recorridos.desde/hacia`, adyacencias a ids inexistentes, ids o pisos
  duplicados; `paso_m` sin tope (corrida sin fin con 1e-9).
- **S** `aberturas.py` de 592 líneas: separar `puertas.py` y `ventanas.py`; README con el contrato del 06 y un
  validador de salida común.
- **D** Recorrido `familia` no mide el criterio aprobado (dormitorios → cocina/estar): toca la decisión 12.
- **D** `movilidad_reducida` no llega al m6 (puertas ≥ 0,91 en la ruta accesible).
- **D** Herrajes de la cortafuego (autocierre y autotrabado, R302.5.1) como campo aditivo del 06.
- **D** Tabla R302.1(2) con rociadores (CRC R313) en vez de la (1).
- **D** Publicar la cavidad del bolsillo en el 06.
- **D** Recorrido de evacuación dormitorio → exterior.

## m7_evaluacion

- **S** Falla dura por baño compartido sin acceso y por recinto no alcanzable (ver hallazgo grave).
- **S** Escalera validada solo por ancho: largo mínimo (huella y contrahuella, descanso).
- **S** Ancho de pasillo no revisado (≥ 0,91 m, falla dura `pasillo`).
- **S** `lado_catalogo` blanda puede esconder un mínimo de norma (escalera): `dura_por_tipo`.
- **S** `negativas_adyacentes` y `bajo_lado_mobiliario` del 05 no se leen: fallas blandas.
- **S** Entradas que explotan con otra excepción (4 casos) o se aceptan (3); `generado` sin validar; `None` en
  circulación tomado como 0.
- **S** `severidad.blandas` sin registro de códigos: una errata vuelve dura una falla sin aviso.
- **S** Listas de tipos y tolerancias en el código → `pesos_evaluacion.yaml`; `evaluar` y `_fallas_planta` largas.
- **S** Test de puntaje exacto de una planta.
- **D** `eficiencia` y `circulacion` miden lo mismo (suman ≈ 100 con el sobrante): pasar el peso a `fachadas`
  (toca la decisión 10).
- **D** Circulación > 30 % como falla dura y `mejores[].alertas`: el grupo opt quedaría sin planta (diagnóstico
  «volver al 5»).
- **D** Descuento blando por tipo de recorrido (visitas 0,06, servicio 0,03, familia 0,02): amplía la decisión 13.
- **S/D** Accesibilidad: baño junto al dormitorio (S); puertas, giro y ducha (D).
- **S** Citas de norma con edición y `fuente: sin_verificar` hasta leerlas del texto oficial.

## Choques

- Vano a la cocina (circulaciones) contra pared para gabinetes (carpintería): manda circulación.
- Marco exterior: carpintería y estructura de acuerdo; el valor del panel lo confirma estructural.
- Definición de cruce: el m5 dice `cruces: 0` en `p1-min-v3` y el 06 encuentra uno; hay que unificarla.
- Fuera de estos módulos: 16 de 17 plantas con circulación > 20 % y circulaciones en piezas (m5, D-M5-14).
