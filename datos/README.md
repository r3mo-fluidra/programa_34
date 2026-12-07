# datos/ — conocimiento editable

Archivos que usan los módulos 3 y 4:

- `catalogo_espacios.yaml`: espacios (zona, `area_m2: [min, opt, max]`, `lado_min_m`, `paso`, `planta`, `planta_si`, `nucleo`, `cantidad`, `requiere`, `prioridad`, `activa`), relaciones, `umbral_prioridad`, `ancho_haz`, `peso_afinidad` y la sección `alternativas` (fusiones, intercambios, implantación) que usa el módulo 4.
- `factores.yaml`: `muros_pct` y `circulacion_pct` por número de pisos, con su `historial` de recalibraciones.
- `normativa/<municipio>.yaml`: de referencia (la usa el módulo 2).
- `referencias/*.yaml`: proyectos reales para la calibración (crítica 8).

Cada valor lleva `fuente: supuesto | calibrado | norma`, y los comentarios `#` explican cada campo.
