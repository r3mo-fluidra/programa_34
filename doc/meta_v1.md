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
| M3-8 | La despensa, los closets y el mudroom son núcleo. |
| M3-9 | Lo que pide el brief está en los tres niveles: estudio con teletrabajo y cuarto de huéspedes con visitas (v1.1). |
| M3-10 | Medio baño solo con 2 pisos o más. Cocina atravesable. Estudio con lado convertible en dormitorio. El garaje agrupado declara el lado mínimo del rectángulo de plazas lado a lado (v1.1). |

## Módulo 4 (`variantes@3`)

| Id | Criterio |
|---|---|
| M4-1 | Cada programa del ejemplo tiene al menos 3 grafos distintos. |
| M4-2 | El ejemplo usa todas las alternativas declaradas. |
| M4-3 | Cada variante es autocontenida: trae sus `espacios` y `relaciones` con la forma de `programa@4`. |
| M4-4 | No hay campos redundantes: `rasgos` no repite `implantacion`. |
| M4-5 | Las fusiones son tipologías reales: great room, cocina-comedor, sala-comedor, planta abierta, lavandería + mudroom y suite. |
| M4-6 | Todo programa viable recibe al menos 2 grafos distintos. Si no, aparece la advertencia `sin_variedad`, que se cuenta antes de recortar a `n_max`. |
| M4-7 | Cada variante conserva un estar y todo lo que pide el núcleo del programa. Un intercambio solo quita un opcional (v1.1). |
| M4-8 | Cada programa del ejemplo tiene variedad fuera de la zona social: la fusión lavandería + mudroom o la suite (v1.1). |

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
