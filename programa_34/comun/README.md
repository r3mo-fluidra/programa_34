# comun — utilidades compartidas

- `yaml_io.py`: `cargar(bytes|str)` con el cargador seguro y `volcar(datos, comentario)`: YAML simple,
  determinista, sin anclas, con las filas cortas (mapas o listas de escalares) en una línea.
- `meta.py`: `sha256_12(bytes)`, `construir_meta(esquema, modulo, generado, entradas)` y
  `entradas_desactualizadas(meta, actuales)` para detectar salidas viejas cuando un hash cambia.
- `errores.py`: `Falla(archivo, campo, esperado, encontrado)`, `Colector` y `ErrorValidacion`,
  que junta todas las fallas antes de detener la corrida.
