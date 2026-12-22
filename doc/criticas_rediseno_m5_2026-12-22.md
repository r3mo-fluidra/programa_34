# Críticas a las decisiones del rediseño del m5 (R1–R9, commit `d4b2bee`)

S = solo código o datos; D = decisión del usuario.

| Id | Crítico | Veredicto | Cambios principales | Nota estimada |
|---|---|---|---|---|
| R1 piso alto sobre líneas | estructural | aprobar con cambios | tolerancia de 0,6 m (CRC R301.2.2.6, excepción de 4× el canto) (S); luz entre líneas de apoyo bajas ≤ 4,9 m, o ≤ 6,6 m con vigueta en I (S); abertura > 2,4 m en el muro de abajo cuenta como viga (S); 1,2 m solo con vigueta en I y diseño, no recomendado (D) | 6,5 |
| R2 viga declarada | estructural | aprobar con cambios | apoyos de la viga sobre muro o pilar (S); ≤ 2,4 m son dinteles, aparte (S); sin arriostramiento alto sobre la viga (S); hasta 2 vigas por piso si una es del garaje (D, recomienda sí); tope de 6,6 m como dato (S) | 7,0 con R1 |
| R3 planta baja sin pasillo largo | circulaciones | aprobar con cambios | servicio garaje → mudroom → cocina sin vestíbulo ni sala; visitas sin tocar lo privado; un solo acceso al ala privada; descanso alto de 1,2 × 1,2 al pasillo privado; evacuación ≤ 15 m (S); el great room como camino de familia sin contar cruce, declarado (D); en 1 piso, lo social entre la entrada y el ala (D) | 7,5–8,0 |
| R3 | arquitectura | aprobar con cambios | paso de 0,9 m pegado a un lado de la sala y `paso_en_sala_m2` (S); en 1 piso, dos alas privadas (split-bedroom) (S) | 7,5 |
| R4 crujías | estructural | aprobar con cambios | alineación ± 1,2 m (CRC R602.10.1.1) (S); solo bajo el piso alto, más una fila cada ≤ 7,6 m (S); `lineas_transversales_ok` (S); sobrante a guardado, nunca a un húmedo (S) | 7,5 con R1 y R2 |
| R4 | arquitectura | aprobar con cambios | sobrante primero repartido entre las dos franjas dentro de la tolerancia, luego al recinto, al final a guardado (≥ 0,6 × 0,9) con tope del 2 % de la útil (S) | +0,3 |
| R5 p1-max | arquitectura | aprobar con cambios | mejor sin lazo m5 → m3: `factor_util` por número de pisos en el perfil (0,76 en 1 piso, 0,80 en 2) (D); si hay recorte, primero áreas hacia opt, luego opcionales (la sala primero) (S); el m5 solo informa (S) | 7,0 sola; 7,5–8,0 con R3 y R4 |
| R6 closet de abrigos | carpintería | rechazar tal cual; aprobar versión S | subir solo el mínimo rompe min ≤ opt ≤ max; alternativa S: `fondo_min_m` 0,72 libre y `frente_min_m` 0,9 en `distribucion.yaml`; un closet de colgar en 0,6 m no cuenta como de colgar; anexos de guardado como blancos; catálogo [1,2; 1,44; 1,8] solo si se acepta perder cobertura (D) | ~6,5 con la versión S |
| R7 tope de tiempo | código | aprobar con cambios | el tope es la mediana `seg_m5` del arnés en la misma máquina (S); R1 antes de validar (S); paralelizar por variante (S); volver a 8 s al cerrar R8 (D); prohibido subir intentos (D) | 7,0 |
| R8 paquete | código | aprobar con cambios | rama `m5-rediseno` (S); paso 0 de refactor (`busqueda.py`) (S); cada parte en su módulo con bandera en `distribucion.yaml` apagada por defecto (S); sacar R5 y R6 del paquete (D); criterios: plantas ≥ 14 en la peor semilla, 0 caen en el 06 en las 3, el resto por mediana, `seg_m5` ≤ 10 s (D); punto de corte tras R3 + R4 (D) | 7,5–8,0 |

Estructural, además: para llegar a 8 faltan los húmedos apilados (hoy 0–33 %) y el arriostramiento junto al portón del
garaje (≥ 0,6 m de muro lleno a cada lado).
