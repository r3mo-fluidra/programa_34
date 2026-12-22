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
- **Siguiente:** m1 (sitio, con shapely).
