# datos/ — conocimiento editable

Archivos que usan los módulos 3 y 4:

- `perfiles/<perfil>/`: una carpeta por referencia de vivienda. Hoy solo existe `california`; después se pueden agregar otras (Colombia, casa de playa) sin cambiar el código. El perfil se elige con el campo `perfil` de `00_brief.yaml`.
  - `catalogo_espacios.yaml`: espacios (zona, `area_m2: [min, opt, max]`, `lado_min_m`, `paso`, `planta`, `planta_si`, `misma_planta_que`, `nucleo`, `nucleo_desde_pisos`, `existe_desde_pisos`, `cantidad`, `requiere`, `prioridad`, `activa`, `habitable`, `computa_util`, `cuenta_como`, `agrupar`, `grupo`), relaciones, parámetros del motor (incluye `max_por_grupo`), `norma_minimos` (`catalogo@4`).
    - `nucleo`: `true`/`false` o una condición del brief `{campo, min?, max?}` (p. ej. la sala es núcleo solo sin hijos).
    - `agrupar: true`: las unidades salen en una sola fila con `unidades: N` (el garaje).
    - `grupo` + `parametros.max_por_grupo`: tope de tipos de un mismo grupo en la banda (estar: 2).
  - `alternativas.yaml`: lo que usa solo el módulo 4 (`n_max`, `redondeo_area_hash_m2`, fusiones, intercambios, implantación; `alternativas@1`). Está aparte del catálogo para que editarla no deje viejo el `03_programa.yaml`.
  - `factores.yaml`: `muros_pct` y `circulacion_pct` por número de pisos, con su `historial` de recalibraciones (`factores@1`).
  - Los tres archivos llevan `meta.esquema` y el mismo `perfil` que la carpeta; las versiones aceptadas están en `programa_34/comun/esquemas.py`.
- `normativa/<municipio>.yaml`: de referencia (la usa el módulo 2).
- `referencias/*.yaml`: proyectos reales para la calibración (crítica 8).

Cada valor lleva `fuente: supuesto | calibrado | norma`, y los comentarios `#` explican cada campo.
