# proyectos/ejemplo — familia tipo en un lote de California (50 × 100 ft)

- Entradas, que se escriben a mano: `insumos/brief.yaml` (con `perfil: california`; vacío = familia tipo) e
  `insumos/lote.yaml` (polígono del lote, lados a vía, árboles, servidumbres; `normativa: california_generico`).
- Salidas, que no se editan: `00_brief.yaml` (también se puede editar: es la única salida que es entrada),
  `01_sitio.yaml`, `02_envolvente.yaml`, `03_programa.yaml`, `04_variantes.yaml`, `05_plantas.yaml`,
  `06_aberturas.yaml`, `07_evaluacion.yaml` y `planos/`.
- Para rehacer todo: `python -m programa_34.<m0_brief|m1_sitio|m2_envolvente|m3_programa|m4_variantes|m5_distribucion|m6_aberturas|m7_evaluacion> proyectos/ejemplo`, en ese orden.
- Dry run de todo el pipeline: `python -m pytest tests/test_pipeline.py` (rehace 00 → 07 desde `insumos/` y compara byte a byte).
