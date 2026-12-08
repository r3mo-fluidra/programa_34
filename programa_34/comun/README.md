# comun — utilidades compartidas

- `yaml_io.py`: `cargar(bytes|str)` con el cargador seguro y `volcar(datos, comentario)`: YAML simple,
  determinista, sin anclas, con las filas cortas (mapas o listas de escalares) en una línea.
- `meta.py`: `sha256_12(bytes)`, `construir_meta(esquema, modulo, generado, entradas)` y
  `entradas_desactualizadas(meta, actuales)` para detectar salidas viejas cuando un hash cambia.
- `errores.py`: `Falla(archivo, campo, esperado, encontrado)`, `Colector` y `ErrorValidacion`,
  que junta todas las fallas antes de detener la corrida.
- `esquemas.py`: la versión de `meta.esquema` de cada archivo del contrato (única fuente; la usan validación y salidas).
- `validacion.py`: vocabulario del catálogo, chequeos de tipo, `validar_esquema` y `en`/`agregar`/`textos`
  (comparaciones que no se caen con valores no hashables).
- `meta.py` además: `fallas_de_vigencia(meta_previa, actuales, archivo)` para no construir sobre una salida vieja.
- `almacen.py`: puerto `Almacen`, `AlmacenLocal` (escritura atómica) y `normalizar(ruta)`, que rechaza rutas
  absolutas, `..` y `\\` (nada sale de la raíz, tampoco en S3).
- `perfil.py`: `perfil_de` (solo `[a-z0-9_-]+`), `ruta_perfil` y `leer_archivos(almacen, rutas, esperado)`, que lee
  sin un HEAD previo y convierte `NoExiste` en una falla de validación.
- `almacen.py` además: la excepción `NoExiste` y `AlmacenMemoria` (pruebas y Lambda sin disco).
- `catalogo.py`: el único validador del catálogo (lo usan los módulos 3 y 4) y sus ayudas: `cumple`,
  `condicion_valida`, `relacion_valida`, `nucleo` como condición, `agrupar`, `grupo` y `max_por_grupo`.
- `numeros.py`: `NIVELES`, `INDICE_NIVEL`, `r1` y `r3` (redondeos compartidos).
- `yaml_io.py` usa libyaml (`CSafeLoader`/`CSafeDumper`) si está disponible, con el mismo resultado.
- `cli.py`: `ruta_proyecto(proyecto, raiz)` (relativa a `--raiz`) y `ahora()`.
- `yaml_io.cargar(texto, archivo)`: un YAML mal formado o no UTF-8 es `ErrorValidacion`.
