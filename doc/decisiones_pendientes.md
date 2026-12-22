# Decisiones pendientes para el usuario

Las anota la corrida diaria cuando algo toca el catálogo congelado, borra o renombra un campo de un contrato, o es
una preferencia del usuario. Cada una con recomendación. Ninguna se aplica hasta que el usuario la apruebe.

## De las críticas de m3 y m4 (2026-12-09; detalle en `doc/criticas_m3_m4_2026-12-09.md`)
1. `cuenta_como: dormitorio` en dorm, dorm_principal, dorm_huespedes y estudio (catálogo). Recomiendo sí.
2. Con `movilidad_reducida = 1` en 2 pisos, un baño completo por piso con dormitorios (catálogo). Recomiendo sí.
3. `bano_compartido` y `ala_privada` publicados por el 04 (contrato `variantes`, aditivo). Recomiendo sí.
4. Tope `max_opcionales_completa` ≤ 14 en `catalogo@4`. Recomiendo sí.
5. Citas del catálogo a CRC 2025 (comentarios del catálogo). Recomiendo sí.
6. Familia sin pasar por nodos de servicio; lavandería con relaciones a ≤ 1 zona fuera de servicio (alternativas). Recomiendo evaluarlo tras el D7.
7. Suite en planta baja usable para envejecer en casa (baño ≥ 6,7 m², lado ≥ 1,6). Recomiendo dejarlo para un segundo arquetipo.

## De los módulos 1, 2, 6 y 7 (2026-12-22)
8. **Factores medidos** (ronda 1, 2026-12-22): el m7 ya no usa las plantas con circulación > 20 %. En el ejemplo
   queda una sola (2 pisos: muros 11,3 %, circulación 18,3 %; propuesta 9,06 / 13,26). Las otras 16 tienen 20,5 a
   34,2 % de circulación (advertencia en el 07). Recomiendo **no aplicarla**: una planta no alcanza; primero bajar la
   circulación en el m5 (D-M5-14).
9. ~~Closet de blancos sin acceso en `p2-opt-v6-d1`~~: resuelto en la ronda 1 sin tocar el m5 (puertas de closet
   según su frente y garaje con una sola cortafuego liberan muro). Sigue valiendo como regla preventiva para el m5:
   un satélite con un muro de comunicación >= su puerta.
10. **Supuestos nuevos en datos** para revisar: `ancho_min_habitable_m: 4.0` y `arboles.margen_raiz_m: 1.0`
    (normativa sintética); medidas de puertas y ventanas y `luz` por tipo (`aberturas.yaml`); pesos del puntaje
    (`pesos_evaluacion.yaml`). Recomiendo dejarlos como están hasta tener referencias. Ronda 1 sumó (criterio,
    fuente supuesto): `vidrio_fraccion` 0,85, `manija_m` 0,15, `bolsillo_m` 0,05, corrediza de vidrio de 1,83 al
    patio, closets con puerta del 50 % del frente hasta 1,83, garaje con anfitriones mudroom/lavandería; en m7
    `ajuste_area` (0,10, exceso 25 %), compacidad y ventilación cruzada a 0,05, circulación 30 % / alerta 20 %.

## Ronda 2 de las críticas de m0–m7 (2026-12-22; necesitan tu decisión, detalle en `doc/criticas_m0_m7_2026-12-22.md`)
11. ~~`frente` en el 02~~: hecho (`230b3ae`). El m5 avisa si el frente no mira a y mínima; que el m5 gire la
    planta según el frente queda para cuando haya un lote así.
12. ~~`recorridos` en el 06~~: hecho (`cb40418`). Los tipos `hacia` y `evitar` de cada recorrido son criterio
    (`aberturas.yaml`): revisarlos.
13. ~~Severidad dura/blanda en el m7~~: hecho (`82553f4`). Blandas: `lado_catalogo` y `cruce_recorrido`, 0,03 cada
    una. Revisar si alguna otra debe ser blanda.
14. ~~`lateral_via`~~: hecho (`230b3ae`), retiro 3,05 m (10 ft) supuesto en la normativa sintética.
15. `teletrabajo: 1` en el arquetipo `familia_tipo` (cambia el 00 y todo lo que sigue). **Pendiente**: recomiendo
    evaluarlo; no se aplicó.
16. ~~`bisagra`, `montaje` y `ventilacion_mecanica` en el 06~~: hecho (`8739019`).

## Segunda vuelta de críticos de m1, m2, m6 y m7 (2026-12-22; detalle en `doc/criticas_m1_m2_m6_m7_2026-12-22b.md`)
17. **Circulación > 30 % como falla dura** en el m7, y `mejores[].alertas` cuando el ganador pasa del 20 % de
    circulación o del 10 % de exceso. En el ejemplo, el grupo opt se quedaría sin planta (diagnóstico «volver al 5»).
18. **`eficiencia` y `circulacion` miden lo mismo** (suman ≈ 100 con el sobrante): pasar el peso de `eficiencia`
    a una métrica `fachadas` (`medido.fachadas_cumplidas_pct`). Toca la decisión 10.
19. **Descuento blando por tipo de recorrido** (visitas 0,06, servicio 0,03, familia 0,02). Amplía la 13.
20. **`movilidad_reducida` en el m6**: puertas de ≥ 0,91 m en la ruta accesible (entrada → dormitorio y baño del
    piso 1, cocina, sala). Cambia la entrada del m6.
21. **Herrajes de la cortafuego** (autocierre y autotrabado, CRC R302.5.1) como campo aditivo del 06.
22. **Tabla R302.1(2)** (casas con rociadores, CRC R313) en vez de la (1): sin tope de aberturas desde 3 ft.
23. **Recorrido `familia`**: medir dormitorios → cocina/estar (el criterio aprobado) además de garaje →
    dormitorios. Toca la 12.
24. **`frente: L<n>` opcional en la entrada del m1** (restricciones del tract, doble frente, empate de vías); y
    varios lados `frente` en el 01 para un frente curvo (cambia la regla «exactamente un frente» de `sitio@1`).
25. **Retiro frontal distinto para el garaje (20 ft) y lo habitable (15 ft)**, y `frente.vias_secundarias` en el 02.
26. **Edición de la norma declarada** (`norma_ref: {codigo: CRC, edicion: 2025}`) en la normativa.
27. **Publicar la cavidad del bolsillo** en el 06 y el **recorrido de evacuación** dormitorio → exterior.

## Aprobadas el 2026-12-22 tras pasar las recomendaciones por cinco críticos (ronda 4)
Detalle del pase en `doc/criticas_m0_m1_m2_m6_m7_2026-12-22c.md` y en la bitácora. El usuario aprobó el paquete
revisado y sus cuatro puntos abiertos según la recomendación.
- **Luz libre en el m7**: mínimos de norma (7 ft, escalera, pasillo) sobre el lado menos el espesor del muro
  interior (dato opcional). Medido: no cae ninguna planta.
- **`paso_min_m` 0,914** solo entre piezas que son pasillo; 0,60 en circulación abierta (criterio).
- **17**: tope `circulacion_max_pct` 40 **provisional** (volver a 30 cuando la mediana del ejemplo sea ≤ 22 %),
  `mejores[].alertas` desde el 20 %, falla dura desde el 45 %.
- **18**: el 0,15 de `eficiencia` se reparte: +0,05 circulación, 0,05 `fachadas` (opcional), +0,05 relaciones.
- **19**: falla dura al cruzar un dormitorio o baño **ajeno** (no el propio de origen ni su suite); mudroom y
  planta abierta no descuentan; descuento por tipo de recorrido (visitas 0,06, servicio 0,03, familia 0,02) con
  tope total 0,10.
- **23**: recorrido familia dormitorios → cocina/estar, sin evitar sala ni comedor (planta abierta). La 6 se
  reformula: la familia sí puede pasar por el mudroom.
- **Jack-and-Jill**: aceptado; falla blanda solo si en ese piso un estudio, loft o dormitorio de huéspedes no llega
  a un baño completo sin cruzar un dormitorio.
- **27**: recorrido de evacuación dormitorio → puerta exterior (sin garaje) en la ronda 4, como falla blanda; la
  cavidad del bolsillo, prioridad media.
- **20 + R328.1.3**: `paso_libre_m` por puerta en el 06 (aditivo; `ancho_m` sigue siendo la hoja); un dormitorio y
  un baño del nivel de entrada (o del siguiente) con ≥ 0,813 libres (hoja 0,91). Aplicar tras confirmar el texto
  oficial. Nivel `movilidad_reducida` (hoja ≥ 0,914, criterio) después: exige que el m6 lea el 00.
- **21**: herrajes de la cortafuego (autocierre, autotrabado, batiente obligatoria).
- **22**: tabla R302.1(2) citando R309.2; rociadores como dato.
- **24**: `frente: L<n>` opcional en la entrada del m1; frente curvo por agrupación y aviso en el m2.
- **25a + 26**: `retiros_m.fondo_via` (lote pasante) y `norma_ref` en una sola edición de la normativa.
- **Abatibles**: fracción de paso por operación y hoja de egreso ≥ 0,65 m (supuesto).
- **Numeración CRC 2025**: auditar citas R310/R311 (→ R318/R319) tras confirmar en el texto oficial.
- A la sesión del m5: 25b (15/20 ft), garaje de 2 autos (6,6 × 6,6, a luz libre). A la de m3/m4: catálogo 1–5
  (1: el estudio cuenta como dormitorio solo para norma; 2: baño completo por piso con dormitorios, siempre).
- Siguen pospuestas: 15, 28 (solo aviso), triángulo de visibilidad, 8 y 10 igual.

## Aprobadas el 2026-12-22 para m4 y m5 (plan `doc/plan_m4_m5_2026-12-22.md` y sus críticas)
- **S sin preguntar:** circulación de una sola pieza por piso (sin puente por recintos); un satélite `una_abertura`
  nunca es de paso; baño de dormitorio como regla dura en el m5; cruces del m5 con las listas `evitar` del m6;
  sin pasillo doble; arnés con 3 semillas y el m6; principal con lado ≥ 3,6 m como regla dura; recorte de la planta
  alta alineado con muros de abajo; criterio compartido en `comun/acceso.py`.
- **M1** Planta baja sin pasillo (vestíbulo → great room) como modelo a probar; se acepta solo si la circulación
  queda en una pieza y visitas da 0 cruces.
- **M2** La cola del pasillo sale de la huella como vacío (muesca, como la casa en L).
- **M3** Planta alta sobre el garaje: proporción entre pisos ≥ 0,8 cuando hay garaje.
- **M4** No cambiar ahora la circulación prevista del m4; actualizar `factores.yaml` con lo medido tras la fase B.
- **M5** El 04 publica `bano_compartido` y `ala_privada` (aditivo; decisión 3).
- **M6** Metas: circulación mediana ≤ 20 % y máx. ≤ 24 % (2 pisos), ≤ 16 % (1 piso); directas críticas al 100 %
  (cocina–comedor, garaje–mudroom, entrada–escalera, principal–vestier) y el resto ≥ 60 %; apoyo 100 % en
  exteriores y pasillo con una viga declarada por piso; ≥ 90 % de las variantes publicadas con planta.
