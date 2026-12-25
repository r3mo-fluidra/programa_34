# Handoff: plantas desde las referencias (m5, esquema) — actualizado 2026-12-24

Rama `m5-rediseno`. Nada está commiteado: todo lo de abajo son cambios en el árbol de trabajo.
Antecedentes: `doc/plan_referencias.md` (patrones G1–G16), `doc/e1_e2_referencias.md` (decisiones D1–D9 y rondas
E4–E6), `doc/handoff_m5_a_8.md`.

## Estado al 2026-12-24 y cómo continuar (leer primero)

Rama `m5-rediseno`, nada commiteado (el usuario no pidió commit). Plantas vigentes, cadena v1 de
`familia_tipo-p2` (`fondo_l_porche-der-10.8m-sobre_garaje`, mutación sin conflictos):
min 69,76 · opt 77,68 · max 50,75 (12,6 m), en `proyectos/ejemplo/planos/esquema_mutacion/`; alternativa del min sin
mudroom (68,94) con `--sin-mudroom`. Etapa 4 (paquete 1), suite V10 y apoyos A1–A5 hechos: ver sus secciones.

Hecho y aprobado (detalle en las secciones de abajo y en la memoria `m5-correcciones-min-decisiones`):
- piso 1: servicio S-A sin cruces, de largo justo (sobrante a la cocina), lockers y escobas, cuarto de máquinas en el
  garaje, despensa nicho, entrada en L abierta, U con medio baño debajo, retiro lateral como jardín;
- piso 2: suite invertida, dormitorios iguales, el dormitorio absorbe la punta del pasillo, blancos en nicho;
- suite: V1–V5 y V6–V9 (vestier por pasos, baño por nivel, blancos o bañera, puertas en el eje del pasillo).

Pendiente, en este orden (preguntar al usuario antes de cada uno; **responder solo lo que pregunta**, sin
análisis extra):
1. **Etapa 4**: hecha (paquete 1, B1 opción (a)); quedan los pendientes de 1c de su sección y los paquetes 2 y 3
   de la propuesta de los críticos (memoria `m5-plan-a-8-paquetes`), por aprobar.
2. **Etapa 3**: porches (delantero cubierto bajo el alto, fondo 1,8–2,4, ≥ 3,5 m²; trasero con techo propio,
   7 / 10–18 / ≤ 31 m²), con la norma de San Diego (RS-1-7; verificar cuánto avanza el porche sobre el retiro).
3. Cierre: pipeline, tests completos, plantas, handoff.
4. Recordar la propuesta de mobiliario (memoria `propuesta-mobiliario`) cuando se una el PR.

Tests: la última corrida sin `test_esquema.py` dio 828 pasan y 1 falla conocida (p2-opt-v5-d1 sin puerta al patio,
generador viejo). `test_esquema.py` **no se corrió** tras las rondas de servicio y suite: correrlo primero
(unos 7 min); se esperan las fallas conocidas `test_privado_alto_sin_inflar` y la bisagra del p2-opt-v4, y hay que
revisar las pruebas nuevas (`test_servicio_de_largo_justo_con_guardado`,
`test_cuarto_de_maquinas_en_el_rincon_del_garaje`, `test_alternativa_sin_mudroom`) y las de puertas/zonas del privado
con el vestier nuevo.


## Etapa 4, paquete 1 (2026-12-24, tras los seis críticos: notas en doc/notas_criticos.yaml)

Aprobado por el usuario (1a B1 opción (a), 1b, 1c, 1d) y dos decisiones sobre el max (vigas con poste; 12,6 con la
escalera que se corre). Datos en `distribucion.yaml` (`esquema`): `social_fondo_l_min_m: 2.4`, `muro_alto_descarte`,
`mutacion_areas_crecen`, `postes_en: [social]`, `max_crece_en_ancho`.
- 1a: con lo social en L, la franja social del fondo baja a 2,4 m (`_un_esquema`, `mins`); su lado mínimo propio en
  `reglas.forma(lado_de=...)`. El fondo de los dos pisos avanza 1,2 m (min: 15,97 → 14,77).
- 1b: muro alto sin apoyo más largo que la viga descarta (`_un_esquema`) y `huella_alta` ya no elige ese alto, salvo
  que se apoye en vigas ≤ 6,6 con postes en lo social (`ejes.postes`; `vigas_declaradas[].postes_m`; dibujo POSTE).
- 1c: el garaje (su columna) tiene su medida en `_repartir` (`_de_medida`): al ensanchar crece lo demás. El max prueba
  del ancho útil (21 celdas = 12,6) al del min y gana el más ancho válido; la escalera puede correrse solo por el
  ensanche sin conflicto.
- 1d: `Semilla.areas`; un bloque del opt o del max menor que en el min es conflicto de la mutación.
- Plantas: min 68,75 (izq; der 68,67), opt 72,09, max 68,52 a 12,6 (viga trasera de 12,6 con poste en x = 7,82),
  sin mudroom 67,9. Min: privado 69,1/55,9 (+24 %), principal 4,2 × 3,73, vestier 3,0 × 1,9 (36 %, aviso), baño
  lineal 3,0 × 1,83; comedor 4,2 × 2,4 tras la lavandería.
- Pendiente de 1c (decidir con el usuario): dorm_2 del max queda 3,0 × 3,6 (+ anexo), bajo 3,3; la sala propia
  junto a la entrada no cabe (entre garaje fijo 6,6 y escalera 2,4 quedan 3,6 m: la entrada sale 20,2/14,2); baño
  principal del max 4,8 × 4,03 sobre su tope (aviso). Los avisos aún dicen "lo corrige la etapa 4".
- B1 solo en casas de 2 pisos (en las de un piso cambiaba la tipología del p1-max-v2 y cruzaba su servicio).
- Tests: suite completa 869 pasan; nuevas `test_b1_muro_trasero_de_los_dos_pisos_alineado`,
  `test_muro_alto_sin_apoyo_descarta`, `test_max_crece_en_ancho_con_el_garaje_fijo`,
  `test_areas_crecen_de_min_a_opt_y_max` pasan; `test_privado_alto_sin_inflar` ya pasa. Siguen las 2 fallas previas:
  bisagra del vestier en p2-max-v1 sin mutar (puerta en el eje del pasillo, V6) y el m6 (p2-opt-v5-d1, motor viejo).

## Suite V10 y apoyos del alto A1–A5 (2026-12-24, aprobados)

- V10 (`zona_privada._suite_v6`, `suite.vestier_pasos_m: [1.6, 2.2]`, `vestier_columna: [0.25, 0.45]`): el baño fija su
  fondo mínimo por nivel; el vestier toma 2,2 (dos closets 0,6 + paso 1,0) o 1,6 (uno); si ni 1,6 deja el fondo del
  nivel, 1,6 y el baño baja de tipo con su lado mínimo. Sin tope de 7,5 m², sin blancos en el baño; reemplaza V3 y el
  tope +15 %. Aviso si el vestier queda fuera del 25–45 % de la columna.
- A1: todo el envolvente del alto sobre un muro del piso 1 (`tipologias.apoyo_envolvente`, descarte); los muros
  interiores del alto no cargan (`medido.muros_interiores_alto_sin_carga_m`). Se retiró la viga con poste.
- A2: el frente retranqueado sobre el garaje va sobre el dintel del garaje (`vigas_declaradas[].tipo: dintel_garaje`).
- A3 y machón (usuario, 2026-12-24): el tramo del envolvente del alto sin muro debajo y sobre lo social es una viga
  (`vigas_declaradas[].tipo: viga`, `apoyos_m`, `tramo_max_m` ≤ 6,6) apoyada en muros, en cruces de muros o en
  machones: un muro del piso 1 prolongado en su línea hasta la viga, ≤ 3,6 m, con la columna dentro
  (`medido.machones_p1`, `esquema.apoyos_alto.machon_max_m`). Ningún muro corta lo social. La parte de un piso detrás
  del alto ≥ 3,6 (`apoyos_alto.un_piso_fondo_min_m`). Max: viga en y = 15,37 de 1,22 a 13,82 sobre 1,22 / 7,82 /
  13,82 (tramos 6,6 y 6,0), machón x = 7,82 de 12,37 a 15,37 (3,0 m). Min: viga de 3,6 en x = 7,82 (11,17–14,77)
  sin muro nuevo. Se retiraron `muros_nuevos_p1` y `vano_muro_max_m`.
- A4 (a): `_ranura_en_muro` agranda la ranura hasta la línea de un muro del piso 1 que llega a su frente (min: ranura
  4,2 en x = 7,82–12,02); el borde va sobre la viga de 3,6, no sobre un muro.
- A5: ejes de luz con columnas a ≤ 4,8 (`medido.ejes_columnas`); hoy ninguna planta los necesita (luces ≤ 5,4).
- Plantas: min 69,76 (privado 67,0/55,9), opt 77,68 (11,4 m, estudio 23,0), max 50,75 (alto hasta 15,37, privado
  89,6/82,4, sala de un piso detrás de 12,6 × 3,6; loft 15,1/21,4 resta 26,4), sin mudroom 68,94. Suite: min vestier
  2,6 × 1,6 / baño 2,6 × 2,13; opt 3,0 × 2,2 / 3,0 × 2,73; max 4,1 × 1,6 / 4,1 × 2,73 (sin bañera).
- Pendientes por decidir: (1) loft del max corto (la ranura de 3,6 con 4,2 de fondo). Los antiguos (2) y (3) quedaron
  resueltos con el machón (sin muro que separe cocina y mudroom).
- Tests (suite completa tras el machón y el pipeline 01–07 regenerado: 871 pasan): fallan 3. Dos ya fallaban (bisagra del vestier
  en p2-max-v1 sin mutar; m6 p2-opt-v5-d1 del motor viejo). Una es nueva: `test_medio_bano_bajo_la_escalera...` en
  p2-opt-v3: con A1 su fondo_l deja el fondo del alto sobre lo social con 3,0 m de un piso (< 3,6) y gana
  fondo_escalera_atras, que sube la U desde lo social (la regla del usuario dice desde la entrada). Por decidir.

## Ronda 2026-12-23 (noche): piso alto con la U y la planta de referencia del usuario

Decisiones del usuario (tras el crítico arquitectónico, nota 6,5 a la lógica): solo U; R2-A (ranura de 3,6 m sobre la
escalera: techo en el min, estudio si el área lo pide, loft si el programa lo trae); R1-A (mínimos de G15: dorm
3,0 × 3,4, principal 3,5 × 4,0); R1-B (lavandería arriba como preferencia); corregir el m3 (escalera y capacidad).

| Cambio | Dónde |
|---|---|
| Solo la U: `formas_escalera` sin `recta`; `huella_alta` sin el paso de la recta; `_puntas_recta` → `_puntas_u` (arranca y llega por el lado corto del fondo, el que toca el privado alto) | `distribucion.yaml`, `tipologias.py`, `accesos.py` |
| La escalera del piso 1 se recorta a la U (`_escalera_justa`); la franja que sobra es el pie: a la entrada si tiene su lado mínimo, si no a lo social | `__init__.py` |
| Ranura (`zona_privada.ranura`: ancho 3,6, hall 1,2): `ranura_de` y la opción de tomarla o dejarla como techo en `huella_alta`; bloque `estudio` (sin programa) o `social` (el loft del max); en el min siempre techo; `medido.ranura` | `tipologias.py`, `__init__.py`, `modelos.py` |
| El fondo del alto en cualquier línea de grilla (lo que no cae sobre muro paga `muro_alto_m`) | `huella_alta` |
| Z3 en el bucle: entre los anchos que llenan su zona gana la mejor suma esquema + zona (antes, el primero) | `esquemas` |
| Generador nuevo `_dos_bandas` (compite con el de tramos): pasillo desde la llegada de la U a lo largo; frente dorm–baño–dorm; atrás principal en la esquina lejana, vestier y baño (en fila o en columna, E5); el pasillo termina en la última puerta, la punta la absorbe el recinto de una punta o es el closet de blancos (G14) | `zona_privada.py` |
| Puntaje de la zona: `pasillo_sobra_m` 4, `circulacion_alta_pct` 2 (sobre 16 %), `referencia` 6 por desvío (principal fuera del fondo o de la punta lejana, dormitorio sin la fachada de la vía) | `distribucion.yaml`, `_evaluar` |
| Mínimos G15 (`minimos_m` y `lado_min_m`/`largo_min_m` de dorm y principal) | `distribucion.yaml` |
| m3: escalera 8,64 m² por piso (catálogo); capacidad útil de un piso alto ≤ piso de abajo construido (útil + no útil × factor), con aviso si se pasa | `catalogo_espacios.yaml`, `m3_programa/motor.py` |
| Dibujo: techo rotulado, color del estudio, rótulo del bloque con zona al pie | `herramientas/dibujar_esquema.py` |

Resultado (cadena v1, `fondo_l_porche`, mutación sin conflictos): min 59,6 (techo), opt 65,8 (estudio 17,3 m²), max
18,1 (loft 21,6 m²). El alto sigue la referencia en los tres. Pendientes que se ven en los planos:
- el privado alto del min sale +36 % (77,8 de 57,2): el alto se alinea con el fondo del piso 1 y con el garaje; es el
  conflicto con el m3 que anticipó el crítico (R1-C, por reportar), no un bolsillo;
- el max pierde puntaje en el piso 1 (servicio y entrada cortos: la mutación fija el ancho del min) y por 10,8 m de
  muro alto sin apoyo sobre lo social;
- v2 (lavandería arriba): el alto funciona, pero gana `lateral` sin porche y el piso 1 se infla; con el porche el
  privado alto sale +43 %. No se tocó el orden del m4 (R1-B queda como comparación, por decidir).

## Correcciones de la planta mínima, etapa 1 (2026-12-23, noche)

Decisiones en la memoria `m5-correcciones-min-decisiones` (etapas 1–5). Hecho en la etapa 1 (piso 1):

- Lavandería siempre abajo (catálogo `planta: baja`, sin relaciones con dormitorios ni escalera, sin reubicación).
- Cortafuego al centro del muro del garaje (`accesos.cortafuego_centrado`); `esquema/zona_baja.py` parte el
  servicio en su jamba: mudroom (y despensa) del lado de la casa, lavandería (y cuarto de máquinas) hacia el retiro.
- Entrada en L: `pie_escalera_m` (1,2) pasa de lo social a la entrada la franja detrás de la U; el arranque es la
  mitad del pie del lado de la entrada (`accesos.mitades_pie`); cuenta como circulación de la entrada.
- Medio baño bajo la U (`bloque_de.medio_bano: escalera`, `bajo_escalera`): no suma área; aviso de altura libre
  (2,03 m solo en 0,72 m con cielo de 8 ft, CRC R305.1), decisión del usuario.
- Entrada y cocina sin muro (`accesos.entrada_abierta`).
- Tests: 862 pasan; fallan `test_privado_alto_sin_inflar` (etapa 4, B1), la bisagra del p2-opt-v4 (generador viejo)
  y `test_ejemplo_resumen` del m6: la p2-opt-v5-d1 (generador viejo, sale ahora que la lavandería está abajo) no
  tiene puerta al patio. Se quitó el caso p2-min-v2 de `test_circulacion_sin_puerta_...` (su planta fijada tenía la
  lavandería arriba) y M4-14 acepta el p2-max sin reubicación si queda descartada con su motivo.

## Ronda 2026-12-24: piso alto, servicio sin cruces, entrada abierta, retiro lateral

- Piso alto (`zona_privada._dos_bandas`): suite invertida (respaldo: la de antes, si el 04 pide fachada lateral),
  dormitorios del frente iguales (`_iguales`), puertas junto al baño (`cerca`), pasillo hasta la última puerta y la
  punta como anexo del dormitorio (recintos con `anexo`), sin modo `fondo`; blancos en nicho del dormitorio junto a
  la escalera.
- Servicio S-A (`accesos.cortafuego_lado_casa`, `zona_baja.llenar_servicio`); despensa como nicho a la cocina
  (`bloque_de.despensa: social`, `zona_baja.nicho_despensa`).
- Dibujo: entrada en L sin muro, U con tramos/descanso/corte/flecha y baranda; retiro lateral rayado si no hay
  salida lateral (`medido.circulacion_exterior`).
- Tests: 862 pasan; los mismos 3 de antes fallan (privado inflado → etapa 4; bisagra p2-opt-v4 del generador viejo;
  p2-opt-v5-d1 del generador viejo sin puerta al patio).

## Ronda servicio 2026-12-24 (reglas S1–S8 de ocho referencias nuevas)

Reglas sacadas de las plantas del usuario (40×50, 46×52, Bristol-1853, Scottsdale-1889, México, 12 m y dos más):
S1 cortafuego en la esquina del lado de la casa; S2 mudroom = paso (1,0–1,1) + guardado (0,4–0,6) en el muro de
enfrente; S3 lavandería sin salida, ≥ 3 m², mejor al muro exterior; S4 húmedos agrupados; S5 la franja detrás del
garaje no es toda servicio; S6 la despensa es de la cocina; S7 sin cuarto de máquinas (en el garaje); S8 en las
casas mínimas el garaje entra al vestíbulo.

Aprobadas e implementadas:
- M4-a: `esquema.servicio.justo` corta la franja al largo de mudroom + lavandería del lado exterior (tolerancia
  0,10 m a la grilla); el sobrante pasa a lo social (`medido.servicio_sobrante_a_social_m`, no cuenta como pieza de
  forma). Solo franjas (largo ≥ 2 × fondo). En el max no sobra.
- M5: `bloque_de.cuarto_maquinas: garaje` y `en_garaje` (sin área): rincón del fondo junto a la lavandería, elevado
  18 in (CPC 507.13). Zona `(1, "garaje")` parcial.
- M2: lockers (0,5) y closet de escobas (0,6) contra el muro del garaje entre la cortafuego y la lavandería
  (`medido.guardado` de la zona del servicio; en el dibujo LOCK / ESC). La lavandería cede primero hasta su lado
  mínimo cuando falta largo.
- M6: `ConfigEsquema.sin_mudroom` (herramienta: `--sin-mudroom`, PNG `...-e1-sin_mudroom.png`): cortafuego garaje →
  vestíbulo, lockers en el vestíbulo, lavandería con puerta a la cocina; sin el borde S1 de 2,7 m. No está en el m4.

Plantas: min 58,65, opt 71,98, max 52,36 (sube porque el cuarto de máquinas sale del servicio); sin mudroom 56,7.

## Suite principal 2026-12-24 (V1–V5)

- V1 `zona_privada.minimos_m.vestier: [1.5, 2.4]`; V2 catálogo vestier 4,0/5,5/7,5 (eran 3,0/4,5/7,0, supuesto);
  V3/V5 `zona_privada.suite` (tope del principal +15 %, vestier 20–35 % del principal) y `puntaje.suite: 0.5`;
  `_partir_columna` da el sobrante de la columna primero al vestier (hasta la proporción media) y luego al baño.
- Min: principal 3,6 × 4,93 (17,8), vestier 3,6 × 1,5 (5,4, 30 %, barra en una pared), baño 3,6 × 3,43 (12,4:
  grande hasta B1). Opt 27 %, max 28 %.
- Pipeline rehecho: el 05 (generador viejo) baja de 15 a 12 plantas; tests de m3, m6 y m7 actualizados. No se
  corrió test_esquema.py tras este cambio.

## Vestier y baño principal 2026-12-24 (V6–V9, tras el crítico arquitectónico)

- `zona_privada.suite`: `vestier_pasos_m [1.5, 1.9, 2.1, 2.2]` (barra 0,60 + pasillo 0,90–1,00), `vestier_max_m2
  7.5` (+0,1 de tolerancia), `bano_fondo_m` por nivel (min 1,6–1,7 lineal; opt 2,4–2,5 dos bandas con cubículo;
  max 2,8–3,0 con bañera), `bano_tope_pct 15`, `blancos_fondo_m 0.6`; `minimos_m.bano_principal [1.6, 2.4]`.
- `_suite_v6` (en `_partir_columna`): el baño fija su fondo, el vestier toma el mayor paso que cabe, el sobrante va
  al baño hasta su tope, luego blancos (min, opt) o bañera (max), luego aviso. V3 > 35 % pasa a aviso (solo resta
  bajo el 20 %). `medido.suite` (tipo de baño, cubículo), `medido.guardado` (barras, estantes, blancos),
  `medido.avisos`.
- Puertas: dormitorio → vestier centrada en el pasillo del vestier (`_puerta_en_pasillo`); vestier → baño en la
  punta lejana (`suite_lejos_x`).
- Resultado: min vestier 3,6 × 2,10 (7,6 m²), baño 3,6 × 2,83 con blancos (≈ 8,5 m² útiles), dos avisos hasta la
  etapa 4; opt vestier 6,9 m² (35 %), baño 8,6 m²; max vestier 6,6 m², baño con bañera 11,8 m².

## Comandos

```sh
# pipeline (la fecha fija hace falta para los tests que comparan bytes)
for m in m1_sitio m2_envolvente m3_programa m4_variantes m5_distribucion m6_aberturas m7_evaluacion; do
  .venv/bin/python -m programa_34.$m proyectos/ejemplo --generado 2026-12-22T00:00:00Z; done
# plantas del esquema (min, luego opt y max crecen sobre él)
.venv/bin/python herramientas/dibujar_esquema.py proyectos/ejemplo proyectos/ejemplo/planos/esquema_mutacion \
  --n 1 --mutar familia_tipo-p2-min-v1 familia_tipo-p2-opt-v1 familia_tipo-p2-max-v1
# tests (unos 8 min en total; test_esquema.py solo, unos 7 min)
.venv/bin/python -m pytest tests -q
```

## Histórico (ronda del 2026-12-23, superado por lo de arriba)

### Qué pidió el usuario en esa ronda y cómo quedó

| Pedido | Estado | Dónde |
|---|---|---|
| Volver a la escalera en U (la recta entre dos pisos no tiene sentido) | hecho en datos: `formas: [u, recta]`; `proporcion_franja` sin escalera ni entrada | `distribucion.yaml` |
| Closet de blancos empotrado | hecho: clase `empotrado`, nicho de 0,6 m de fondo contra el pasillo, sin puerta | `zona_privada.py` (`EMPOTRADOS`, `_nicho`) |
| Estudio si sobra espacio | **no hecho**: es un cambio de programa (catálogo o brief), necesita aprobación | — |
| Baño compartido entre los dos dormitorios | regla hecha (orden de banda dorm–baño–dorm, preferencia de banda, castigo `bano_entre` 8) pero **en el p2 actual no se cumple** (`bano_fuera_de_dormitorios: 1`) | `_repartir`, `_evaluar` |
| Baño y vestier principal atrás | regla hecha (`suite_atras`: suite entera en la banda de la fachada del 04, o principal en el remate y vestier y baño en la banda de atrás) pero **no cabe en la huella actual** | `_repartir` |
| Ninguna puerta abate sobre otra | hecho: barrido de cada hoja contra el vano y el barrido de las demás (holgura 0,15 m); prueba la otra punta; las del pasillo primero; castigo `puertas_chocan` 20; marca `por_choque` | `_barrido`, `_choca` |
| Antejardín con la norma de San Diego | hecho: `datos/normativa/san_diego_rs_1_7.yaml` (SDMC tabla 131-04D: frente 15 ft, fondo 13 ft, lateral 4 ft, lateral a vía 5 ft; FAR 0,6 de la 131-04J; ocupación 45 % sigue como supuesto); el lote del ejemplo la usa | `insumos/lote.yaml` |
| Escalonar la puerta principal (porche) | tipología `fondo_l_porche` (porche `entrante` junto al garaje, como G2): **abajo funciona** (entrada 5,5 m², escalera 8,6 m²), **arriba la zona privada no se llena** | `tipologias.py` |

Regla nueva en la huella alta: el piso alto no vuela sobre el porche ni sobre otro vacío del piso 1
(`huella_alta`, `vuela`).

### Diagnóstico (lo que hay que resolver primero en el chat nuevo)

1. **Gana `fondo_banda`, que es justo lo que el usuario rechazó.** Con el lote de San Diego (edificable 12,8 × 21,95 m; antes 12,2 × 19,81) y la U,
   es la única tipología cuya zona privada alta se llena. Pero su columna `EG` ocupa todo el fondo del garaje +
   servicio (7,8 m): escalera 18,7 m² contra 8,6 y entrada en franja de 1,6 × 7,8. Puntajes: min 26,9, opt 45,8,
   max 30,1 (antes 89,5 con la recta).
2. **Las tipologías buenas abajo fallan arriba.** `fondo_l` (76,9), `fondo_l_porche` (76,4) y `lateral` (77,5) fallan
   en Z3 con "la suite no cabe" o "dorm_2 no cabe en ninguna banda". La U deja la llegada al piso alto en una punta
   corta. El pasillo nace como un tramo corto y las bandas salen de 7,3 m de fondo, o con piezas de 0,6 y 1,8 m.
   Hace falta un llenado del privado alto que parta del hall de llegada de la U (G9). El pasillo tiene que correr a lo
   largo de la casa, con dos bandas de 3,0–3,6 m.
3. **Suite atrás y baño entre dormitorios no caben en 9,6 × 7,8 m con remate de 3,6 m.** La banda de atrás deja 6,0 m:
   baño principal 1,8 + vestier 1,5 + dormitorio 3,0 = 6,3 m. Para cumplir, el pasillo tiene que seguir más allá del
   remate, para que el cuarto del frente bajo el remate tenga puerta. Entonces queda: frente dorm–baño–dorm, atrás
   baño principal–vestier–principal, y blancos o estudio en el resto.
4. **El min sigue holgado** (social +28 %, entrada +178 % en `fondo_banda`).

### Siguiente paso propuesto (por aprobar)

1. Llenado del privado alto desde el hall de la U. Pasillo a lo largo, prolongado hasta la fachada lateral si hace
   falta, y bandas de fondo fijo. Probarlo sobre `fondo_l_porche` y `fondo_l`.
2. Con eso, volver a correr el p2 y ver si gana `fondo_l_porche` (puerta escalonada y escalera de 8,6 m²).
3. Proponer al usuario el estudio, como pieza de programa con área sobrante (G6).
4. Recordar al usuario la propuesta de mobiliario (memoria `propuesta-mobiliario`).

### Tests

- Nuevos en `test_esquema.py`: `test_escalera_en_u_en_el_esquema` (reemplaza a la de la recta),
  `test_closet_blancos_empotrado_sin_puerta` y `test_ninguna_hoja_abate_sobre_otra_puerta`. El test de solapes
  admite empotrados sin puerta, y el de bisagras salta las puertas `por_choque`.
- Los fijados al lote genérico (m1, m2, m3 capacidad, m4 candidatos 730 → 756, m7 mejores y plantas p2-max) se
  pasaron al lote de San Diego, con el comentario `# lote de San Diego (2026-12-23)`.
- `test_m5_1_cada_programa_tiene_al_menos_una_planta[familia_tipo-p2-min]` falla: el motor viejo (`generador.py`)
  no encuentra planta para el p2-min. El edificable creció de 12,2 × 19,81 a 12,8 × 21,95 m y la construida se pasa del
  tope (falla `construida` en 206–238 de 300 intentos; v4 y v6 por `reparto`). Es una regresión real, no se tocó el test.

- `test_bisagras_de_z3_en_una_esquina_del_recinto` falla en el p2-max: el pasillo toca el muro del principal a
  2,3 m de su esquina, así que ninguna punta del vano es esquina del recinto. Se resuelve con el llenado nuevo (punto 1).

Estado final: suite sin test_esquema, 829 pasan y 1 falla (m5_1 p2-min). test_esquema: 43 pasan y 1 falla
(bisagras).

### Archivos tocados en esta ronda

`programa_34/m5_distribucion/esquema/zona_privada.py`, `tipologias.py`, `accesos.py`, `__init__.py`, `modelos.py`,
`reglas.py`; `programa_34/m5_distribucion/generador.py`; `datos/perfiles/california/distribucion.yaml`,
`catalogo_espacios.yaml`; `datos/normativa/san_diego_rs_1_7.yaml` (nuevo); `proyectos/ejemplo/insumos/lote.yaml` y
salidas 01–07; `herramientas/dibujar_esquema.py`; tests.
