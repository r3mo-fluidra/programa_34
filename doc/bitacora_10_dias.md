# Bitácora del plan de 10 días

Una entrada por corrida (la escribe la tarea diaria en la nube; ver `doc/plan_10_dias.md` §5).
Formato: fecha y día del plan, hecho (commits), tabla antes/después, pendiente para mañana, decisiones para el usuario.

## 2026-12-09 (día 0, local, con el usuario)
- Verificador de la meta, presupuesto y regla de no usar créditos; línea base en `doc/verificaciones.yaml`.
- Críticos de m3 (normativa 7,0; código 7,5) y m4 (circulaciones 6,0; normativa 6,5): `doc/criticas_m3_m4_2026-12-09.md`.
- Plan aprobado (`doc/plan_10_dias.md`).
- **m0 v1** (`a899370`): núcleo, caso de uso y CLI; reproduce los briefs del 00 actual. 492 pruebas pasan.
- **Pendiente para el D1:** pruebas de m0 en `tests/m0_brief/` (lista en `doc/handoff_siguiente.md`); luego m1.
- Tarea diaria en la nube creada y **cancelada** el mismo día (desactivada): el plan se sigue en sesiones con el usuario.

## 2026-12-21 (fuera del calendario, local, con el usuario)
- **Pruebas de m0** en `tests/m0_brief/test_brief.py` (37): vacío = 00 actual y valida con `validar_brief`; parcial,
  miembros inferidos, usuario > inferido; modos dado/catálogo; desconocidos y contradicciones como advertencia;
  entradas, esquema y arquetipos inválidos; caso de uso sin I/O; CLI = memoria y código 2; m3 sobre la salida de m0
  da el mismo 03 salvo `meta.entradas.brief`. Suite: 529 pasan.
- **m1 v1** (`programa_34/m1_sitio/`, CLI `python -m programa_34.m1_sitio proyectos/ejemplo`): entrada
  `insumos/lote.yaml` (`entrada_sitio@1`), normativa sintética `datos/normativa/california_generico.yaml`
  (`normativa@1`, decisión 2), salida `01_sitio.yaml` (`sitio@1`). Valida el polígono con shapely; área, frente, fondo,
  ancho mínimo; lados L1..Ln con `tipo` (via/vecino/patio) y `posicion` (frente/fondo/lateral, para los retiros del m2);
  árboles conservados (copa + margen de raíz) y servidumbres → zonas `no_construible` recortadas al lote; accesos y
  servicios verificados. Sin pendiente ni orientación (decisión 3, sin `norte_deg`). shapely en `pyproject.toml`.
  42 pruebas en `tests/m1_sitio/`; suite: 571 pasan. El lote del ejemplo da 464,5 m² y un lado `via`.
- **m2 v1** (`programa_34/m2_envolvente/`, 2026-12-22): retiros por `posicion` del lado (franja a distancia del lado,
  con shapely), resta de zonas `no_construible`, `costo_extra` recortadas, huella e IC, mismo polígono por piso,
  `ancho_util_m` (exacto en rectángulos; raster de 0,05 m en otros), `edificable: false` con motivo (sin área o
  ancho < `ancho_min_habitable_m`, nuevo en la normativa: 4,0 m supuesto); `advertencias` aditivo. Verifica que la
  normativa sea la que leyó el m1 (hash). Sobre el ejemplo reproduce todos los valores del 02 actual y m3 da el
  mismo 03. 28 pruebas en `tests/m2_envolvente/`; suite: 599 pasan.
- **Ejemplo regenerado una sola vez** (m0 → m5, `generado` 2026-12-22): 03, 04 y 05 con el cuerpo idéntico; solo cambian
  `meta.generado` y `meta.entradas`. Dry run 0 → 5 sin errores (m5 en ~6 s). Dos pruebas de m5 ajustadas (editaban el
  02 como texto; `GENERADO` del conftest). Suite: 599 pasan.
- **m6 v1** (`programa_34/m6_aberturas/`, 2026-12-22): lee 05 + 02 (vigencia y autos) + 01 (lados del lote) y
  `datos/perfiles/california/aberturas.yaml` (`datos_aberturas@1`, nuevo); escribe `06_aberturas.yaml`
  (`aberturas@1`). Muros compartidos desde los rectángulos; exterior = sin vecino del mismo piso (vacíos incluidos);
  una abertura por par comunicado del 05 (vínculo entre recintos, `hacia_circulacion` por tipo); satélites con una
  sola abertura (anfitrión, garaje al final, si no la circulación); puertas a >= marco de las esquinas, barridos
  dentro del recinto y sin choques, corrediza de bolsillo si la batiente choca; cortafuego garaje–casa (R302.5.1);
  principal y portón a la vía, puerta al patio; ventanas por R303.1 (8 % / 4 %), egreso R310 en dormitorios,
  R302.1 cerca del lindero. Ejemplo: 16 de 17 plantas sin fallas; la otra es del 05 (closet de blancos que solo
  toca el baño por su lado de 0,6 m). 32 pruebas; suite: 631 pasan.
- **m7 v1** (`programa_34/m7_evaluacion/`, 2026-12-22): lee 06, 05, 04, 03, 02, 00, `pesos_evaluacion.yaml`
  (`pesos_evaluacion@1`, nuevo) y `factores.yaml`; escribe `07_evaluacion.yaml` (`evaluacion@1`). Vigencia en
  cadena (06 ← 05 y 02, 05 ← 04, 04 ← 03, 03 ← 00). Filtro duro: fallas del 06, huella, IC (garaje según
  `reglas_computo`), retiros, lado del catálogo y R304, escalera (R311.7) y accesibilidad si el brief la pide.
  Puntaje 0–1 con 7 métricas y pesos; ranking por brief y nivel; `mejores`; `factores_medidos` y
  `factores_propuestos` (con `recalibrar`, sin escribir `datos/`); `diagnostico` por grupo (volver al 5, o al 4 si
  el 05 no dio plantas). Ejemplo: pasan 16 de 17; mejores min p1-min-v3 (0,574), opt p2-opt-v3 (0,501),
  max p2-max-v3 (0,628). 30 pruebas.
- **Dry run 0 → 7** desde `insumos/` en una copia limpia: las 8 salidas iguales byte a byte a las del repo
  (`tests/test_pipeline.py`, marcada `lento`). Suite: 662 pasan. **Pipeline completo con contratos.**
- **Siguiente:** subir notas (pase de críticos por módulo, `verificador-meta`), con `/usage` antes.
- **Pase de críticos (2026-12-22, commit `de8ce90`)**: m0 7,75, m1 7,4, m2 7,6, m6 7,0, m7 6,4; ninguno llega a la
  meta. Resumen en `doc/criticas_m0_m7_2026-12-22.md` y notas en `doc/notas_criticos.yaml`.
- **Ronda 1 (2026-12-22): lo que no pedía decisión.** Tres commits, cada uno con la suite completa en verde:
  - **A** (`c5093fc`): validadores comunes en `comun/` (`normativa.py`, `sitio.py`, `plantas.py`, `factores.py`;
    `recalibrar.py` movido desde m3, que deja un reexporte; `r2`; `revisar_vigencia`). m0, m1, m2, m6 y m7 los usan;
    m2 ya no importa de m1 ni m6 de m2. m1: una zona por pieza del recorte (antes la envolvente convexa). m7:
    estructura del 06, factores, envolvente e integridad 05 → 04 → 03 → 00; `advertencias` siempre.
    `tests/test_entradas_malformadas.py`: 25 casos del fuzz; el fuzz ya no da ninguna excepción fuera de
    `ErrorValidacion`.
  - **B** (`f664f46`): m6 con vidrio 0,85, egreso 0,465 m² y 1,11 m, tope del 25 % de R302.1 por muro restando lo
    ya abierto, garaje nunca a un dormitorio, bolsillo de la corrediza, lado de la manija, closets con puerta del 50 %
    del frente, garaje con una sola cortafuego (mudroom o lavandería primero), portón centrado, corrediza de vidrio
    al patio (cuenta como luz) y, si no hay recinto social al fondo, puerta de servicio o desde la circulación.
    Ejemplo: 17 de 17 plantas sin fallas y todas con puerta al patio.
  - **C** (`9fbce19`): m7 con `ajuste_area` (castiga la construida de más), compacidad y ventilación cruzada a 0,05,
    circulación 30 % y alerta 20 % (advertencia y fuera de los factores), cocina fuera de los habitables, pisos_max
    y huella como proyección de todos los pisos. m1: `frente_m` es solo el lado frente. Mejores: min p1-min-v3
    (0,514), opt p2-opt-v4 (0,469; antes v3 con +22,9 % de construida), max p2-max-v5 (0,639).
  - 00–05 del ejemplo sin cambios; 06 y 07 regenerados. Suite: 698 pasan. Dry run 0 → 7 byte a byte.
- **Ronda 2 (2026-12-22): decisiones 11, 12, 13, 14 y 16** (las recomendadas con «sí»; la 15 queda pendiente).
  - `230b3ae`: `frente` en el 02 (lado, normal hacia la calle, borde del polígono edificable) y aviso del m5 si no
    mira a y mínima; `lateral_via` en m1 (la otra vía de una esquina) con retiro propio (3,05 m) en la normativa.
  - `8739019`: en el 06, `bisagra` y `montaje` por abertura y `ventilacion_mecanica` por planta (campana en cocinas,
    extractor en baños; Title 24 parte 6, 150.0(o)).
  - `cb40418`: `recorridos` en el 06 (grafo de aberturas, visitas / servicio / familia, `cruza`); 3 plantas con un
    cruce en el ejemplo.
  - `82553f4`: severidad dura/blanda en el m7; `lado_catalogo` y `cruce_recorrido` son blandas (−0,03 c/u).
  - Ejemplo: 01–05 solo cambian `meta` (normativa y 02 nuevos); 06 y 07 regenerados. Suite: 707 pasan.
- **Siguiente:** decidir la 15 (`teletrabajo`) y, con `/usage`, volver a pasar los críticos de m1, m2, m6 y m7.

## 2026-12-22 (tarde, local, con el usuario): segunda vuelta de críticos y ronda 3
- Segunda vuelta de m1, m2, m6 y m7 sobre `58aea6d` (`fdc3890`): m1 7,75 · m2 7,9 · m6 7,53 · m7 6,97; ninguno
  llega. Verificación en `86de2fe`. Decisiones nuevas 17–27 en `doc/decisiones_pendientes.md`.
- Ronda 3 (solo S, sin decisión):
  - `cd37e72` m6: recintos alcanzables desde la entrada (`sin_acceso`) y baño para cada dormitorio (`sin_bano`).
  - `8048d3d` m1/m2: frente de esquina en la calle más corta, lote pasante, avisos R302.1 y de garaje,
    validadores del 01 y el 02 más estrictos, shapely 2.2.0 fijo.
  - `5a768ad` m6: cortafuego hacia la casa, closets (dos hojas ≥ 1 m, si no plegable), puertas de baño ≥ 0,76,
    marco exterior 0,30, egreso por hoja, avisos R302.6, validación.
  - `7d478ac` m6: recorridos caminando por dentro de la circulación; `sin_recorrido` en 3 plantas cuya
    circulación está en piezas que solo se tocan por una esquina.
  - `e5f22ff` m7: largo de escalera, ancho de pasillo, blandas `negativa_adyacente` y `bajo_mobiliario`,
    registro de códigos, validación de lo que lee.
  - Ejemplo: pasan 12 de 17 (antes 17); ganadores min/opt/max: p1-min-v3, p2-opt-v5 (antes v4), p2-max-v5.
    Suite: 745 pasan.
- **Siguiente:** pase de críticos de m0, m1, m2, m6 y m7 (con `/usage`); después, sesiones de m5 (circulación en
  piezas y > 20 %, baños) y m4, que es donde está lo que falta para la meta.

## 2026-12-22 (noche, local, con el usuario): tercera vuelta de críticos y ronda 4
- Tercera vuelta sobre `8b709d0` (`10782f6`). Notas: m0 7,85 · m1 8,03 · m2 8,27 · m6 7,83 · m7 7,5. **m1 y m2
  cumplen la meta.** Las recomendaciones pasaron por cinco críticos y el usuario aprobó las cuatro que quedaban
  (`cc98a30`): Jack-and-Jill según arquitectura, evacuación como falla blanda, puerta R328 de 0,91 y tope de
  circulación 40 % provisional (alerta 20, dura 45).
- Ronda 4, un commit por paso, con la suite en verde:
  - `29b095d` mínimos de norma a luz libre (m7); paso de pasillo 0,914; portales que acortan (m6).
  - `863e5bc` m7: alertas del mejor, tope 40, dura sobre 45, `fachadas`, cruces graduados con tope.
  - `5d3c38b` m6: recorridos desde cada dormitorio (familia y evacuación), rodeo de lo que se evita,
    `habitable_sin_bano`, listas de tipos validadas.
  - `6017df2` m1/m2: calles por tramos seguidos, `frente` opcional, retiro de frente en toda la calle,
    `fondo_via`, `norma_ref` y `rociadores`, aviso R302.1 por tabla.
  - `8f28422` m6: tabla R302.1(2), avisos R302.6 y R302.5.1 separados, herrajes, `paso_libre_m`, `cavidad_m`,
    egreso abatible 0,85 con hoja mínima, normas de extracción por tipo.
  - `b0d42fb` R328.1.3: puerta accesible en un dormitorio y un baño del nivel de entrada.
  - `893404f` m7: negativas solo con abertura, ventilación cruzada por la planta, tipos validados contra el
    catálogo, reglas del 06 registradas.
  - `ddf3ed4` citas CRC 2025 en m5 (el catálogo queda para m3/m4).
  - `ceb1ab3` m0: rangos de lo inferido, `true`/`false` solo en binarios, ids de arquetipo de texto, validación
    completa con un perfil inválido, avisos (campos sin efecto, choque usuario/miembros, más de dos adultos:
    decisión 28 solo aviso) y README.
  - `d8acef5` m6: los tramos de escalera se arman una sola vez, sin `conectados`, avisos en `self.avisos` y README
    con el contrato del 06.
- Ejemplo: pasan 12 de 17. Mejores: min p1-min-v3 (0,607), opt p2-opt-v5 (0,527), max p2-max-v5 (0,68). Las dos
  primeras con alerta: circulación > 20 % y construida > 10 %. Suite: 799 pasan.
- **Siguiente:** cuarta vuelta de críticos de m0, m6 y m7 (con `/usage`); S que quedan (abajo, en el handoff);
  sesiones de m5 y m4.

## 2026-12-22 (noche, cont.): plan de m4 y m5, fases 0, A y B1
- Plan (`35c71eb`), críticas de cinco críticos (`f7ef7b4`) y decisiones M1–M6 aprobadas (`4acb6e2`).
- `1968fa4` paso 0: arnés `herramientas/medir_m4_m5.py` (3 sales de semilla, corre m4 → m7). La semilla de
  siempre era favorable: con otras salen 14 plantas, no 17.
- `1087f90` paso A: `comun/acceso.py` (circulación de una pieza, satélite que no es de paso, baño de dormitorio),
  compartido por m5 y m6. Caen en el 06: 5 → 0; pasan el 07: 10 → 13 (mediana). p1-max sin planta (xfail).
- `9216707` paso A2: el m5 mide además los recorridos del m6 (listas `evitar`).
- `38fd52a` paso B1: principal con lado corto ≥ 3,6 m como regla (sin efecto hoy); el largo 4,2 como regla
  pierde 3 plantas y queda aviso.
- Hallazgos: la circulación es 46 % pasillo, 45 % bolsillos interiores (un satélite chico en su propia fila deja
  el resto del ancho como circulación) y 8 % finales de franja. Ampliar la fila parcial empeoró (revertido): hace
  falta otro empaque. La M3 (proporción ≥ 0,8) no actúa en el m4: los programas del 03 ya vienen con 0,5–0,7 y el
  m4 no descarta por una falla que el programa trae; lo decide el m3.
- Empaque (fase B), tres pruebas medidas con el arnés y revertidas, todas PEOR:
  1. fila parcial con compañeros entre los 4 siguientes: construida +7 puntos;
  2. pila flexible (satélites en una columna de 2–3 celdas junto al anfitrión): 13 → 10 plantas y circulación de 2
     pisos 22,6 → 30,2 %, porque el anfitrión más angosto alarga la franja y el pasillo;
  3. grilla de 0,3 m: 13 → 8 plantas, 2 caen en el 06, directas 55,6 → 50 %.
  Conclusión: el límite es el modelo (franjas + pasillo central + filas). Los bolsillos son satélites
  (closets, cuarto de máquinas, despensa, medio baño: ~200 m² en 12 plantas) que quedan solos en su fila.
- Pausa «solo m5 a 8» (doc/handoff_m5_a_8.md), 2026-12-22 tarde. Commits:
  - b664142: D1, bolsillos como guardado, y bano_de_habitable en el m5;
  - 41a3346: entrada y garaje primero en su franja;
  - 384739c: closets por el lado largo;
  - f3a93da: cola del pasillo como guardado.
  Resultado: 13 → 14 plantas; circulación de 2 pisos 22,6 → 21,9 % (máximo 34,5 → 27,7); 1 piso 30,6 → 25,1 %; sin
  puerta 8,6 → 1,8 m². El apoyo no se movió: 5 intentos estructurales revertidos. Para la meta hace falta rediseñar el
  generador: planta baja sin pasillo y crujías compartidas entre franjas y pisos.
