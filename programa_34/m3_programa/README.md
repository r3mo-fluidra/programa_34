# Módulo 3 — Programa → `03_programa.yaml`

**Entradas:** `00_brief.yaml` (`brief@3`: `tope_construida_m2` reemplaza a `presupuesto_construida_m2` del PDF; es un tope de área, no dinero), `02_envolvente.yaml`, `datos/perfiles/<perfil>/catalogo_espacios.yaml` y `datos/perfiles/<perfil>/factores.yaml`, donde `<perfil>` sale del campo `perfil` del brief (hoy `california`).

**Pasos** (por brief y por número de pisos de 1 a `pisos_max`):
1. Validar el catálogo: dependencias sin ciclos, `min <= opt <= max`, valores conocidos.
2. Calcular el factor útil y la capacidad útil por piso (crítica 1).
3. Armar el núcleo, sumar `forzar` y quitar `excluir`.
4. Elegir los espacios elegibles por nivel según `umbral_prioridad`.
5. Hacer el chequeo de forma contra `ancho_util_m` (crítica 2).
6. Calcular la banda desde el catálogo (crítica 3).
7. Comprobar la viabilidad y el reparto por plantas.
8. Seleccionar los opcionales: mochila con búsqueda en haz (crítica 5).
9. Repartir el área sobrante (crítica 6).

Incluye además `recalibrar` (crítica 4), que el módulo 7 usará.

**Pruebas:** `test_pisos`, `test_ancho`, `test_banda_calculada`, `test_recalibrar`, `test_haz_vence_a_voraz`, `test_reparto_sobrante`.

**Uso previsto:** `python -m programa_34.m3_programa proyectos/<id>`
