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
