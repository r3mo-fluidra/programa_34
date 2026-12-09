# Módulo 4 — Variantes → `04_variantes.yaml`

**Entradas:** `proyectos/<id>/03_programa.yaml` (`programa@4` con `meta.modulo: 3`; solo los programas con
`viable: true`), `datos/perfiles/<perfil>/catalogo_espacios.yaml` (`catalogo@4`: `espacios` y `relaciones`; el mismo validador que usa el módulo 3, en `comun/catalogo.py`) y
`datos/perfiles/<perfil>/alternativas.yaml` (`alternativas@3`; ver el final), donde `<perfil>` sale del campo `perfil` del 03.

**Vigencia:** el catálogo debe ser el mismo con el que corrió el módulo 3 (se compara su `sha256_12` con
`meta.entradas.catalogo` del 03). Si cambió, la corrida falla (código 2) y pide volver a correr el módulo 3;
con `--aceptar-desactualizado` genera igual y lo deja en `advertencias`. Las alternativas viven en su propio
archivo justamente para que editarlas no deje viejo el 03.

## Uso

```bash
pip install -r requirements.txt          # pyyaml, pytest y networkx==3.6.1 (Python 3.12)
python -m programa_34.m4_variantes proyectos/ejemplo   # o, con el paquete instalado: programa34-m4 proyectos/ejemplo
python -m programa_34.m4_variantes proyectos/ejemplo --raiz . --generado 2026-12-07T00:00:00Z
python -m programa_34.m4_variantes proyectos/ejemplo --aceptar-desactualizado
python -m pytest tests/m4_variantes
```

- `--raiz`: carpeta donde está `datos/` (por defecto, la actual). La carpeta del proyecto es **relativa a
  `--raiz`** (no a la carpeta actual); una ruta absoluta debe quedar dentro de `--raiz`. Ninguna ruta puede
  salir de la raíz (`..`, rutas absolutas o `\\`), y las rutas de `meta.entradas` son siempre relativas a ella.
- `--generado`: fija `meta.generado` (para comparar corridas byte a byte).
- Si la validación falla, imprime **todos** los errores (archivo, campo y lo esperado) y sale con código 2 sin
  escribir nada. Eso incluye un archivo faltante, un YAML mal formado o no UTF-8, un `meta.esquema` de otra
  versión, un `perfil` que no es un nombre simple (`[a-z0-9_-]+`) y valores de tipo inesperado.
- La salida se escribe de forma atómica (temporal + `os.replace`): un corte no deja un archivo a medias.
- Los avisos (`advertencias` del 04) se imprimen en stderr como `aviso: ...` y no cambian el código de salida.

## Pasos

El módulo usa networkx para tres cosas: **generar** (contracción y reubicación de nodos sobre el grafo del
programa), **validar** (planaridad, conexidad y recorridos) y **elegir** (puntaje por distancias en el grafo y
diversidad por subárboles Weisfeiler-Lehman). Las decisiones D1 a D19 que lo definen están en `doc/meta_v1.md`.

1. **Programas idénticos o casi iguales.** El nodo del grafo es `"<tipo>|<área redondeada a 0,5>|<planta>"`;
   las filas de un mismo `vertical` se juntan en uno. La clave es el hash Weisfeiler-Lehman y `is_isomorphic` la
   confirma. Queda el de mayor puntaje.
   - D9: con `equivalencia_util_pct` > 0 también se agrupan los programas con la misma topología (tipos, pisos y
     relaciones, sin áreas) y útil a menos de ese %. Van a `duplicados` con `casi_igual: true` y no generan
     variantes.
2. **Alternativas** (de `alternativas.yaml`). Se combinan hasta `max_cambios`, y se aplican primero los
   intercambios, luego las reubicaciones y al final las fusiones.
   - **Fusiones:** lista blanca de tipologías.
     - D3: solo se fusionan recintos contiguos, cuyas partes forman un subgrafo conexo por `directa` en el mismo
       piso.
     - D5: el área es la suma de las partes menos `descuento_fusion_pct`, y el lado mínimo sube a
       `sqrt(área / proporcion_max_fusion)` para que no salga un pasillo.
     - D3/D15 (precedencia): una relación de las partes con un mismo vecino se resuelve directa > negativa >
       indirecta (negativa es una restricción, indirecta una preferencia: el medio baño que no abre a la cocina
       tampoco abre al great room); directa + negativa es un conflicto.
     - El fusionado `cubre` los tipos que absorbe.
   - **Intercambios:**
     - solo quitan un espacio opcional (`opcionales_elegidos`);
     - D5: el área del nuevo no baja del mínimo del catálogo ni de lado² y no sube de su máximo. Lo que sobra
       se reparte en el piso (primero su mismo grupo, luego su zona, luego el nuevo) sin que ningún receptor
       pase la suma de los máximos de catálogo de lo que cubre (`area_a`: lista en el cambio); si no cabe, se
       descarta. Así el útil se conserva sin inflar un solo espacio.
   - **Reubicaciones (D4):** llevan un tipo, y lo que va en su misma planta (`misma_planta_que`), a otro piso
     si cabe en la capacidad útil de ese piso. `requiere_en_planta` es una condición (lavandería arriba solo con
     el dormitorio principal arriba): si no se cumple, la reubicación no aplica y no se reporta. Lo mismo una
     alternativa que deja de aplicar dentro de una combinación. Las relaciones se rehacen con el catálogo en el piso nuevo. Una
     fusión que sola cruza pisos se prueba combinada con la reubicación que la junta.
   - Ninguna alternativa deja sin cumplir un `requiere`, un `misma_planta_que` o un `grupo` (p. ej. sin estar).
3. **Evaluación de cada grafo** (`evaluacion.py`).
   - **Reglas duras (D1/D8/D13/D14).** Una variante se descarta si rompe una regla que el programa base cumplía
     (si el base ya la rompe, queda una advertencia). En las reglas medibles (banda y pisos) también se descarta
     si la empeora: cuenta cuánto se pasa del límite (m² fuera del rango, o la proporción de más o de menos) y,
     si la variante se pasa más que el base, el motivo dice «empeora la falla que ya tenía el programa base»:
     - las `directa` de cada piso forman un grafo planar (D1: `indirecta` es «cercano», con un recinto de paso
       que dibuja el módulo 5);
     - cada piso es conexo por relaciones positivas;
     - cada piso conserva un espacio habitable (una reubicación no deja un piso solo con escalera y baños);
     - los `recorridos` se cumplen por puertas, por ejemplo garaje → cocina en 2 pasos;
     - D13: cada espacio de una unidad tiene el área dentro del rango del catálogo (un fusionado, contra la
       suma de los rangos de sus partes);
     - D14: la huella de cada piso (todos sus espacios, también el garaje que sostiene el de arriba) no pasa la
       del piso de abajo ni baja de `pisos.proporcion_min` de ella: bajar el dormitorio principal no deja un
       cuarto suelto arriba.
     - Una combinación que rompe las mismas reglas que una de sus alternativas sola no tiene fila propia en
       `descartadas`: se cuenta en `combinaciones_omitidas` de la fila de esa alternativa.
   - **Puntaje (D7/D13), de 0 a 100:**
     - `afinidad`: fracción, ponderada por `valor_relacion`, de las relaciones del catálogo que se cumplen como
       distancia en el grafo (directa 1 paso, indirecta 2). Los pares internos de una fusión no cuentan:
       fusionar no se premia por sí mismo;
     - `privacidad`: gradiente de profundidad (sintaxis espacial). Fracción de los pares (social, privado),
       ponderados por el área de los dos, en que el privado queda más lejos del acceso que el social, en pasos
       por el grafo de requisitos (empate = medio). D17: lo social se mide una vez en el programa del 03, así que
       fusionar lo social no la mueve; bajar el dormitorio principal sí (lo acerca al acceso);
     - `zonificacion`: en cada piso, la fracción del área de cada zona (social, servicio, privado) que queda en
       su mayor grupo conexo. Una lavandería que sube sola a los dormitorios queda suelta del servicio;
     - `equilibrio` (D14): cercanía de la proporción entre pisos a `pisos.proporcion_objetivo`
       (1 - |proporción - objetivo| / objetivo); `null` con un piso;
     - `implantacion`: preferencia media de los valores de los ejes (`preferencia` en `alternativas.yaml`).
     - Los pesos están en `puntaje`. Un componente que no se puede medir vale `null` y el puntaje se renormaliza
       con los demás. Las medidas por área hacen que una fusión (que conserva el área) solo cambie el puntaje si
       cambia una distancia.
4. **Implantación en el grafo (D2).** Las fachadas del lote son nodos. `fijas` une un tipo con una fachada
   (`entrada: via`) y cada eje une el mayor espacio del piso 1 que cubre un tipo o grupo (`estar`, `garaje`)
   con una de sus fachadas. Con el exterior incluido, el piso 1 tiene que seguir siendo planar (si alguna
   implantación del programa base lo es; si no, queda una advertencia en vez de vaciar el programa).
   - D19: un eje puede unir un espacio de un piso alto (`principal_hacia`: la ventana del dormitorio principal,
     en el piso donde esté). Lo de un piso alto no cuenta para el frente ni para la planaridad del piso 1.
   - Con el `ancho_util_m` de `02_envolvente.yaml` (H2): la suma de los lados mínimos de lo que da al `frente`
     no pasa el ancho útil, y un valor con `holgura_m` (garaje lateral: 7,3 m de maniobra) exige lado +
     holgura ≤ ancho útil. En el lote del ejemplo (12,2 m) el garaje de 2 autos nunca va lateral; uno de 1 auto sí cabe.
5. **Deduplicación global** (misma clave, mismas fachadas e isomorfo; gana el de menos cambios) y **selección
   (D6, D11).**
   - D16: la v1 es siempre el programa del 03 sin cambios (en su implantación de mayor puntaje), como
     referencia; la v2 es la alternativa con cambios de mayor puntaje. Si el base no tiene candidatos, se empieza
     por el de mayor puntaje.
   - Desde ahí se agrega por relevancia marginal máxima (MMR):
     `(1 - peso_diversidad) × puntaje/100 + peso_diversidad × distancia mínima`.
   - Solo entran los candidatos a una distancia mayor o igual a `umbral` de todos los elegidos.
   - Distancia = 1 - Jaccard de los subárboles Weisfeiler-Lehman (sin áreas) + `peso_rasgos` × rasgos distintos
     (alternativas e implantación).
   - Hasta `n_max` por programa: un programa puede recibir menos.
   - `sin_variedad` avisa si un programa no tiene otro grafo que el base.

## Arquitectura

Tres capas, igual que el módulo 3:

1. **Adaptador** (`__main__.py`): arma un `AlmacenLocal` sobre `--raiz`, pone la hora en `generado` e imprime
   el resumen. Un handler de Lambda haría lo mismo con un almacén de S3 (`programa_34/comun/almacen.py`).
2. **Caso de uso** (`aplicacion.py`): `ejecutar(almacen, proyecto, generado)` lee `03_programa.yaml`,
   `02_envolvente.yaml` (la misma del módulo 3; se revisa su vigencia) y el catálogo de su perfil por el almacén, calcula los `sha256_12`, llama al núcleo y escribe `04_variantes.yaml`.
3. **Núcleo** (el resto): recibe dicts y devuelve dicts, de forma determinista y sin I/O. No conoce ids de espacios.

| Archivo | Qué hace |
|---|---|
| `__main__.py` | CLI: almacén local, hora actual y resumen impreso |
| `aplicacion.py` | `ejecutar(almacen, proyecto, generado)` por el puerto `Almacen` |
| `validacion.py` | Valida 03_programa.yaml, el catálogo, `alternativas.yaml` y el ancho útil de la envolvente (esquemas, perfil, vigencia del catálogo y la envolvente); junta todos los errores |
| `modelos.py` | Dataclasses inmutables (Programa, Espacio, Planta, TipoCatalogo, Fusion, Intercambio, Alternativas) y ayudas de planta (`pisos_de`, `texto_planta`, `planta_yaml`, `id_variante`) |
| `grafo.py` | Programa → `networkx.Graph`, `topologia`, `con_fachadas`, `clave_grafo`, `clave_topologia`, confirmación isomorfa |
| `alternativas/` | Subpaquete: `estado` (Estado, Aplicada, Descarte, GrafoVariante), `fusiones`, `intercambios`, `reubicaciones`, `comprobaciones` (útil, dependencias, grupos) y `combinaciones` (`grafos_de_programa`, con `cambios` y `descartadas`) |
| `evaluacion.py` | networkx: planaridad, conexidad, piso habitable, recorridos, banda, proporción entre pisos, afinidad, privacidad, zonificación, equilibrio y huella Weisfeiler-Lehman |
| `implantacion.py` | Fachadas del lote como nodos: `opciones` (ejes × valores que caben en el ancho útil) con su preferencia |
| `candidatos.py` | `Candidato` y `candidatos_de_programa`: grafos válidos × implantaciones válidas, con su evaluación (un grafo sin implantación que quepa va a `descartadas`) |
| `seleccion.py` | Deduplicación de programas (también casi iguales) y de candidatos; selección MMR con umbral |
| `motor.py` | `generar(programas, catalogo)` (pasos 1 a 4, devuelve `Elegida(candidato, id, clave)` por programa) y `generar_variantes(programa_yaml, catalogo, alternativas, generado, entradas, aceptar_desactualizado=False, envolvente=None) -> dict` |
| `salida.py` | Arma `04_variantes.yaml` (`variantes@5`) |

## Salida (`variantes@5`)

```yaml
meta: {esquema: variantes@5, modulo: 4, generado, entradas: {programa, envolvente, catalogo, alternativas}}
perfil, resumen: {programas, candidatos, variantes, duplicados, descartadas}
advertencias: []        # 03 sin viables, desactualizado aceptado, regla que el 03 ya rompe, sin_variedad
variantes:              # por programa (puntaje_programa descendente); dentro, en orden de selección (v1 = sin cambios)
- id: <programa>-vN
  programa, clave_grafo (incluye fachadas), clave_topologia (sin áreas: misma distribución a otra escala)
  puntaje_programa
  evaluacion: {puntaje, afinidad, privacidad, zonificacion, equilibrio, implantacion}   # componentes 0 a 1 o null
  cambios:              # en el orden en que se aplicaron; cada fila empieza con `alternativa`
  - {alternativa, intercambiar, por, area_m2, planta, area_a?: [{espacio, area_m2}, ...]}
  - {alternativa: <tipo>@planta<n>, reubicar: [ids], a_planta}
  - {alternativa, fusionar: [ids], en, area_m2, planta, cubre: [tipos]}
  implantacion: {<eje>: <fachada> | null}
  fachadas: [[<id del espacio>, <fachada>], ...]
  pisos: {<piso>: {util_m2, no_util_m2, muros_y_circulacion_m2, construida_m2}}   # con factor_util del 03 (D19)
  apilar: [{arriba: <id húmedo>, abajo: [<ids húmedos del piso de abajo>]}]        # montantes posibles (D19)
  espacios: [...]       # filas con la forma de programa@4, ya con los cambios aplicados
  relaciones: [...]
duplicados:             # {programa, igual_a[, casi_igual, diferencia_util_pct]} o {variante_candidata, igual_a, igual_a_variante}
descartadas:            # {programa, alternativa, motivo[, combinaciones_omitidas]}
```

Cambios de `variantes@4` a `variantes@5` (m4 v3, decisiones D12–D16):
- `evaluacion`: sale `banda` (pasa a regla dura) y entran `zonificacion` y `equilibrio`; `privacidad` se mide
  como gradiente de profundidad;
- la v1 de cada programa es el programa sin cambios;
- campos nuevos `pisos` y `apilar` (D19); `fachadas` puede unir el dormitorio principal de un piso alto;
- el 03 debe traer `factor_util` en cada programa viable;
- en una fusión, `negativa` gana sobre `indirecta` con un mismo vecino;
- `descartadas` gana filas por proporción entre pisos, por área fuera de rango y por grafos sin implantación que
  quepa; las combinaciones ya explicadas por una alternativa sola se cuentan en su `combinaciones_omitidas`.

Cambios de `variantes@3` a `variantes@4` (meta v2):
- `evaluacion`, `fachadas` y la reubicación en `cambios`;
- `area_a` en los intercambios;
- `clave_grafo` con fachadas;
- `casi_igual` en `duplicados`;
- se quita `rasgos`.

Ajustes v2.1 (mismo esquema, tras la crítica de la v2): `evaluacion` cambia sus componentes (`banda` e
`implantacion` en lugar de `area` y profundidades), `area_a` pasa a lista, se agrega `clave_topologia` y la
envolvente entra en `meta.entradas`.

Cambios de `alternativas@2` a `alternativas@3`:
- campo nuevo `pisos: {proporcion_min, proporcion_objetivo}` (D14; `proporcion_min` 0,25 en california, D18);
- campo nuevo `humedos` (tipos con agua, D19); en california, ejes `principal_hacia` y `social_hacia: lateral`;
- `puntaje` acepta `afinidad`, `privacidad`, `zonificacion`, `equilibrio` e `implantacion` (sale `banda`);
- `max_cambios` debe ser entero.
- Con `envolvente`, el núcleo exige `entradas.envolvente` (para revisar su vigencia).

Cambios de `alternativas@1` a `alternativas@2`:
- campos nuevos: `max_cambios`, `descuento_fusion_pct`, `proporcion_max_fusion`, `equivalencia_util_pct`,
  `reubicaciones`, `recorridos`, `diversidad` y `puntaje`;
- `implantacion` pasa a `{fachadas, fijas, ejes}`;
- el eje `escalera` sale: la posición de la escalera la resuelve el módulo 5.
