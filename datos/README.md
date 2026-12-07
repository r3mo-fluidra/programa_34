# datos/ — conocimiento editable

Archivos que usan los módulos 3 y 4:

- `perfiles/<perfil>/`: una carpeta por referencia de vivienda. Hoy solo existe `california`; después se pueden agregar otras (Colombia, casa de playa) sin cambiar el código. El perfil se elige con el campo `perfil` de `00_brief.yaml`.
  - `catalogo_espacios.yaml`: espacios (zona, `area_m2: [min, opt, max]`, `lado_min_m`, `paso`, `planta`, `planta_si`, `misma_planta_que`, `nucleo`, `nucleo_desde_pisos`, `existe_desde_pisos`, `cantidad`, `requiere`, `prioridad`, `activa`, `habitable`, `computa_util`, `cuenta_como`), relaciones, parámetros del motor, `norma_minimos` y la sección `alternativas` (fusiones, intercambios, implantación) que usa el módulo 4.
  - `factores.yaml`: `muros_pct` y `circulacion_pct` por número de pisos, con su `historial` de recalibraciones.
- `normativa/<municipio>.yaml`: de referencia (la usa el módulo 2).
- `referencias/*.yaml`: proyectos reales para la calibración (crítica 8).

Cada valor lleva `fuente: supuesto | calibrado | norma`, y los comentarios `#` explican cada campo.
