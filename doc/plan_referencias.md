# Plan: plantas de referencia, reglas generales y mutación min → opt → max

Aprobado por el usuario el 2026-12-23 (E0). Imágenes en `proyectos/ejemplo/insumos/referencias/R01–R13`.

## Objetivo

1. Generar plantas parecidas a las referencias para min, opt y max (1 y 2 pisos).
2. Usar la comparación como diagnóstico: reglas que las referencias cumplen y no aplicamos, y conflictos entre las
   nuestras.
3. Mutación: el min es la base; opt y max crecen sobre ella sin rehacerla.
4. Primero revisar cada módulo contra las reglas generales (E1), luego ajustar.

Decisiones de E0: lista G1–G16 aprobada; mutación solo hacia arriba (min → opt → max); E1 sobre m3, m4, m5 y m7 con
pasada corta por m1, m2 y m6, con los críticos.

## Referencias

| # | Pisos | Ancho × fondo | Esqueleto |
|---|---|---|---|
| R01 | 1 | ~6,4 × 9 m (55 m²) | dos bandas de 3,0: privado (dorm–baño–dorm) y social lineal; sin pasillo |
| R02 | 1 | 8,5 × 21,3 m | garaje al frente; detrás banda social lineal (4,4) y banda privada (3,8) con servicio junto al garaje |
| R03 | 1 | 10 × 8 m | ejes 4/3/3 × 3/2/3; social de 4 m; banda central de 2 m de pasillo; húmedos en fila trasera |
| R04 | 1 | 11 × 8,3 m | great room (~6 m) y banda privada; núcleo húmedo central; nodo de 2 m² |
| R05 | 1 | 11,6 × 16,8 m | garaje al frente; servicio detrás; great room al fondo; split de suites |
| R06 | 2 | 12,2 × 15,2 m | garaje adelante; vestíbulo doble altura y escalera contra el garaje; social atrás; principal abajo; balcón sobre garaje |
| R07 | 2 | 14 × 15,8 m | estudio y huéspedes al frente; social atrás; servicio entre cocina y garaje; arriba dormitorio y sala familiar sobre garaje |
| R08 | 2 | ~12 × 16 m | huéspedes y oficina al frente; escalera recta; servicio tras garaje; arriba dormitorio y estudio sobre garaje |
| R09 | 2 | angosta | garaje adelante, social atrás (ilegible) |
| R10 | 2 | 7,9 × 18,6 m | garaje casi todo el frente; franja vestíbulo-escalera-servicio; social atrás; arriba 109 % con 2 dorm sobre garaje |
| R11 | 2 | 8,5 m | garaje y entrada; escalera recta lateral; mudroom tras garaje; arriba 2 dorm sobre garaje, suite atrás |
| R12 | 2 | ~8 × 20 m | escalera recta lateral; cocina detrás del garaje; arriba dorm con baño sobre garaje |
| R13 | 2 | lote 12 m (168 m²) | sala y garaje al frente; escalera central; arriba principal sobre garaje con terraza |

## Reglas generales G1–G16

| # | Regla | Referencias |
|---|---|---|
| G1 | Bandas paralelas al fondo con anchos por uso (privado 3,0–3,3; suite 3,8–4,3; social 4,0–4,4 o 6; servicio/circulación ~2) | todas |
| G2 | Garaje al frente (50–77 % del frente), entrada a su lado con porche | R02, R05–R13 |
| G3 | Servicio detrás del garaje (lavandería, mudroom, medio baño, despensa) | R02, R05, R07, R08, R10–R12 |
| G4 | Social atrás de lado a lado, abierta, hacia el patio; cocina al fondo o junto al servicio | todas |
| G5 | Entrada absorbida en la sala o como vestíbulo-pasillo; recinto propio solo en casas grandes | R01, R03, R04 / R06–R08 |
| G6 | Pieza flexible junto a la entrada (oficina o huéspedes con baño) cuando hay área | R06–R08, R13 |
| G7 | Escalera junto a la entrada, recta contra un muro (o L/U) | R06, R08, R10–R13 |
| G8 | El alto cubre el garaje (secundarios, loft o sala familiar); si sobra, balcón | 6 de 8 |
| G9 | Arriba: principal al fondo sobre lo social con vestier y baño; hall/loft central sobre la escalera | R07, R08, R10–R12 |
| G10 | Alto ≈ 95–110 % del bajo; el vacío (doble altura) sobre vestíbulo o sala | R06, R10, R11, R13 |
| G11 | Húmedos agrupados (1 piso) y apilados (2 pisos) | R03, R04, R10–R12 |
| G12 | Circulación 5–12 % (1 piso) y 10–16 % (2 pisos); pasillos de 0,9–1,2 m; el loft absorbe el pasillo | todas |
| G13 | Mudroom pegado a la cocina en 2 pisos; en 1 piso basta cerca | R07, R11, R12 / R02, R05 |
| G14 | Closets como colchón entre dormitorios y baños | R01, R03, R06 |
| G15 | Medidas reales: dorm 2,85–3,0 × 3,4; principal 3,35–3,5 × 4,0; baño 1,5 × 2,4; vestier 1,5 × 2,5 | varias |
| G16 | Orden de crecimiento: garaje+mudroom → vestier/suite → despensa y pieza flexible → loft/sala familiar → 2.ª suite | serie |

## Mutación

- Invariante (se fija en el min): ejes, envolvente base, garaje, entrada, escalera, núcleo húmedo, posición de zonas.
- Elástico (crece en su sitio): sala, comedor, cocina, dormitorios, principal.
- Ranura (reservada desde el min): pieza flexible del frente, loft sobre la escalera, vestier, despensa, 2.ª suite,
  balcón sobre el garaje.

De min → opt → max solo se estira lo elástico y se llenan ranuras. Si un nivel no cabe así, es un conflicto a reportar.

## Etapas

| Etapa | Qué | Código/datos |
|---|---|---|
| E0 | Consolidar la idea, aprobar G1–G16 y la mutación | no |
| E1 | Revisar módulos contra G1–G16 (matriz aplicada / parcial / ausente / conflicto) con los críticos | no |
| E2 | Decidir cada conflicto | no |
| E3 | Referencias como datos (esqueleto por tipología) | datos nuevos |
| E4 | Ajustar m3 → m4 → m5 según E2 | sí |
| E5 | Mutación: min base, opt y max crecen sobre ella | sí |
| E6 | Generar min/opt/max y comparar con las referencias | no |
