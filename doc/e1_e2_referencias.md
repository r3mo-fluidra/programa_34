# E1 y E2 del plan de referencias (2026-12-23)

Plan: `doc/plan_referencias.md`. E1 con cinco críticos (arquitectónico, circulaciones, estructural, mobiliario,
código). E2: el usuario pidió seguir con todas las etapas; las decisiones de abajo las tomó Claude con la
recomendación de los críticos y quedan **revisables** por el usuario. Lo marcado «pendiente» no entra en esta ronda.

## E1: matriz regla → estado

| Regla | Estado | Dónde | Evidencia |
|---|---|---|---|
| G1 bandas con ancho por uso | parcial | `esquema/tipologias.py` reparto proporcional al área | ningún dato fija anchos de banda; la grilla de 0,6 sí los permite |
| G2 garaje al frente | parcial | tipologías; `garaje.area_m2` [18, 20, 24] por plaza | el garaje crece 36 → 40 → 48 m² entre niveles (no es invariante) y es chico (refs 41–45 m²) |
| G3 servicio detrás del garaje | aplicada | tipologías `("y", ["garaje", "servicio"])` | el medio baño va al bloque entrada |
| G4 social atrás | parcial | `alternativas.yaml` implantación `via: 0.5`; `ala_fondo_escalonada` | alguna variante sale con lo social hacia la vía |
| G5 entrada absorbida en el min | conflicto | `entrada` núcleo [2,5, 4, 6]; S11 | en p2-min la entrada da 9,0 m² contra 5,0 |
| G6 pieza flexible | parcial | `flex_piso_1`; estudio/huéspedes solo con teletrabajo/visitas | con este brief nunca aparece |
| G7 escalera recta contra muro | conflicto | `escalera.formas: [u]` | las referencias usan recta; la U es rara |
| G8 alto sobre el garaje | **conflicto** | `puntaje.sobre_garaje: 30`; primera pasada sin garaje (`__init__.py`) | 6 de 8 referencias lo hacen |
| G9 loft/hall sobre la escalera | parcial | `loft` prioridad 3 y `max_por_grupo.estar: 2` | el loft nunca entra |
| G10 alto ≈ 95–110 % | conflicto | m3 solo sube lo privado (alto 48–59 % del bajo); m4 tope alto ≤ bajo | el esquema rellena el alto y el privado se infla (+70–75 %) |
| G11 húmedos apilados | parcial | `apilar_sobre: [mudroom, lavanderia, medio_bano]` | faltan los baños de abajo |
| G12 circulación | **conflicto** | meta 16–20 %; la holgura cuenta como circulación | p2-opt marca 38,5 %, del que 64 m² son holgura |
| G13 mudroom–cocina | aplicada | relación directa, borde 2,7 m | — |
| G14 closets como colchón | ausente | — | — |
| G15 medidas | casi todo coincide | catálogo y `minimos_m` | vestier real 1,7–1,8 × 2,9; sala y loft algo chicos |
| G16 orden de crecimiento | conflicto | núcleo de 17 tipos; umbral opt 5, max 1 | opt y max solo agregan la sala; p1-opt = p1-max |
| Mutación | ausente | m3, m4 y m5 resuelven cada nivel por separado | p2 min/opt/max salen con tipología y ancho distintos |

## E2: decisiones de esta ronda

| # | Decisión | Antes → ahora | Regla |
|---|---|---|---|
| D1 | Habitable sobre el garaje deja de ser última opción: una sola pasada, sin penalización (la viga declarada sigue) | `sobre_garaje` 30 → 0; revisa E4 y E5 | G8 |
| D2 | La holgura deja de contar como circulación; meta por número de pisos | 16–20 % → 1 piso 6–12 %, 2 pisos 10–16 % | G12 |
| D3 | Más húmedos de abajo para apilar | `apilar_sobre` + bano, bano_principal | G11 |
| D4 | Luz con piso encima | `luz_max_m` 4,9 → 5,5 (vigueta en I, criterio) | G1, G10 |
| D5 | Garaje invariante entre niveles y de tamaño real | por plaza [18, 20, 24] → [20,5, 20,5, 20,5] | G2, mutación |
| D6 | Escalera invariante (ya lo es: 5,5 m² por piso en todos los niveles) | sin cambio | mutación |
| D7 | Orden de crecimiento: despensa fuera del núcleo; loft entra en 2 pisos | despensa núcleo → prioridad 8; loft prioridad 3 → 6, área [10, 16, 22], lado 3,0; sala prioridad 5 → 4; `umbral_prioridad` opt 5 → 7, max 1 → 3; `max_por_grupo.estar` 2 → 3 | G9, G16 |
| D8 | Mutación en el esquema: el min fija tipología, espejo, garaje, escalera y servicio; opt y max crecen sobre él | nuevo (`Semilla`) | mutación |
| D9 | Emparejamiento min/opt/max por la v1 (programa base sin cambios) | nuevo, en la herramienta | mutación |

El vestier sigue en el núcleo: sin él la suite pierde la cadena dormitorio → vestier → baño (D-M5-23) y el baño
principal quedaría sin vínculo.

## Pendientes para el usuario (no entran en esta ronda)

- Escalera recta contra muro (necesita dibujar descansos y zona libre en los dos extremos).
- Entrada absorbida en la sala en el min (G5) y vestíbulo propio solo en casas grandes.
- Vacío / doble altura sobre vestíbulo o sala (G10).
- Pieza flexible por área, sin depender del brief (G6).
- Herencia de variantes en m4 (que las v2–v6 del opt/max desciendan de las del min).
- Anchos de banda por uso como dato (G1), medio baño en el servicio (G3), meta `alto_sobre_bajo_pct` 95–110 (G10),
  closets como colchón (G14), reglas estructurales a)–f) sobre el garaje (portón con dintel declarado, muros altos
  sobre su perímetro, R302.6).
- Medidas: vestier [4,5, 6, 8] con mínimo 1,7 × 2,6; sala [16, 22, 30] lado 3,6; baño principal mínimo 2,1 × 2,6.

## E4–E6: resultado de esta ronda

Aplicado: D1–D5, D7 (datos), D2 y D8 (código del esquema), D9 (`herramientas/dibujar_esquema.py --mutar`). Pipeline
00 → 07 del ejemplo regenerado con `--generado 2026-12-22T00:00:00Z`. Plantas: `proyectos/ejemplo/planos/esquema_mutacion/`.

| Caso | Tipología | Puntaje | Circulación | Mutación |
|---|---|---|---|---|
| p2-min | fondo_l, garaje a la derecha, 10,8 m, alto sobre el garaje | 44,7 | 12,1 % | semilla |
| p2-opt | la misma, 10,8 m | 52,9 | 12,1 % | sin conflictos |
| p2-max | la misma, 11,4 m | 66,2 | 9,4 % | la escalera se corre al ensanchar |
| p1-min | ala_fondo_escalonada, 10,8 m | 44,9 | 5,3 % | semilla |
| p1-opt | la misma | 53,2 | 4,9 % | sin conflictos |
| p1-max | la misma | 52,6 | 4,7 % | sin conflictos |

Conflictos que quedan:
1. **Privado alto inflado (+80–92 %).** Con 75,6 m² (+27 %) la huella alcanza para el programa, pero el llenado de la
   zona privada (Z3, pasillo con remate y bandas) no ubica la suite y el bucle de Z3 agrega filas hasta 114 m². Es el
   mismo límite que pausó Z3; lo resuelve G9 (hall/loft central, dormitorios en bandas de 3,0–3,6 sin pasillo
   partiendo la banda) o un llenado por bandas.
2. **G10:** el m3 solo sube lo privado; el min no llega a un alto de 95 %.
3. **El min es la semilla y sale holgado** (social +57 %): la profundidad la fijan los mínimos de la columna del
   garaje (garaje + servicio + lado de lo social).
4. **Tests:** 52 tests fijados a los números e ids del ejemplo anterior fallan (m3, m4, m6, m7, meta). El de meta
   `test_m3_8_almacenaje_y_mudroom_en_el_nucleo` choca con D7 (despensa fuera del núcleo): hay que decidir si se
   revisa M3-8. Los del esquema (24) pasan; el de E4 se reemplazó por D1 y se agregó el de la mutación.

## E5: privado alto (2026-12-23)

El usuario aprobó D7 (despensa fuera del núcleo; M3-8 queda revisada) y pidió atacar el privado alto. La causa era el
llenado de Z3, no la huella:

- **Bandas extendidas** (`zona_privada._extender_banda`): la banda de cada tramo seguía solo lo que medía el pasillo y
  el área sobre la escalera quedaba de sobrante. Ahora se alarga con su mismo fondo más allá de las puntas del pasillo
  (como en las referencias: dormitorio sobre la escalera); el recinto de la punta abre al pasillo por lo que toca y,
  si no alcanza la puerta, el candidato falla y gana otro. Se apaga con `zona_privada.banda_extendida: false`.
- **Suite en fila** (`_suite_fila`): además de la suite a lo ancho del remate (`_suite_lado`), baño y vestier en fila
  a un costado del pasillo, ambos abriendo al principal, que va de la llegada del pasillo a la fachada opuesta. Gana el
  arreglo que deja al principal en la fachada que pide el 04.

| Caso | Puntaje antes → ahora | Privado alto real/objetivo | Mutación |
|---|---|---|---|
| p2-min | 44,7 → 68,2 | 75,6 / 59,6 (+27 %) | semilla |
| p2-opt | 52,9 → 72,7 | 75,6 / 70,0 (+8 %) | sin conflictos |
| p2-max | 66,2 → 91,7 | 99,4 / 85,7 (+16 %) | ancho 12,0: la escalera se corre |
| p1-min/opt/max | 44,9 / 53,2 / 52,6 → 49,5 / 57,0 / 56,3 | — | sin conflictos |

Queda: el min sigue holgado (social +57 %, privado +27 %), y el max ensancha y mueve la escalera.

Tests: los 52 fijados al ejemplo anterior quedaron actualizados a los números de E2-D7 (comentario `# E2-D7` en cada
valor cambiado; M3-8 reescrito para la despensa opcional, también en doc/meta_v1.md). Nuevo
`test_privado_alto_sin_inflar`. Corrida completa: 854 pasan, 1 xfail. El ejemplo ya no ejercita programas casi
iguales (`equivalencia_util_pct`): esa regla queda cubierta por casos armados en los tests.

## E6: pedidos del usuario del 2026-12-23 (puertas, suite, planta abierta, min holgado)

- **Puertas contra el muro.** Las batientes del esquema (Z2: principal, cortafuego, flex, ala del piso 1) van a una
  punta del borde con la bisagra del lado de la esquina (`Acceso.bisagra`); las de Z3 también (`puertas[].bisagra`).
  El dibujo traza la hoja abierta contra el muro. El m6 ya lo hacía (`bisagra` en aberturas.py).
- **Suite en cadena dormitorio → vestier → baño.** El vestier abre al principal y el baño al vestier (al principal
  solo si no hay vestier); en el remate, en la fila y en las bandas los satélites van en ese orden.
- **Cocina y social en planta abierta** por defecto (`esquema.accesos.cocina_abierta: true`; `false` vuelve a la
  decisión 2 de Z2). El dibujo marca con puntos el límite cocina–social, sin muro.
- **Hall de llegada de la escalera (G9).** En la huella alta, la pieza delante de cada punta de la escalera (su ancho
  × `brazo_min_m`) no cuenta como brazo angosto (era la intención de `brazo_tolerancia_m2`).
- **Min holgado: diagnóstico, sin cambio de reglas.** Con la escalera en U el ancho mínimo es garaje 6,6 + entrada 1,8
  + escalera 2,4 = 10,8 m, y la columna de la escalera (3,6 m) es menos profunda que garaje + servicio (7,8 m): ese
  hueco (4,2 × 4,2) lo toma la cocina y lo social sale +57 %. Ensayos (sin dejar en el código):
  - Escalera recta (`formas: [recta]`, G7): `fondo_banda` 10,2 m, social 36,7/36,1, planta baja 116 m² (hoy 123),
    pero el hueco pasa a la escalera y al vestíbulo; puntaje 51 (hoy 68).
  - Franja R10 (escalera y servicio en la columna junto al garaje, entrada como vestíbulo-pasillo): planta baja
    109 m², pero el alto queda corto (47 m²) o, con un brazo de 1,8 m sobre la entrada (contra la opción (a)), 12,0 m
    de ancho y privado +44 %.
  Los dos caminos necesitan una decisión del usuario (escalera recta, brazo angosto arriba o vigas sobre lo social).
