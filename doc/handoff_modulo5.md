# Módulo 5 — Distribución → `05_plantas.yaml` (diseño v1)

Fecha: 2026-12-09 (sesión nocturna sin supervisión). Rama `m5-distribucion`, sobre `meta-v1`.
**Estado:** decisiones D-M5-1 a 23 **revisadas por el usuario el 2026-12-09** (ver §7 bis): todas aprobadas salvo
D-M5-23, que cambia (cadena de la suite).

## 1. Objetivo

Convertir el grafo de cada variante del `04_variantes.yaml` en recintos rectangulares ubicados dentro del polígono
de cada piso, sin solapes y con todos los recintos conectados al acceso, y medir lo que el módulo 7 necesita
(muros, circulación, relaciones directas cumplidas). Primera versión: **subdivisión recursiva guiada por el grafo**
(PDF, paso 5) con una búsqueda acotada y determinista; el recocido simulado queda para después.

Fuera de alcance de la v1 (ver D-M5-8): plataformas por desnivel (necesitan `01_sitio.yaml`, que aún no existe),
polígonos no rectangulares, planos SVG/DXF y el adaptador de Lambda.

## 2. Entradas y su validación

| Entrada | Esquema | Para qué | Validación |
|---|---|---|---|
| `proyectos/<id>/04_variantes.yaml` | `variantes@5`, `meta.modulo: 4` | `variantes[]`: `espacios`, `relaciones`, `fachadas`, `implantacion`, `pisos`, `apilar`, `cambios` (`cubre` de los fusionados) | esquema; cada variante con ids únicos, plantas enteras ≥ 1, áreas > 0, relaciones entre ids conocidos |
| `proyectos/<id>/03_programa.yaml` | `programa@4`, `meta.modulo: 3` | solo vigencia (el 04 se hizo con este 03) | esquema y hash |
| `proyectos/<id>/02_envolvente.yaml` | `envolvente@1` | `poligonos_por_piso_m` (o `poligono_edificable_m`) | `comun/envolvente.validar_envolvente`; además, en la v1, cada polígono usado es un rectángulo alineado a los ejes (D-M5-9) |
| `datos/perfiles/<perfil>/catalogo_espacios.yaml` | `catalogo@4` | ids de tipos para validar `distribucion.yaml` y pares negativa | `comun/catalogo.validar_catalogo` y hash |
| `datos/perfiles/<perfil>/distribucion.yaml` | `distribucion@1` (nuevo) | tipos (fachada, proporción, formas de escalera), vínculos por par y parámetros del algoritmo | ver §3.1 |
| `proyectos/<id>/01_sitio.yaml` | — | **no se lee en la v1** (D-M5-8) | — |

`<perfil>` sale del campo `perfil` del 04 (`comun/perfil.perfil_de`). Todas las fallas se juntan en un solo
`ErrorValidacion` (código 2 en el CLI), como en los módulos 3 y 4.

**Vigencia (D-M5-10).** Como el 04 con el 03, en una sola llamada (crítica de código: revisar además el 03
contra el 02 y el catálogo duplicaba fallas): el 04 debe haberse hecho con el 03, el 02 y el catálogo actuales
(`meta.entradas.programa|envolvente|catalogo` del 04 contra el `sha256_12` de esos archivos). El 03 solo se lee
como bytes para su hash; como el 04 ya guarda los hashes del 02 y del catálogo, un 03 viejo respecto de ellos
implica un 04 viejo.
- Se reutiliza `comun/meta.fallas_de_vigencia`. Con `--aceptar-desactualizado` las fallas pasan a `advertencias`.
- No se revisan `brief`, `factores` ni `alternativas` (el 05 no los lee; dejan viejo al 03 o al 04, y eso lo
  detectan esos módulos).

## 3. Esquemas

### 3.1 `distribucion@1` (`datos/perfiles/<perfil>/distribucion.yaml`, dato editable)

Archivo completo, con un comentario por campo: `datos/perfiles/california/distribucion.yaml`. Forma:

```yaml
meta: {esquema: distribucion@1, modulo: null, generado: 2026-12-09, entradas: {}}
perfil: california
fuente: supuesto
algoritmo:
  grilla_m: 0.6
  tolerancia_area_pct: 10
  tolerancia_area_min_m2: 0.72
  proporcion_max: 2.5
  ancho_pasillo_m: 1.2
  puerta_min_m: 0.9
  muro_exterior_m: 0.2
  muro_interior_m: 0.12
  circulacion_max_pct: 25
  intentos: 120
  pesos: {directas: 0.3, negativas: 0.15, circulacion: 0.15, compacidad: 0.1, fachadas: 0.2, apilar: 0.1}
formas_escalera: {recta: [1.2, 4.8], u: [2.4, 3.6]}   # [lado corto, lado largo]
espacios:
  sala: {exige_fachada: true, proporcion_max: 2.0}
  escalera: {exige_fachada: false, formas: [recta, u]}
vinculos:
  - [sala, comedor, abierto]
  - [garaje, cuarto_maquinas, puerta]
```

Reglas de validación (`m5_distribucion/validacion.py`, una falla por campo, todas juntas):
- `meta.esquema == distribucion@1`; `perfil` igual al del 04; `fuente` texto.
- `algoritmo`: números > 0 (`grilla_m`, `puerta_min_m`, espesores, `intentos` entero ≥ 1); `tolerancia_area_pct`
  en (0, 50]; `proporcion_max` ≥ 1; `ancho_pasillo_m` múltiplo de `grilla_m` y ≥ `norma_minimos.ancho_pasillo_m`
  del catálogo; `circulacion_max_pct` en (0, 100]; `pesos` con las seis claves, ≥ 0 y suma > 0.
- `formas_escalera`: mapa nombre → `[ancho, largo]`, múltiplos de `grilla_m`, > 0.
- `espacios`: claves = ids del catálogo; `exige_fachada` booleano; `proporcion_max` ≥ 1; `formas` ⊆ claves de
  `formas_escalera`, solo en tipos con `zona: circulacion` y con al menos una forma.
- `vinculos`: filas `[a, b, puerta|vano|abierto]`, `a` y `b` ids distintos del catálogo, sin pares repetidos (en
  cualquier orden) y sin pares que el catálogo marque `negativa`.

### 3.2 `plantas@2` (`proyectos/<id>/05_plantas.yaml`, salida)

`plantas@2` (2026-12-09, decisión del usuario): igual que `@1` más los campos de la etapa 3 que cambian el significado
de `rect_m` y `huella_m` (`anexos` de un recinto, `vacios_m` de un piso). Un lector de `@1` no debe leer un `@2`.

```yaml
# Salida del módulo 5. No editar a mano: editar 04_variantes.yaml o datos/perfiles/<perfil>/distribucion.yaml y volver a correr.
meta:
  esquema: plantas@2
  modulo: 5
  generado: '2026-12-08T00:00:00Z'
  entradas: {variantes: {...}, programa: {...}, envolvente: {...}, catalogo: {...}, distribucion: {...}}
perfil: california
resumen: {variantes: 30, plantas: 27, sin_planta: 3}
advertencias: []
plantas:
  - id: familia_tipo-p2-max-v1-d1          # <variante>-d<n>; la v1 entrega una por variante (D-M5-7)
    variante: familia_tipo-p2-max-v1
    grilla_m: 0.6
    evaluacion: {puntaje: 74.2, compacidad: 0.71}   # lo demás del puntaje está en `medido`
    pisos:
      1:
        huella_m: [1.52, 6.1, 12.0, 16.8]  # [x, y, ancho, largo] desde la esquina del lote
        recintos:                          # rect_m = [x, y, ancho, largo]; area_m2 del rectángulo
          - {id: garaje_1, tipo: garaje, rect_m: [1.52, 6.1, 6.0, 7.8], area_m2: 46.8, area_objetivo_m2: 48.0}
          - {id: escalera_1_p1, tipo: escalera, rect_m: [8.72, 9.7, 4.8, 1.2], area_m2: 5.76, area_objetivo_m2: 5.5}
        circulacion: {id: circulacion_p1, area_m2: 20.2, rects_m: [[7.52, 6.1, 1.2, 10.8]]}
      2: {...}
    adyacencias:                           # [a, b, muro compartido en m, vínculo]; vínculo null = adyacentes sin comunicar
      - [sala_1, comedor_1, 3.6, abierto]
      - [garaje_1, circulacion_p1, 7.8, puerta]
      - [garaje_1, dorm_1, 2.4, null]
    medido: {muros_pct: 9.8, circulacion_pct: 11.2, relaciones_directas_cumplidas_pct: 82.0,
             negativas_adyacentes: 0, fachadas_cumplidas_pct: 100.0, apilados_pct: 50.0}
sin_planta:                                # variantes sin ninguna planta que cumpla las reglas duras
  - {variante: familia_tipo-p1-min-v4, intentos: 480, fallas: {conexion: 300, proporcion: 180}}
```

Convenciones: coordenadas en metros desde el origen del lote (las mismas de `02_envolvente.yaml`), `y` crece de la
vía hacia el fondo (D-M5-16: `envolvente@1` no declara el lado de la vía; la v1 supone que es el de `y` mínima);
en `rect_m` y `huella_m`, `ancho` es Δx y `largo` es Δy (en `formas_escalera` los números son lado corto y largo); `rect_m` va a **ejes de muro** (D-M5-2); la escalera aparece en cada piso con su id del 04
(`escalera_1_p1`, `escalera_1_p2`) y el mismo `rect_m`. `circulacion_p<N>` solo existe en `adyacencias`. El vínculo de la escalera
(con la circulación o con un recinto) vale solo en el lado corto de su descanso (`reglas.descansos`, decisión (d) del
2026-12-09): si la escalera comparte además otro muro con la misma pieza (su lado largo con el pasillo), ese tramo va
en una segunda fila del mismo par con vínculo `null`.

`anexos` (opcional, `plantas@2`; decisión D1 del 2026-12-22): lista `[{rect_m, area_m2, uso: guardado}]` de un
recinto. Un bolsillo de circulación (no el pasillo, no el descanso de la escalera, no el fondo de la planta baja, de
0,72 a 6 m²) pasa a ser el closet de guardado del recinto vecino que comparte más muro con él (nunca la escalera ni
el garaje), solo si la planta sigue cumpliendo todas las reglas (`bolsillos.py`). El anexo es parte de su recinto: el
06 no ve exterior el muro entre ellos; `area_m2` del recinto sigue siendo la de su `rect_m`.

`vacios_m` (opcional, `plantas@2`; casa en L, etapa 3): lista de rectángulos de un piso que están dentro de su
`huella_m` pero **no son huella**: ningún recinto, circulación ni sobrante los toca, y nada del piso de arriba queda
sobre ellos (sin voladizos). La huella del piso es `huella_m` menos sus vacíos: así la miden `envolvente`,
`construida`, `construida_exceso_pct` y `circulacion_pct`. El 5 vacía a lo más una esquina del fondo por piso (el final
de una franja que quedó sin recintos, lado ≥ 1,8 m y área ≥ 4 m²) y, si el vacío da al pasillo, el tramo final del
pasillo junto a él (desde donde ya no le sirve a nadie de la otra franja: cada recinto conserva una puerta de contacto,
la escalera todo su lado); si el piso de arriba cubre algo de eso, todo vuelve a ser circulación. Se decide de arriba abajo con funciones puras
(`casa_en_l.py`): cada piso elige su vacío conociendo ya lo que construye el de encima, sin revertir nada.

## 4. Algoritmo v1

Núcleo puro (sin I/O), entero en celdas de la grilla; a metros solo al final. Por variante:

1. **Polígono → grilla.** El rectángulo de cada piso se discretiza desde su esquina mínima en `floor(lado/grilla)`
   celdas (el sobrante, menos de una celda, queda sin usar: 0,2 m de ancho en el ejemplo; D-M5-12). En la v1 la
   «matriz booleana» del PDF es implícita: un rectángulo de celdas (D-M5-9).
2. **Huella por piso (D-M5-3).** Ancho = todo el ancho de la grilla; largo = las filas mínimas para el área de los
   recintos del piso más el pasillo, sin pasar el polígono; anclada a la vía. El piso `k` va dentro de la huella del
   piso `k-1` (no hay voladizos).
3. **Pasillo y franjas (D-M5-1).** Primer corte de la subdivisión: un pasillo longitudinal de `ancho_pasillo_m`
   (de la vía al fondo de la huella) parte cada piso en dos franjas. Se prueban todas las posiciones del pasillo
   que dejan las dos franjas al menos tan anchas como el mayor `lado_min_m` que tendrá cada una (el garaje de 6 m
   fija una). La posición es la misma en todos los pisos.
4. **Escalera primero (PDF, paso 3; D-M5-4).** Se fija en el piso 1 y se copia en todos los pisos: un rectángulo
   de una forma admitida (`espacios.escalera.formas`), pegado al pasillo, en una de las dos franjas y en una de
   pocas posiciones a lo largo (que quepan en la huella del piso más alto). La franja que la contiene se parte en
   regiones (antes, al lado y después de la escalera).
5. **Zonificación (PDF, paso 2).** Cada recinto recibe un objetivo `t` de 0 (vía) a 1 (fondo): 0 si el 04 lo une
   a la fachada `via`, 1 si a `fondo`; si no, por zona e `implantacion` (lo social hacia `social_hacia`, el
   servicio cerca del garaje, lo privado hacia el fondo en planta baja). El orden inicial ordena por `t` y lo
   suaviza dos veces con el baricentro de las posiciones de sus vecinos por `directa` (el grafo guía el orden).
6. **Reparto en franjas.** En ese orden, cada recinto va a la franja (o región) cuyo frente de llenado está más
   atrás, salvo que su `lado_min_m` exija la franja ancha. Así los dos lados avanzan juntos de la vía al fondo y la
   posición de un recinto sigue su `t`. Una región sin recintos que toca el pasillo se vuelve circulación; si no,
   el intento falla.
7. **Subdivisión recursiva (PDF, paso 5).** Cada región se corta en dos grupos contiguos del orden, con área lo
   más parecida posible, perpendicular a su lado más largo y en la línea de grilla más cercana a la proporción de
   áreas; se repite hasta un recinto por región. Cuando el corte es paralelo al pasillo, el lado del pasillo es
   para el grupo que más lo necesita (recintos de paso propio sin vínculo con su vecino). Las áreas se escalan
   por igual dentro de cada región, así que la desviación queda acotada por la grilla.
8. **Búsqueda.** Posiciones del pasillo × posiciones de la escalera × `intentos` órdenes (el inicial y
   perturbaciones: intercambios de vecinos y lado de arranque, con `random.Random(semilla)` y la semilla tomada de
   `sha256(id de la variante)`; determinista; D-M5-11). Cada intento se valida (§5); de los válidos gana el de
   mayor puntaje (desempate: menor circulación, luego el primero).
9. **Circulación (PDF, paso 6).** La circulación es el pasillo (más las regiones sin recintos que lo tocan). Con
   networkx se arma el grafo de comunicación (recintos y pasillo; aristas donde hay muro compartido ≥
   `puerta_min_m` y vínculo, §5) y se recorre desde la entrada con `shortest_path_length`: sirve para la regla de
   conexión y para medir. Recortar el pasillo a los caminos más cortos de la grilla queda para la v2 (D-M5-14).
10. **Medición (PDF, paso 9).** Ver §6.

**Por qué sin numpy ni shapely (D-M5-9).** Con polígonos rectangulares y recintos rectangulares en una grilla, la
geometría es aritmética de enteros: intersección y muro compartido de dos rectángulos son cuatro comparaciones.
numpy solo aceleraría una matriz que la v1 no necesita y shapely solo hace falta con polígonos no rectangulares
(lotes irregulares, retiros escalonados). Ninguno es imprescindible para la v1; se proponen para la v2 si llega
un `01_sitio.yaml` con polígonos generales (shapely sí sería justificable: recorte y contención robustos).

## 5. Reglas duras

Un validador independiente del generador (`reglas.py`) revisa una planta en metros (la de la salida). Así una
planta editada a mano o por una LLM se puede volver a validar (PDF). Cada regla da fallas con clave estable:

| Clave | Regla |
|---|---|
| `dentro` | Todo recinto y todo rectángulo de circulación queda dentro del polígono de su piso y de su huella; la huella del piso `k` dentro de la del `k-1`. |
| `envolvente` | Huella del piso 1 ≤ `huella_max_m2`; suma de las huellas sin el garaje (si `reglas_computo.parqueadero_cuenta_ic` es false) ≤ `area_construible_m2`; pisos ≤ `pisos_max` (crítica de arquitectura). |
| `solape` | Ningún par de rectángulos del mismo piso (recintos y circulación) se solapa con área > 0. |
| `conexion` | Todo recinto se alcanza desde la entrada por el grafo de comunicación. Arista entre dos piezas adyacentes con muro compartido ≥ el menor entre `puerta_min_m` y el lado corto del más chico (D-M5-17) si una es circulación, o si el par es `directa` en el 04 o tiene fila en `vinculos`; nunca si el par es `negativa`. Cada rectángulo de circulación es un nodo propio y los más angostos que `norma_minimos.ancho_pasillo_m` (0,91) no comunican. La escalera solo comunica con la circulación por su lado corto (descanso) y une los pisos. Dentro de un recinto `propio` solo se sigue por sus puertas a otros recintos, y un habitable propio (dormitorio) nunca se alcanza así: ningún dormitorio es de paso, ni por el baño compartido. El garaje nunca es nodo intermedio. |
| `suite` | Un tipo con `en_suite` (baño principal, vestier) no se comunica con la circulación y llega a su dueño (dormitorio principal) por la suite. |
| `construida` | Suma de las huellas ≤ construida del 04 × (1 + `tolerancia_construida_pct` / 100) (D-M5-20). |
| `area` | \|área − área del 04\| ≤ max(`tolerancia_area_pct` %, `tolerancia_area_min_m2`). |
| `lado_min` | Lado corto ≥ `lado_min_m` del 04 (tolerancia solo numérica, 1 mm). |
| `proporcion` | Lado largo / lado corto ≤ `proporcion_max` del tipo (la escalera no: la fija su forma). |
| `fachada` | Un tipo con `exige_fachada` toca el borde de la huella de su piso (muro exterior); con `fachada_04`, el borde de la fachada que le asignó el 04 (entrada y garaje a la vía) (D-M5-21). |
| `escalera` | Las filas de un mismo `vertical` tienen el mismo `rect_m` en todos los pisos, de una forma admitida (en cualquier orientación), y en cada piso tocan circulación por un lado corto (descanso; la v1 solo admite la U, D-M5-22). |
| `completa` | Cada espacio del 04 aparece una vez, en su piso. |

Lo que el PDF marca como optimización (directas, negativas, circulación, compacidad) es puntaje, no regla.

## 6. Puntaje y métricas

Componentes en [0, 1], ponderados por `algoritmo.pesos` y normalizados (puntaje 0 a 100):
- `directas`: fracción de las relaciones `directa` del 04 (mismo piso) con muro compartido ≥ `puerta_min_m`.
- `negativas`: 1 − fracción de los pares `negativa` del 04 que comparten muro (> 0).
- `circulacion`: 1 − `circulacion_pct` / `circulacion_max_pct`, acotado a [0, 1].
- `compacidad`: media de lado corto / lado largo de los recintos, ponderada por área.
- `fachadas`: fracción de los pares `[espacio, fachada]` del 04 cumplidos (`via` = borde de la vía de la huella,
  `fondo` = borde del fondo, `lateral` = un lateral que el garaje no toca; sin garaje, cualquiera).
- `apilar`: fracción de las filas de `apilar` cuyo recinto de arriba se solapa en planta con alguno de `abajo`;
  `null` sin filas (se renormaliza, como en el módulo 4).

`medido` (lo usa el módulo 7):
- `muros_pct` = (perímetro de las huellas × `muro_exterior_m` + longitud de muros interiores × `muro_interior_m`)
  / área de las huellas × 100. Muro interior = muro compartido entre recintos, y entre un recinto y la circulación,
  salvo los pares con vínculo `abierto`.
- `circulacion_pct` = área de circulación (sin la escalera, que es útil en el 03) / área de las huellas × 100.
- `relaciones_directas_cumplidas_pct` = `directas` × 100; `negativas_adyacentes` (entero);
  `fachadas_cumplidas_pct`; `apilados_pct`.
- `circulacion_sin_puerta_m2` (etapa 3.1, solo medida): área de los rectángulos de circulación a los que ninguna puerta
  necesita abrir (criterio 2 del usuario; `reglas.circulacion_sin_puerta`). Un conjunto de tramos sobra si sin ellos
  ningún recinto queda más lejos, contado en recintos atravesados (`reglas._atravesados`, con las reglas de paso de
  `conexion`), ni desde la entrada ni desde el garaje. Así se conservan el hub del baño compartido y el paso garaje →
  cocina; un satélite (despensa, cuarto de máquinas) se alcanza por su anfitrión sin contar. Los tramos que tocan la
  escalera (descanso) no se quitan. Por piso, de abajo arriba, el conjunto exacto de mayor área (no depende del orden).
  Meta: 0; control de la 3.1.
- `circulacion_exceso_m2` (etapa 3, fase 1): sobreancho de los tramos que se quedan (área − `ancho_pasillo_m` × su
  lado largo).
- `cruces` y `cruces_detalle` (etapa 3, fase 1; `recorridos.py`): recorridos de visitas (entrada → sala), servicio
  (garaje → cocina) y familia (cada dormitorio → cocina) sobre la grilla; cruza si no tiene camino por lo permitido,
  si el permitido es > 1,3 × el libre + 3 m, o (visitas y servicio) si pasa por todas las celdas de puerta posibles
  de un recinto privado. El detalle dice la causa. La definición vieja sigue en `herramientas/medir_etapa3.py`.
- `puertas_privadas_m` y `bano_compartido_sin_circulacion` (criterio 1): peor distancia por la circulación entre
  la puerta del baño compartido y las de sus dormitorios.
- `apoyo_muros_altos_pct` y `arriostramiento_max_m` (`metricas_estructura.py`, crítica estructural): muros de arriba
  sobre muro de abajo (meta ≥ 90 %) y mayor separación entre líneas de muro (CRC R602.10, SDC D: ≤ 7,6 m). Sin peso.
- `apoyo_carga_pct` (`metricas_estructura.py`, decisión (e) del 2026-12-09): de los muros exteriores (contra afuera o
  un vacío) y de los dos muros largos del pasillo de cada piso alto, el porcentaje del largo que cae sobre un muro del
  piso de abajo. Meta 100. `apoyo_muros_altos_pct` sigue igual (todos los muros de arriba).
- `bajo_lado_mobiliario` (etapa 3): recintos cuyo lado corto no llega al `lado_min_m` por mobiliario del perfil, o
  cuyo lado largo no llega al `largo_min_m` (campo opcional, decisión (a) del usuario del 2026-12-09: dorm y
  dorm_huespedes 3,0 × 3,6, dorm_principal 3,6 × 4,2), los dos con tope automático por área
  (`modelos.minimos_mobiliario`: el corto, el mayor cuadrado de la grilla que cabe en el área más su tolerancia y nunca
  menos que el lado del 04; el largo, lo que con ese corto cabe en el área más su tolerancia). Aviso, no regla; peso opcional `mobiliario` (fracción que cumple). Pesos opcionales
  activos: `cruces` 0,15, `mobiliario` 0,1, `puertas_privadas` 0,1 y `apoyo` 0,1 (`apoyo_carga_pct` / 100;
  decisión (e): como regla dura, recorte lateral ≤ 1,2 m y nunca sobre el garaje, perdía 6 de 17 plantas).

## 7 bis. Decisiones del usuario (2026-12-09)

Revisadas una por una las que más pesan; el resto, en bloque.

| Id | Decisión del usuario |
|---|---|
| D-M5-1 | Aprobada (pasillo longitudinal y dos franjas, con franja social transversal). Pasillo transversal: no en esta ronda. |
| D-M5-6 | Aprobada como está: max(10 %, 0,72 m²). |
| D-M5-20 | `tolerancia_construida_pct: 25` hoy; **meta: poder bajarla a 15 % sin perder plantas** al terminar la ronda de calidad. |
| D-M5-21 | Aprobada (`fachada_04` regla dura: entrada y garaje). |
| D-M5-22 | Aprobada: solo la U en la v1; la recta, en la v2. |
| D-M5-23 | **Cambia.** Suite en cadena: `vestier` con comunicación directa al `dorm_principal` y al `bano_principal`; `bano_principal` con relación **indirecta** al `dorm_principal` (se llega por el vestier). **Implementada** (etapa 1, sin commit): catálogo `dorm_principal–bano_principal: indirecta`; en `vinculos` sale `dorm_principal–bano_principal` y `vestier–bano_principal` pasa a `puerta`. Ejemplo: 15 plantas (pierde `p2-max-v1-d1`: su mejor intento falla solo una regla de forma); las 6 suites sin fusionar salen en cadena. El fusionado `bano_vestier` abre al dormitorio con `vano` (antes `puerta`): **aceptado (opción A)**. Para la etapa 3: partir el fusionado por dentro (vestier contra el dormitorio, baño al fondo con `puerta`) y dar el sobrante primero al vestier. |
| D-M5-2 a 5, 7 a 19 | Aprobadas en bloque. |

Otras decisiones del mismo día:
- **p1-max sin planta:** se resuelve aguas arriba, en el 03 (margen de circulación para un piso). **Hecho:**
  `reserva_huella_pct: 4.0` para 1 piso en `factores.yaml`; p1-max tiene 1 planta de 6 (`p1-max-v2-d1`).
- **PR #1:** otra ronda de calidad (circulación 12–18 %, directas ≥ 70 %, < 10 s) y después unir a `meta-v1`.
- **Lado mínimo de dormitorios (decisión a):** `lado_min_m` dorm y dorm_huespedes 3,0, dorm_principal 3,6, y
  `largo_min_m` (opcional) 3,6 y 4,2, con tope por área; sigue siendo aviso (`medido.bajo_lado_mobiliario`, §6) con
  peso `mobiliario: 0.1`. **Hecho** (rama `m5-etapa3-decisiones`).

## 7. Decisiones D-M5-n (propuestas originales; ver §7 bis)

| Id | Decisión | Recomendación | Alternativa descartada |
|---|---|---|---|
| D-M5-1 | Forma del primer corte | Pasillo longitudinal (vía → fondo) que parte el piso en dos franjas, misma posición en todos los pisos; después subdivisión recursiva. Garantiza que casi todo recinto toque circulación. | Subdivisión libre del piso con el pasillo como un recinto más: rara vez conecta los dormitorios. Pasillo transversal: se prueba en la v2 para lotes anchos. |
| D-M5-2 | Medida de `rect_m` | A ejes de muro; `area_m2` es el área del rectángulo y se compara con el área del 04 (que es útil). Los muros se miden aparte (`muros_pct`). | Rectángulos a cara interior con muros explícitos: obliga a resolver juntas y espesores en la v1. |
| D-M5-3 | Huella por piso | Ancho completo del polígono, largo mínimo, anclada a la vía; el piso `k` dentro del `k-1`. | Huella centrada o anclada al fondo: retrasa el garaje y la entrada respecto de la vía. |
| D-M5-4 | Escalera | Fija en el piso 1 en pocas posiciones candidatas junto al pasillo, copiada en todos los pisos; formas de `formas_escalera`. | Resolver cada piso por separado y alinear después: no garantiza la misma posición. |
| D-M5-5 | Comunicación | Muro compartido ≥ `puerta_min_m` con circulación, o con relación `directa`, o con fila en `vinculos`; un propio solo se atraviesa hacia su `directa`; nunca por `negativa`. | Comunicar cualquier par adyacente: daría dormitorios de paso. |
| D-M5-6 | Tolerancia de área | max(10 %, 0,72 m²): con celdas de 0,6 m un closet de 1,2 m² no tiene rectángulo a ±10 %. | Solo 10 %: obliga a una grilla más fina para los closets. |
| D-M5-7 | Plantas por variante | Una (`-d1`, la de mayor puntaje). Variantes sin planta válida van a `sin_planta` con el conteo de fallas; la corrida no falla. Si ninguna variante tiene planta, advertencia. | Varias por variante: multiplica la salida antes de tener evaluación (módulo 7). |
| D-M5-8 | Alcance v1 | Sin `01_sitio.yaml` (una sola plataforma), sin SVG, solo polígonos rectangulares. | Esperar el módulo 1. |
| D-M5-9 | Dependencias | Ni numpy ni shapely (justificado en §4); networkx (ya está) para conexión y recorridos. | numpy para la matriz booleana del PDF. |
| D-M5-10 | Vigencia | El 04 contra el 03, el 02 y el catálogo actuales; el 03 contra el 02 y el catálogo. `--aceptar-desactualizado`. | Revisar también brief, factores y alternativas: el 05 no los lee. |
| D-M5-11 | Determinismo | Semilla = primeros 8 hex de `sha256(id de la variante)`; nada de azar global. Salida byte a byte igual con `--generado`. | Semilla global: una variante nueva cambiaría las demás. |
| D-M5-12 | Sobrante de grilla | Menos de una celda por lado queda sin usar. | Celdas de borde de otro tamaño. |
| D-M5-13 | Fusionados | Toman `exige_fachada` de cualquiera de sus partes (`cubre` del cambio) y la mayor `proporcion_max` de ellas; un vínculo de una parte vale para el fusionado. | Exigir filas propias en `distribucion.yaml` para cada fusión: duplicaría `alternativas.yaml`. |
| D-M5-14 | Circulación | v1: el pasillo entero de la vía al fondo de la huella; networkx mide caminos y conexión. v2: recortarlo a los caminos más cortos sobre la grilla y ceder lo que sobra. | Tallar el pasillo celda a celda dentro de los recintos: rompe los rectángulos. |
| D-M5-15 | Negativas | Penalización en el puntaje (PDF), no regla dura. | Regla dura: vaciaría plantas por un medio baño junto al comedor. |

## 8. Criterios verificables M5-n (estilo `doc/meta_v1.md`)

| Id | Criterio |
|---|---|
| M5-1 | Con el ejemplo (`familia_tipo`, lote de 12,2 × 19,8 m edificables), cada programa del 04 tiene al menos una planta válida (PDF: «al menos una planta sin solapes, dentro del polígono y con todos los recintos conectados»). |
| M5-2 | `dentro`: todo rectángulo de toda planta del 05 está dentro del polígono de su piso, y la huella del piso `k` dentro de la del `k-1`. |
| M5-3 | `solape`: ningún par de rectángulos del mismo piso se solapa. |
| M5-4 | `conexion`: todo recinto se alcanza desde la entrada sin atravesar un recinto propio salvo hacia su `directa`. |
| M5-5 | `area`, `lado_min`, `proporcion` y `fachada` se cumplen en todos los recintos de toda planta del 05. |
| M5-6 | `escalera`: mismo `rect_m` en todos los pisos y de una forma admitida. |
| M5-7 | `medido` se puede recalcular desde la planta y coincide (muros, circulación y directas). |
| M5-8 | Una entrada vieja (04 o 03) da código 2 con la clave `meta.entradas.<nombre>.sha256_12`; con `--aceptar-desactualizado` sale y lo deja en `advertencias`. |
| M5-9 | `distribucion.yaml` inválido (id desconocido, vínculo en un par `negativa`, pesos sin suma, forma inexistente) da todas las fallas juntas. |
| M5-10 | Dos corridas con el mismo `--generado` dan el mismo archivo byte a byte. |
| M5-11 | El 03, el 04 y `catalogo_espacios.yaml` no cambian; las 398 pruebas anteriores pasan. |
| M5-12 | Cada regla dura tiene una prueba que la rompe a propósito sobre una planta válida y obtiene su clave. |

## 9. Plan de pruebas (`tests/m5_distribucion/`)

- `test_m5_reglas.py`: una prueba por regla dura (§5): se toma una planta válida del ejemplo y se la rompe
  (mover un recinto fuera, solapar dos, quitar el pasillo, achicar un recinto, estirarlo, alejarlo de la fachada,
  mover la escalera de un piso, borrar un recinto); cada una espera su clave y la planta original no tiene fallas.
- `test_m5_ejemplo.py`: M5-1 (familia tipo en el lote del ejemplo: al menos una planta por programa), M5-2 a M5-7
  sobre todas las plantas del 05 generado, M5-10 (byte a byte).
- `test_m5_validacion.py`: M5-9 (`distribucion.yaml` roto) y polígono no rectangular.
- `test_m5_aplicacion.py`: CLI y caso de uso con `AlmacenLocal` en una carpeta temporal, M5-8 (vigencia), código
  2 sin escribir nada cuando falla.
- `test_m5_geometria.py`: muro compartido, solape y subdivisión (áreas proporcionales y en la grilla).

## 9 bis. Implementación v1 (2026-12-09): lo que cambió respecto de §4

Al implementar, la subdivisión recursiva por bisección (cortar en dos grupos de área parecida) daba formas
inviables en franjas de 3,6 a 7,2 m: ningún intento cumplía las reglas. Se cambió por un **árbol de cortes de dos
niveles** (filas a lo largo de la franja y recintos a lo ancho de cada fila), que es la misma idea con cortes
elegidos por el grafo y por las medidas:

- **Filas de tamaño exacto** (`geometria.empacar`): cada fila es, en este orden, el recinto solo, un anfitrión con
  una pila de satélites, hasta 3 recintos lado a lado, el recinto con una pila de 1 o 2 de los siguientes, o una
  fila parcial cuyo sobrante (hacia el pasillo) es circulación. Las filas se estiran de a una celda para cerrar
  huecos. El largo de la franja sale del empaque (no se escala).
- **Satélites** (< 3 m², sin fachada: closets, despensa, cuarto de máquinas) van pegados a su anfitrión (el vecino
  comunicable más grande, primero uno atravesable) y se mueven con él.
- **Escalera** contra el muro exterior de su franja, con un descanso de circulación hacia el pasillo.
- **Reparto en franjas** por avance o por zonas (servicio con el garaje; entrada y privado en la otra), más un
  equilibrio que pasa recintos de la franja larga a la corta.
- **Búsqueda local** en lugar de reinicios: se prueba cada combinación (pasillo × franja social × escalera ×
  reparto) con el orden inicial y después se perturba el orden de los mejores 8 estados; se acepta si no empeora
  (reglas duras, reglas de forma, huella, puntaje). `intentos: 120` por variante (unos 8 s el ejemplo).
- **Si la huella aprieta** (`huella_max_m2`), el generador apunta a recintos hasta 7 % más chicos, dentro de la
  tolerancia.

Decisiones nuevas (pendientes de aprobación):

| Id | Decisión | Recomendación |
|---|---|---|
| D-M5-17 | Muro compartido mínimo para comunicar | El menor entre `puerta_min_m` y el lado corto del recinto más chico: un closet de 0,6 m abre en todo su frente. Sin esto ningún closet se comunicaba. |
| D-M5-18 | Área de referencia en la grilla | Si el menor cuadrado de la grilla con el lado mínimo es mayor que el área del 04, se compara contra él (una entrada de 2,5 m² con lado 1,5 m no tiene rectángulo de celdas de 0,6 m menor que 1,8 × 1,8 = 3,24 m²). |
| D-M5-19 | Área de la escalera | No se compara con el área del 04: la fija su forma (una U de 2,4 × 3,6 m mide 8,64 m² aunque el 03 diga 5,5). |

## 10. Arquitectura y archivos

Igual que m3 y m4: adaptador CLI (`__main__.py`), caso de uso `aplicacion.ejecutar(almacen, proyecto, generado,
aceptar_desactualizado=False)` y núcleo puro. Reutiliza `comun/` (`Almacen`, `leer_archivos`, `perfil_de`,
`ruta_perfil`, `entradas_desde`, `fallas_de_vigencia`, `envolvente.validar_envolvente`, `catalogo.validar_catalogo`,
`esquemas`, `yaml_io`).

| Archivo | Qué hace |
|---|---|
| `__main__.py` | CLI: `python -m programa_34.m5_distribucion proyectos/<id> [--raiz] [--generado] [--aceptar-desactualizado]` |
| `aplicacion.py` | Lee las 5 entradas por el almacén, valida, llama al núcleo y escribe `05_plantas.yaml` |
| `validacion.py` | `distribucion.yaml`, variantes del 04, polígonos rectangulares y vigencia |
| `geometria.py` | Rectángulos (celdas o metros): solape, contención, muro compartido, bordes |
| `empaque.py` | `repartir` y `empacar`: filas de una franja (árbol de cortes de dos niveles) |
| `zonificacion.py` | Objetivo vía–fondo, orden guiado por el grafo, satélites y suite, perturbación, semilla |
| `generador.py` | Huella, pasillo, escalera, reparto en franjas, franja social, equilibrio y búsqueda |
| `reglas.py` | Reglas duras (§5) sobre una planta en metros |
| `metricas.py` | Puntaje y `medido` (§6) |
| `salida.py` | Arma `plantas@1` |

`comun/esquemas.py` suma `DISTRIBUCION = "distribucion@1"` y `PLANTAS = "plantas@1"`.

## 11. Crítica del diseño (etapa 2, 2026-12-09)

Los subagentes `critico-arquitectonico` y `critico-codigo` de `.claude/agents/` no estaban registrados en la sesión;
se lanzaron como agentes generales con la definición de cada archivo como rol (mismas reglas: solo lectura).

**Notas: arquitectura 7/10, código 7/10.**

Aplicado (sin ampliar el alcance):
1. **Franja social trasera** (arquitectura, cambio 1; modifica D-M5-1): cuando hay recintos sociales con vínculo
   `abierto` entre sí y objetivo `t` hacia el fondo (o la vía, con `social_hacia: via`), el primer corte es
   transversal: una franja de ancho completo para lo social y, delante, pasillo + dos franjas. El pasillo va de la
   vía hasta la franja social y la toca. La búsqueda prueba con y sin franja social; gana el puntaje.
2. **Regla dura `envolvente`**: huella ≤ `huella_max_m2`, construida computable ≤ `area_construible_m2`, pisos ≤
   `pisos_max`.
3. **Comunicación más estricta** (modifica D-M5-5): dentro de un propio solo se sigue por `directa` hacia no propios;
   el garaje nunca es intermedio.
4. **Datos:** escalera en U de 2,4 × 3,6; baños con proporción 2,5; `cocina: exige_fachada: false`; citas de norma
   corregidas (R310 egreso en dormitorios; criterio en lo social); `puerta_min_m` aclarado; `intentos: 120` como
   presupuesto total por variante.
5. **`social_hacia: lateral`**: los recintos sociales prefieren la franja sin garaje y la métrica `fachadas` solo
   cuenta como lateral un borde que el garaje no toca.
6. **Contrato `plantas@1`** (código): `adyacencias` con vínculo (`null` = adyacentes sin comunicar); `circulacion`
   con `id`; sin `pasillo` (se deduce de `rects_m`); `evaluacion` solo con `puntaje` y `compacidad` (lo demás está
   en `medido`, sin duplicar). Ejes y lado de la vía definidos (D-M5-16).
7. **Vigencia en una llamada** (código): el 04 contra el 03, el 02 y el catálogo.
8. **`lado_min` sin tolerancia de media celda** (código: un 3,1 m pasaba con mínimo 3,4).
9. **Vínculos de fusionados:** si las partes tienen vínculos distintos con un vecino, gana el más restrictivo
   (puerta > vano > abierto).
10. **Rendimiento** (código: estimó 65–110 s con 40 intentos por combinación): `intentos` es el presupuesto total
    por variante; las reglas baratas se revisan antes que la conexión y las métricas solo para las válidas. Meta:
    el ejemplo en menos de 10 s.

No aplicado (queda pendiente):
- Una sola geometría en celdas con un modelo `Planta` inmutable (código, cambio 1). La v1 usa **una** función por
  predicado (`geometria.py`) para celdas y metros, con `EPS = 1 mm`; la salida se redondea a 3 decimales. La falla
  `grilla` (coordenada fuera de la grilla en una planta editada a mano) queda para la v2.
- Mover a `comun/` la validación de espacios y relaciones del módulo 4 para reutilizarla (código): tocaría el
  módulo 4; la v1 valida lo mínimo que el 05 consume.
- Segmento `[x1, y1, x2, y2]` de cada adyacencia (para el módulo 6): se deduce de los dos `rect_m`.
- `tolerancia_area_min_m2` expresada en celdas.

Decisión nueva: **D-M5-16** (pendiente de aprobación): la vía es el lado de `y` mínima del polígono, porque
`envolvente@1` no lo declara. Cuando exista el módulo 1, el 02 debería decirlo.

## 12. Crítica de la v1 y correcciones (etapa 4, 2026-12-09)

Primera ronda sobre el commit `146e1f8`: **arquitectura 5/10, código 6/10.** Lo que bajaba la nota y cómo se
corrigió:

| Hallazgo | Corrección |
|---|---|
| Suite partida (baño y vestier abriendo al pasillo, lejos del dormitorio) | Dato `en_suite: dorm_principal` en baño principal y vestier; regla `suite`; la suite viaja con su dormitorio en el orden y en el equilibrio de franjas |
| Dormitorio al que se entra por el baño | Un habitable propio solo se alcanza desde circulación o algo atravesable (habitables: `habitable: true` del catálogo) |
| Escalera sin descanso de llegada; recintos que «abrían» al tramo | La escalera solo comunica por su lado corto con la circulación; regla de descanso; la v1 solo admite la U (`formas: [u]`) |
| Huella siempre de todo el ancho; construida +69 % frente al 04 | Ancho de huella entre el del polígono y 4,8 m menos; la planta alta puede perder hasta 2,4 m en la franja sin escalera; regla `construida` |
| Circulación del 32 % mezclando pasillo y huecos; franjas de 0,6 m | `circulacion_pct` sobre la huella sin garaje y `sobrante_pct` aparte; la circulación más angosta que la norma no comunica; las filas parciales dejan huecos de al menos 0,91 m por lado (o meten 1–2 recintos más) |
| Entrada lateral, detrás de la escalera | `fachada_04: true` en entrada y garaje; la escalera nunca en la fila de la vía |
| Búsqueda que solo probaba las primeras 120 combinaciones, sin búsqueda local en 2 pisos | Muestra repartida de la mitad del presupuesto y búsqueda local con el resto; el contador de intentos es el real |
| Circulación aislada que pasaba la regla `conexion` | Un nodo por rectángulo de circulación (prueba de la isla) |
| Equilibrio de franjas que separaba satélites de su anfitrión | Se mueven bloques (anfitrión con satélites o suite) |
| `generador.py` y `geometria.empacar` muy grandes; código muerto | `empaque.py` y `zonificacion.py` aparte; fuera `subdividir`, `con_conexion`, el `ok` descartado y la forma de escalera fija en el código |
| 13 s y 45 s con cProfile | Memoria de filas compartida por variante y `repartir` fuera de los bucles: 120 intentos en ~5 s; se subió el presupuesto a 300 (~20 s el ejemplo) |
| Pruebas que faltaban | Isla de circulación, suite, descanso, forma no admitida, huella fuera de la de abajo, cada tope de la envolvente, `construida`, id repetido, garaje no intermedio, `fachada_04`, otro `PYTHONHASHSEED` en subproceso, camino `sin_planta` |

Decisiones nuevas (**pendientes de aprobación**):

| Id | Decisión | Recomendación |
|---|---|---|
| D-M5-20 | Regla `construida` | Suma de huellas ≤ construida del 04 + `tolerancia_construida_pct`. El crítico pidió 15 %; la v1 usa **25 %** porque la U (8,64 m² contra 5,5 del 03, en cada piso) y el redondeo de lo chico a la grilla ya suman ~10 %. Con 15 % quedan 4 plantas de 30. |
| D-M5-21 | `fachada_04` | Dato por tipo: la fachada que el 04 asignó (implantación) es regla dura. En California: entrada y garaje. |
| D-M5-22 | Escalera | Solo la U en la v1 (arranca y llega por el mismo lado corto, con descanso hacia el pasillo). La recta necesita descansos en los dos extremos, que la v1 no dibuja. |
| D-M5-23 | `en_suite` | Dato por tipo (baño principal y vestier → dormitorio principal): se comunican solo con su dueño. |

Resultado tras las correcciones (ejemplo, `intentos: 300`): ver `doc/handoff_siguiente.md` y la segunda ronda de
críticos más abajo.

## 13. Segunda ronda de críticos (commit `e996f7d`) y correcciones

**Notas: arquitectura 6/10 (antes 5), código 7/10 (antes 6).**

Aplicado después de la segunda ronda (commits `be3294a` y `6a23e40`):
- **Descanso por norma** (IRC R311.7.6): un lado corto de la escalera tiene que quedar cubierto entero por
  circulación de ≥ 0,91 m o por un recinto con vínculo con ella (la entrada). Prueba con un closet que tapa el descanso.
- **Entrada–escalera y loft–escalera**: la escalera se comunica por su lado corto con la circulación o con un recinto
  con vínculo (ya no hay contradicción con `vinculos`).
- **Sobrante fuera de la circulación**: lo más angosto que 0,91 m se suma al recinto que comparte su lado entero si
  sigue cumpliendo área y proporción; lo demás sale como `pisos.N.sobrante` (cambio aditivo de `plantas@1`).
- `medido.construida_exceso_pct` frente a la construida del 04.
- **Directas de servicio**: la despensa va con la cocina en la franja social; el servicio sigue a su vecino directo
  (mudroom detrás del garaje) y lo unido a un acceso de la vía va detrás de él; el equilibrio de franjas cuesta 2 celdas
  por relación directa que corta.
- **Búsqueda monótona**: las combinaciones se barajan una vez y se toma un prefijo (con más presupuesto se exploran
  las mismas y más). Se probó generar anchos y recortes solo cuando hacen falta: empeoró (13 plantas) y se descartó.
- **Escalera por `vertical`** (no por `zona`), `pisos.*.construida_m2` validado, ajuste de áreas acotado por la
  tolerancia, sin el default muerto de `tolerancia_construida_pct`, sin `planta_cerca` ni la condición `rel(o, o)`.

No aplicado (pendiente): pasillos dobles (bolsillos de circulación junto al pasillo), `obligatorio: true` en
`vinculos` (garaje–mudroom, cocina–comedor como regla), precalcular `_afinidad` y `exige_fachada` en el `Contexto`
(~10 % del tiempo), prueba de que más intentos no bajan el puntaje, `generador.py` aún grande (`_piso` ~75 líneas).

## 14. Tercera ronda (commit `c22f9c6`) y lo último aplicado

**Notas: arquitectura 6/10, código 7/10.**

- **Arquitectura (6):** acierta el descanso (lado corto cubierto entero), la entrada–escalera y la escalera por
  `vertical`. Lo que sigue pesando:
  - la casa sale 15–25 % más grande que la construida del 04 y el excedente es pasillo (circulación 28 % de media);
  - el núcleo social se parte cuando no hay franja social;
  - `apilar` y la fachada del dormitorio principal se cumplen poco;
  - la tolerancia absoluta de 0,72 m² deja recintos chicos a −20 % o +44 % (la D-M5-6, por aprobar).
  Para 8 pide: construida ≤ 04 + 10 %, directas obligatorias (cocina–comedor–familiar, garaje–mudroom, despensa–cocina,
  con 2,4 m de contacto si el vínculo es `abierto`), penalizar más `apilar` y `fachadas`, y planta para 24 de 30
  variantes.
- **Código (7):** pide pruebas de `_absorber`, absorción por tramos, fondo mínimo del descanso, bajar de 10 s y
  documentar la monotonía de la búsqueda.

Aplicado después (commits `8c68647` y `1acb84c`):
- advertencia en `advertencias` cuando una planta construye más de 15 % sobre el 04 (hoy 9 de 16);
- `empaque.absorber`: el sobrante se parte en los tramos que comparte entero cada vecino y cada tramo se suma a ese
  vecino si cabe; la escalera y los húmedos de `apilar` no crecen; con prueba;
- el descanso que hace un recinto (la entrada) necesita fondo ≥ 0,91 m; la recta queda como `shortcut:` (no se admite
  en la v1);
- memoria de franjas, de `_afinidad` y de `exige_fachada`: el ejemplo pasa de ~22 s a **14,5 s** con 300 intentos
  (150 intentos dan 10,7 s pero 13 plantas en vez de 16; se dejó 300);
- la monotonía en el presupuesto cubre solo la fase 1 de la búsqueda (documentado en el código).

## 15. Cuarta ronda de código (commit `1acb84c`): 7,5/10

Resueltos: pruebas de `_absorber`, absorción por tramos, fondo del descanso (la recta queda como `shortcut:`) y la
monotonía documentada. Falta para 8: bajar de 10 s. Después de esa ronda, `grafo_comunicacion` ya no calcula la puerta
mínima donde no hay muro y se arma una sola vez por intento (validar y evaluar comparten el grafo): **13 s**, con la
misma salida byte a byte. Con 200 intentos serían ~9 s, pero salen 14 plantas en vez de 16; se dejó 300 (decisión para
el usuario: tiempo frente a cobertura).
