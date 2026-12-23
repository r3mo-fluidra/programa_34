# Meta v1 — calidad de las salidas de los módulos 3 y 4

Fecha: 2026-12-08. Origen: crítica arquitectónica del dry run del mismo día. En esa crítica el módulo 3 sacó 6,5 y
el módulo 4 sacó 5.

**Objetivo:** el crítico arquitectónico debe dar **m3 ≥ 9** y **m4 ≥ 8,5**. Cada criterio es verificable. Las pruebas
están en `tests/meta/test_meta_v1.py`, que corre el 00 de ejemplo y un barrido de briefs sintéticos (adultos,
hijos, mayores, vehículos, pisos, presupuesto).

## Módulo 3 (`programa@4`)

| Id | Criterio |
|---|---|
| M3-1 | Hay un solo garaje por programa, con `unidades` = plazas. Si limita la huella, lo no útil baja a su área mínima antes que lo habitable. Con el FAR o el tope del brief no se reduce, porque reducirlo no ganaría área útil (v1.1). |
| M3-2 | Todas las filas tienen la misma forma. La escalera ocupa una fila por piso, unidas por `vertical`. |
| M3-3 | Si el alcance es menor que 100 %, la advertencia dice la causa (huella, FAR o tope del brief) y los m² útiles que quedan fuera. |
| M3-4 | El área óptima del catálogo está dentro de la banda de mercado. Toda área de salida está dentro del rango aceptable (ver tabla). |
| M3-5 | Las relaciones positivas forman un grafo conexo por piso. Solo la escalera une pisos. No hay pares repetidos. |
| M3-6 | La cocina está en la zona social. |
| M3-7 | Con hijos hay sala familiar; sin hijos, sala. Siempre hay al menos un estar. Con menos de 200 m² útiles hay como mucho 2 estares. |
| M3-8 | Los closets y el mudroom son núcleo; la despensa es opcional de prioridad alta y entra desde el opt (E2-D7, aprobada 2026-12-23). |
| M3-9 | Lo que pide el brief está en los tres niveles: estudio con teletrabajo y cuarto de huéspedes con visitas (v1.1). |
| M3-10 | Medio baño solo con 2 pisos o más. Cocina atravesable. Estudio con lado convertible en dormitorio. El garaje agrupado declara el lado mínimo del rectángulo de plazas lado a lado (v1.1). |

## Módulo 4 (`variantes@5`)

| Id | Criterio |
|---|---|
| M4-1 | Cada programa del ejemplo tiene al menos 3 grafos distintos. |
| M4-2 | El ejemplo usa todas las alternativas declaradas. |
| M4-3 | Cada variante es autocontenida: trae sus `espacios` y `relaciones` con la forma de `programa@4`. |
| M4-4 | No hay campos redundantes: `rasgos` no repite `implantacion`. |
| M4-5 | Las fusiones son tipologías reales: great room, cocina-comedor, sala-comedor, planta abierta, lavandería + mudroom y suite. |
| M4-6 | Todo programa viable recibe al menos 2 grafos distintos. Si no, aparece la advertencia `sin_variedad`, que se cuenta antes de recortar a `n_max`. |
| M4-7 | Cada variante conserva un estar y todo lo que pide el núcleo del programa. Un intercambio solo quita un opcional (v1.1). |
| M4-8 | Cada programa del ejemplo tiene variedad fuera de la zona social: lavandería + mudroom, suite o una reubicación (v1.1). |
| M4-9 | D1/D8: en cada variante, las `directa` de cada piso son planares (el piso 1 también con el exterior), cada piso es conexo y garaje → cocina se cumple en 2 pasos (v2). Desde v2.1 con un oráculo propio (BFS, cota de Euler y `check_planarity` directo), sin llamar a `evaluacion.py`. |
| M4-10 | D5: todo recinto cabe (área ≥ lado²), una fusión no es un pasillo (lado ≥ √(área/2)) y la variante conserva el útil del programa (v2). |
| M4-11 | D6/D11: dos variantes de un programa quedan a una distancia ≥ `umbral` (Weisfeiler-Lehman + rasgos) (v2). |
| M4-12 | D7: cada variante trae su `evaluacion` (0 a 100). D16: la v1 de cada programa es el programa sin cambios y la v2 la alternativa de mayor puntaje (v2; v3). |
| M4-13 | D2: la entrada da a la vía y cada programa prueba al menos 2 implantaciones; la clave del grafo incluye las fachadas (v2). |
| M4-14 | D4: todo programa de 2 pisos recibe al menos una variante con una reubicación (v2). |
| M4-15 | D9: un programa casi igual a otro se reporta como `casi_igual` y no repite variantes (v2). |
| M4-16 | H1: ningún piso de una variante queda sin un espacio habitable (v2.1). |
| M4-17 | H2: lo que da al frente cabe en el ancho útil del 02 y un valor con holgura (garaje lateral) solo aparece si lado + holgura ≤ ancho; en el ejemplo, garaje siempre a la vía (v2.1). |
| M4-18 | H4: el área que libera un intercambio no deja ningún receptor por encima de la suma de los máximos de catálogo de lo que cubre (v2.1). |
| M4-19 | D13/D14: todo espacio de una unidad queda en el rango del catálogo (lo fusionado, contra la suma de sus partes) y la huella de cada piso está entre `pisos.proporcion_min` y 1 vez la del piso de abajo, salvo que el 03 ya rompa la regla (v3). |
| M4-20 | D13: el puntaje discrimina: privacidad, zonificación y equilibrio toman más de un valor en el ejemplo, y cada programa con 3 variantes o más tiene al menos 3 puntajes distintos (v3). |
| M4-21 | D15: si una parte de una fusión tenía `negativa` con un vecino (y ninguna `directa`), el fusionado sigue en `negativa` con él (v3). |
| M4-22 | D17: una variante cuyos únicos cambios son fusiones sociales tiene la misma privacidad que la v1 (v3). |
| M4-23 | D19: cada variante trae `pisos` (suma la construida del 03), `apilar` (húmedos sobre húmedos del piso de abajo) y la orientación del dormitorio principal (v3). |

## Banda de mercado (California, m²)

La tabla no depende del catálogo. El garaje se mide por plaza y la escalera por piso.

| Tipo | Óptimo (banda) | Rango aceptable |
|---|---|---|
| entrada | 3,5–6 | 2,5–8 |
| sala | 16–22 | 14–30 |
| sala_familiar | 19–26 | 16–35 |
| comedor | 11–14 | 9–18 |
| cocina | 13–18 | 9–22 |
| despensa | 2–3 | 1–5 |
| lavanderia | 4–6 | 3–7,5 |
| mudroom | 3–5 | 2,5–6 |
| cuarto_maquinas | 1,5–2 | 1–3 |
| dorm_principal | 17–22 | 13–28 |
| bano_principal | 8–11 | 5–14 |
| vestier | 4,5–7 | 2,5–9 |
| dorm | 11,5–14 | 9,3–16 |
| bano | 4,5–5,5 | 3,7–7 |
| medio_bano | 2–2,8 | 1,8–3,5 |
| escalera | 5,5–7 | 4,5–9 |
| garaje (por plaza) | 19–22,5 | 18–28 |
| estudio | 9–12 | 8–14 |
| dorm_huespedes | 11–13 | 10–16 |
| loft | 12–18 | 9–25 |
| closet_abrigos / closet_blancos | 0,8–1,2 | 0,5–1,5 |

## Estado

- **v1 (2026-12-08):** 16 pruebas. El crítico dio m3 8,5 y m4 7.
- **v1.1 (2026-12-08):** se agregaron M3-9, M3-10, M4-7 y M4-8, y se refinaron M3-1 y M4-6, tras la segunda
  crítica. `tests/meta/` tiene 21 pruebas y todas pasan. El ejemplo da 12 programas viables y 48 variantes,
  4 por programa.
- **Módulo 4 v2 (2026-12-08):** se rediseñó con networkx (decisiones D1–D11, ver abajo). Se agregaron M4-9 a M4-15.
  `tests/meta/` tiene 28 pruebas y todas pasan, también con `META_BARRIDO=completo`. Por defecto, el módulo 4
  se barre sobre 32 de los 192 briefs.
- **Módulo 4 v2.1 (2026-12-08):** correcciones de la crítica de la v2 (arquitectura 7,8, código 8,0): piso
  habitable, implantación limitada por el ancho útil del lote, puntaje sin sesgos (`banda`, `implantacion`,
  componentes no medibles en `null`), reparto de `area_a` con tope, planaridad con fachadas que no vacía un
  programa, y limpieza de código (sin `id()`, `Elegida`, `clave_topologia`). Se agregaron M4-16 a M4-18.
  `tests/meta/` tiene 31 pruebas; las del barrido llevan el marcador `lento` (`pytest -m "not lento"`).
- **Módulo 4 v3 (2026-12-08):** correcciones de la crítica de la v2.1 (arquitectura 8,0, código 8,3) con las
  decisiones D12–D16. El ejemplo vuelve a tener solo `familia_tipo` sin visitas (6 programas, 30 variantes). Se
  agregaron M4-19 a M4-23 y se cambió M4-12. `tests/meta/` tiene 36 pruebas y todas pasan, también con
  `META_BARRIDO=completo`. Primera crítica de la v3: arquitectura 8,4 y código 8,4; se aplicaron D17–D19 y las
  correcciones de código (claves de falla con sentido, `combinaciones_omitidas`, `Generacion`, tipado). Código: `alternativas/` pasa a subpaquete, tipado de `Candidato` y `Resultado`, fila
  en `descartadas` para un grafo sin implantación que quepa, `max_cambios` entero y `entradas.envolvente`
  obligatoria con `envolvente`.

## Decisiones del módulo 4 (aceptadas el 2026-12-08; D12–D19 en la v3)

| Id | Decisión |
|---|---|
| D1 | `indirecta` significa «cercano»: la planaridad se exige sobre las relaciones `directa`. |
| D2 | La implantación entra al grafo: las fachadas son nodos. Ejes: estar hacia el fondo o la vía, y garaje de frente o lateral (lateral solo si cabe con su maniobra en el ancho útil, v2.1). |
| D3 | Alternativas mixtas: lista blanca de tipologías más la regla de contigüidad (una fusión solo une recintos unidos por `directa`). |
| D4 | Reubicaciones entre pisos: dormitorio principal y huéspedes a planta baja, lavandería arriba. |
| D5 | Área: el intercambio conserva el útil, todo recinto cabe y el lado de una fusión crece con su área. El descuento por fusión es un parámetro (0). |
| D6 | Distancia = Jaccard de los subárboles Weisfeiler-Lehman + rasgos, con un umbral mínimo. |
| D7 | Puntaje de la variante: afinidad como distancia, privacidad, banda de áreas del catálogo e implantación preferida (v2.1; antes profundidad y área; en v3 ver D13). |
| D8 | Reglas duras: planaridad, conexidad por piso y recorridos. |
| D9 | Los programas casi iguales (misma topología, útil a menos del 3 %) no repiten variantes. |
| D10 | El 04 sigue autocontenido. |
| D11 | `n_max` 6, contando solo las variantes que superan el umbral. Selección por relevancia marginal máxima (MMR). |
| D12 | El ejemplo tiene solo el brief acordado, `familia_tipo`, con `visitas: 0` (v3). Las pruebas que necesitan un cuarto de huéspedes lo generan en memoria (`programa_visitas`). |
| D13 | Puntaje que discrimina (v3): `banda` pasa a regla dura; `privacidad` es el gradiente de profundidad desde el acceso; entran `zonificacion` (cada zona agrupada) y `equilibrio`. Las medidas van por área para que fusionar no cambie el puntaje por sí mismo. |
| D14 | Proporción entre pisos (v3): regla dura (huella de arriba ≤ la de abajo y ≥ `proporcion_min`, 0,35) y término `equilibrio` hacia `proporcion_objetivo` (0,75). |
| D15 | En una fusión, `negativa` gana sobre `indirecta` con un mismo vecino (v3). |
| D16 | La v1 de cada programa es el programa sin cambios; la v2, la alternativa de mayor puntaje; el resto, por MMR (v3). |
| D17 | Privacidad: la profundidad de lo social se mide en el programa del 03; fusionar lo social no la cambia (v3, tras la crítica). |
| D18 | `pisos.proporcion_min` baja a 0,25: entra la suite principal en planta baja de p2-min (v3, tras la crítica). |
| D19 | Datos para el módulo 5: `pisos` por variante, `apilar` (con `humedos` en alternativas.yaml), eje `principal_hacia` y `social_hacia: lateral` (v3, tras la crítica). |
