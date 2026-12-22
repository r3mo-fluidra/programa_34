# Críticas de m0, m1, m2, m6 y m7: tercera vuelta (commit 8b709d0, 2026-12-22)

Tras la ronda 3. Las notas están en `doc/notas_criticos.yaml`. **S**: se arregla con código o datos, sin decisión. **D**: pide una decisión del usuario.

## Notas

| Módulo | Críticos (antes → ahora) | Promedio | Mínimo | Meta (≥ 8 y ≥ 7,5) |
|---|---|---|---|---|
| m0 | arquitectura 7,5 → 7,5 · código 8,0 → 8,2 | 7,85 | 7,5 | no (promedio) |
| m1 | arquitectura 7,5 → 7,8 · código 8,0 → 8,25 | 8,03 | 7,8 | **sí** |
| m2 | normativa 8,3 → 8,6 · arquitectura 7,6 → 8,2 · código 7,8 → 8,0 | 8,27 | 8,0 | **sí** |
| m6 | normativa 7,8 → 8,1 · código 7,3 → 7,6 · circulaciones 7,4 → 7,7 · carpintería 7,6 → 7,9 | 7,83 | 7,6 | no (promedio) |
| m7 | arquitectura 6,0 → 7,0 · normativa 7,5 → 7,8 · código 7,4 → 7,7 | 7,50 | 7,0 | no |

## m0_brief

- **S** (arquitectura): `adultos`, `mayores` y `servicio_interno` no tienen efecto y no avisan. El tope del catálogo recorta sin aviso. Si `usuario` y `miembros` chocan, debe salir un aviso. Revisar el texto del aviso y el campo arquetipo.
- **D** (arquitectura): `parejas`. Se propone como decisión 28.
- **S** (código):
  - los conteos inferidos no se validan por rango;
  - un id de arquetipo que no es texto hace caer el módulo;
  - `bool` se acepta como entero;
  - un perfil inválido corta la validación;
  - falta el README;
  - `importlib.metadata` tiene un costo.

## m1_sitio

- **S** (arquitectura): con una **calle curva**, el frente cae en el tramo más corto. La suma de ±45° por lado no es transitiva. Hay que agrupar las vías por tramos contiguos del anillo y cortar en quiebres ≥ 45°. Caso de prueba: lote `[[0,0],[10,0],[11.73,1],[12.73,2.73],[12.73,30],[0,30]]`; debe dar frente = L1 y fondo = L5.
- **S** (arquitectura): `frente_m` mide un solo lado. Debe ser la longitud de la calle del frente; en el caso partido, 16,03 m.
- **S** (arquitectura): avisar cuando un tramo de la calle del frente queda como `lateral_via`, mientras la 24 esté pendiente. El mensaje de colineales debe decir qué lados se unirían.
- **D** (amplía la 25): en el lote pasante, retiro de frente en ambas calles, con el dato `retiros_m.fondo_via`.
- **S** (código):
  - orden canónico de zonas;
  - pruebas propias de `validar_sitio`, incluidas las zonas;
  - partir `validar_entrada`;
  - dataclass `Lado`.

## m2_envolvente

- **S** (arquitectura, el de más impacto): el m4 usa `ancho_util_m`, que es el lado corto del rectángulo inscrito, como ancho del frente. Debe usar la longitud de `frente.borde_m` y caer a `ancho_util_m` cuando falte. Caso: en un lote de 22 × 20, el m4 debe aceptar hasta 18,9 m de frente.
- **S** (arquitectura): el aviso de garaje debe comparar contra 6,10 + 2 × 0,15 = 6,40 m, porque el polígono va a cara exterior. Si el frente es < 7,8 m (garaje más entrada), dar un aviso de «frente justo».
- **S** (arquitectura): el ancho útil se elige por mayor área. Se propone elegir el de mayor lado corto entre los que tengan área ≥ 60 m².
- **D** (arquitectura): triángulo de visibilidad en esquina, como campo opcional `esquina_visibilidad_m`.
- **S** (normativa):
  - el aviso R302.1 debe usar la tabla R302.1(2) con rociadores: 1 h solo a menos de 3 ft;
  - redactarlo como «puede exigir»;
  - las medidas del garaje deben ir como dato.
- **S** (código):
  - los huecos interiores se pierden en `_normalizar`;
  - `validar_envolvente` acepta `edificable` con polígono nulo y claves de pisos que no coinciden;
  - `calcular_envolvente` es larga.
- **D** (código): salida tipada.

## m6_aberturas

- **S** (normativa): la cita **R313 de la decisión 22 está mal**: es R309. Con rociadores rige la tabla R302.1(2), que prohíbe aberturas a menos de 3 ft y no pone tope desde 3 ft. El 06 aplica hoy la tabla (1), con el 25 %, y recorta de más las ventanas entre 0,91 y 1,52 m. Esto cambia la propuesta de la 22.
- **S** (normativa):
  - El extractor del medio baño cae en R325.2, no en R325.2.1. La fila `ventilacion_mecanica` debe llevar la norma por tipo de baño.
  - Citar las subsecciones R325.1.1, R325.1.2 y R319.2.1 a R319.2.3.
  - Justificar la luz y la ventilación de la cocina por sus excepciones.
- **S** (normativa): el aviso de garaje mezcla R302.6, que pide yeso en todo muro común, con R302.5.1, que prohíbe aberturas hacia dormitorios. Deben ser dos avisos.
- **D** (normativa): el neto de egreso de las abatibles es optimista: con 90 %, una hoja de 0,60 m da 0,54 m. Opciones: una fracción de 0,85 o una hoja de egreso de al menos 0,70 m, como supuesto.
- **D** (normativa y carpintería, es la 20): `movilidad_reducida` no se lee en el 06. Se propone una hoja de ≥ 0,86 m en la ruta hacia el dormitorio y el baño de planta baja.
- **S** (código): una errata en `hacia`/`evitar`, en `bano_de_dormitorio.*` o en `puerta_patio*` cambia el resultado sin aviso. Con `dormitorios: [dormitorioo]`, `sin_bano` baja de 3 a 0. Hay que validar esas listas contra los tipos de `espacios`.
- **S** (código): el portal entre piezas de la circulación cae siempre en el punto medio del borde compartido. 12 de 108 recorridos se alargan más de 0,5 m; el peor, 23,0 m frente a 21,0 m. Probar como portales los extremos recortados, el punto medio y la proyección de cada puerta. Esto cambia largos y cruces: hay que regenerar el 06 y el 07.
- **S** (código):
  - el grafo de escaleras está escrito tres veces;
  - `paso_min_m` no tiene tope (rango de 0,3 a 1,5);
  - partir `aberturas.py`, que tiene 676 líneas, en `muros`, `puertas` y `ventanas`;
  - escribir el README del 06 y un validador común con el m7;
  - `exteriores()` devuelve sus avisos en vez de usar `self.avisos`;
  - `conectados` sobra.
- **S** (código, fuera del m6): `programa_34` no está instalado en el `.venv`; falta `pip install -e .`.
- **S** (circulaciones):
  - ponderar el camino según los recintos `evitar` que cruza, en vez de tomar el más corto;
  - definir `evitar` por destino;
  - una falla `circulacion_partida`.
- **D** (circulaciones): `paso_min_m` ≥ 0,91, por R311.6; topes de `tramo_compartido` y de largo.
- **S** (carpintería):
  - con plegables de 0,4 m en closets, `acceso_min` debe ser 0,6;
  - las de dos hojas, al paso del 50 %, piden un mínimo de 1,2;
  - la hoja de la cortafuego bloquea el pasillo de 1,2 m;
  - el barrido choca con muebles.
- **D** (carpintería): anchos de puerta de baño por accesibilidad, ligado a la 20 y a R328 del m7.

## m7_evaluacion

- **S** (normativa, obligatoria): falta **R328.1.3** del CRC 2025, vigente desde 2026-01-01. En toda vivienda nueva, el dormitorio y el baño del nivel de entrada deben tener una puerta de ≥ 32 in (0,813 m) de luz neta, aunque no haya movilidad reducida. Hoy los baños tienen 0,76 de hoja. Requiere que el 06 publique el ancho de cada puerta y una falla dura `accesibilidad_puerta`. Choca con la carpintería, y prevalece la norma. Fuente secundaria (gocodebook): hay que confirmar el texto oficial.
- **S** (normativa): las medidas de norma se comparan a ejes de muro. A luz libre, 2,13 m a ejes son 2,01 m. Restar el espesor del muro interior, como dato, puede tumbar plantas del m5; el riesgo no está medido. Hay que contrastarlo con D-M5-2.
- **S** (normativa): los umbrales están truncados. Deben ser 2,1336 m y 6,503 m², y la tolerancia solo para el redondeo.
- **S** (normativa y código): una errata en `habitables`, `accesibilidad.*` o `dura_por_tipo` apaga una regla sin aviso. Hay que validarlas contra el catálogo y probar que `habitables` coincida con `habitable: true`.
- **S** (normativa): falta un brief de prueba con `movilidad_reducida: 1`. La accesibilidad solo mira tipos.
- **S** (arquitectura): `negativa_adyacente` castiga un muro compartido sin puerta, que es inocuo y agrupa húmedos. Debe castigar solo una puerta, un vano o una abertura, y nombrar la pareja `a|b`.
- **S** (arquitectura): `cruce_recorrido` pesa igual si se atraviesa un dormitorio. Propuesta: el dato `severidad.cruce_dura_en` con los tipos de la zona privada. Se cruza con la 19.
- **S** (arquitectura): `ventilacion_cruzada` vale 0 en 12 de 17 plantas. Debe medir los habitables que tocan dos o más lados de la huella.
- **S** (arquitectura): la métrica `circulacion` está saturada: vale 0 en 11 de 17 plantas. Con `circulacion_max_pct: 40` vuelve a ordenar, mientras se resuelven la 17 y la 18.
- **D** (arquitectura): verificar `parqueaderos_min` con el dato `garaje: {ancho_por_auto_m: 3.05, fondo_min_m: 6.10}`. 13 de 17 garajes miden 6,0 m de fondo, entre ellos dos ganadores. La grilla de 0,6 del m5 no da 6,1.
- **S** (código): entradas que hacen caer el módulo con otra excepción, o que pasan sin aviso:
  - `negativas_adyacentes` infinito, NaN o 1e7;
  - `circulacion_pct` NaN o negativo;
  - `evaluacion: [1]`;
  - `movilidad_reducida: "si"`;
  - una fecha `generado` imposible.

  Arreglo: crear `es_finito` en `comun/validacion.py`, usar rangos y `strptime`.
- **S** (código):
  - los códigos de falla deben salir de constantes y no de un registro leído con regex;
  - el m7 debe rechazar una `regla` desconocida del 06;
  - partir `evaluar` y `_fallas_planta`, y calcular la geometría una sola vez (`GeomPlanta`).
- **D** (código y circulaciones): el Jack-and-Jill del ganador opt (`p2-opt-v5`, `bano_compartido_sin_circulacion: true`). Opciones: falla blanda, falla dura o práctica aceptada.

## Lectura

m1 y m2 cumplen la meta. A m0 y m6 les falta promedio, no hay ningún crítico bajo 7,5. m7 queda bajo por arquitectura (7,0). Lo que más rinde:

1. En m7, R328, los umbrales exactos, la validación de las listas y el ajuste de `negativa_adyacente` y `ventilacion_cruzada`.
2. En m6, la validación de las listas, los portales, la tabla R302.1(2) y los dos avisos del garaje.
3. En m0, los avisos de los campos sin efecto y los rangos.
