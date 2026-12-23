# Handoff: plantas desde las referencias (m5, esquema) — 2026-12-23

Rama `m5-rediseno`. Nada está commiteado: todo lo de abajo son cambios en el árbol de trabajo.
Antecedentes: `doc/plan_referencias.md` (patrones G1–G16), `doc/e1_e2_referencias.md` (decisiones D1–D9 y rondas
E4–E6), `doc/handoff_m5_a_8.md`.

## Comandos

```sh
# pipeline (la fecha fija hace falta para los tests que comparan bytes)
for m in m1_sitio m2_envolvente m3_programa m4_variantes m5_distribucion m6_aberturas m7_evaluacion; do
  .venv/bin/python -m programa_34.$m proyectos/ejemplo --generado 2026-12-22T00:00:00Z; done
# plantas del esquema (min, luego opt y max crecen sobre él)
.venv/bin/python herramientas/dibujar_esquema.py proyectos/ejemplo proyectos/ejemplo/planos/esquema_mutacion \
  --n 1 --mutar familia_tipo-p2-min-v1 familia_tipo-p2-opt-v1 familia_tipo-p2-max-v1
# tests (unos 6 min en total; test_esquema solo, unos 2–3 min)
.venv/bin/python -m pytest tests -q
```

## Qué pidió el usuario en la última ronda y cómo quedó

| Pedido | Estado | Dónde |
|---|---|---|
| Volver a la escalera en U (la recta entre dos pisos no tiene sentido) | hecho en datos: `formas: [u, recta]`; `proporcion_franja` sin escalera ni entrada | `distribucion.yaml` |
| Closet de blancos empotrado | hecho: clase `empotrado`, nicho de 0,6 m de fondo contra el pasillo, sin puerta | `zona_privada.py` (`EMPOTRADOS`, `_nicho`) |
| Estudio si sobra espacio | **no hecho**: es un cambio de programa (catálogo o brief), necesita aprobación | — |
| Baño compartido entre los dos dormitorios | regla hecha (orden de banda dorm–baño–dorm, preferencia de banda, castigo `bano_entre` 8) pero **en el p2 actual no se cumple** (`bano_fuera_de_dormitorios: 1`) | `_repartir`, `_evaluar` |
| Baño y vestier principal atrás | regla hecha (`suite_atras`: suite entera en la banda de la fachada del 04, o principal en el remate y vestier y baño en la banda de atrás) pero **no cabe en la huella actual** | `_repartir` |
| Ninguna puerta abate sobre otra | hecho: barrido de cada hoja contra el vano y el barrido de las demás (holgura 0,15 m); prueba la otra punta; las del pasillo primero; castigo `puertas_chocan` 20; marca `por_choque` | `_barrido`, `_choca` |
| Antejardín con la norma de San Diego | hecho: `datos/normativa/san_diego_rs_1_7.yaml` (SDMC tabla 131-04D: frente 15 ft, fondo 13 ft, lateral 4 ft, lateral a vía 5 ft; FAR 0,6 de la 131-04J; ocupación 45 % sigue como supuesto); el lote del ejemplo la usa | `insumos/lote.yaml` |
| Escalonar la puerta principal (porche) | tipología `fondo_l_porche` (porche `entrante` junto al garaje, como G2): **abajo funciona** (entrada 5,5 m², escalera 8,6 m²), **arriba la zona privada no se llena** | `tipologias.py` |

Regla nueva en la huella alta: el piso alto no vuela sobre el porche ni sobre otro vacío del piso 1
(`huella_alta`, `vuela`).

## Diagnóstico (lo que hay que resolver primero en el chat nuevo)

1. **Gana `fondo_banda`, que es justo lo que el usuario rechazó.** Con el lote de San Diego (edificable 12,8 × 21,95 m; antes 12,2 × 19,81) y la U,
   es la única tipología cuya zona privada alta se llena. Pero su columna `EG` ocupa todo el fondo del garaje +
   servicio (7,8 m): escalera 18,7 m² contra 8,6 y entrada en franja de 1,6 × 7,8. Puntajes: min 26,9, opt 45,8,
   max 30,1 (antes 89,5 con la recta).
2. **Las tipologías buenas abajo fallan arriba.** `fondo_l` (76,9), `fondo_l_porche` (76,4) y `lateral` (77,5) fallan
   en Z3 con "la suite no cabe" o "dorm_2 no cabe en ninguna banda". La U deja la llegada al piso alto en una punta
   corta. El pasillo nace como un tramo corto y las bandas salen de 7,3 m de fondo, o con piezas de 0,6 y 1,8 m.
   Hace falta un llenado del privado alto que parta del hall de llegada de la U (G9). El pasillo tiene que correr a lo
   largo de la casa, con dos bandas de 3,0–3,6 m.
3. **Suite atrás y baño entre dormitorios no caben en 9,6 × 7,8 m con remate de 3,6 m.** La banda de atrás deja 6,0 m:
   baño principal 1,8 + vestier 1,5 + dormitorio 3,0 = 6,3 m. Para cumplir, el pasillo tiene que seguir más allá del
   remate, para que el cuarto del frente bajo el remate tenga puerta. Entonces queda: frente dorm–baño–dorm, atrás
   baño principal–vestier–principal, y blancos o estudio en el resto.
4. **El min sigue holgado** (social +28 %, entrada +178 % en `fondo_banda`).

## Siguiente paso propuesto (por aprobar)

1. Llenado del privado alto desde el hall de la U. Pasillo a lo largo, prolongado hasta la fachada lateral si hace
   falta, y bandas de fondo fijo. Probarlo sobre `fondo_l_porche` y `fondo_l`.
2. Con eso, volver a correr el p2 y ver si gana `fondo_l_porche` (puerta escalonada y escalera de 8,6 m²).
3. Proponer al usuario el estudio, como pieza de programa con área sobrante (G6).
4. Recordar al usuario la propuesta de mobiliario (memoria `propuesta-mobiliario`).

## Tests

- Nuevos en `test_esquema.py`: `test_escalera_en_u_en_el_esquema` (reemplaza a la de la recta),
  `test_closet_blancos_empotrado_sin_puerta` y `test_ninguna_hoja_abate_sobre_otra_puerta`. El test de solapes
  admite empotrados sin puerta, y el de bisagras salta las puertas `por_choque`.
- Los fijados al lote genérico (m1, m2, m3 capacidad, m4 candidatos 730 → 756, m7 mejores y plantas p2-max) se
  pasaron al lote de San Diego, con el comentario `# lote de San Diego (2026-12-23)`.
- `test_m5_1_cada_programa_tiene_al_menos_una_planta[familia_tipo-p2-min]` falla: el motor viejo (`generador.py`)
  no encuentra planta para el p2-min. El edificable creció de 12,2 × 19,81 a 12,8 × 21,95 m y la construida se pasa del
  tope (falla `construida` en 206–238 de 300 intentos; v4 y v6 por `reparto`). Es una regresión real, no se tocó el test.

- `test_bisagras_de_z3_en_una_esquina_del_recinto` falla en el p2-max: el pasillo toca el muro del principal a
  2,3 m de su esquina, así que ninguna punta del vano es esquina del recinto. Se resuelve con el llenado nuevo (punto 1).

Estado final: suite sin test_esquema, 829 pasan y 1 falla (m5_1 p2-min). test_esquema: 43 pasan y 1 falla
(bisagras).

## Archivos tocados en esta ronda

`programa_34/m5_distribucion/esquema/zona_privada.py`, `tipologias.py`, `accesos.py`, `__init__.py`, `modelos.py`,
`reglas.py`; `programa_34/m5_distribucion/generador.py`; `datos/perfiles/california/distribucion.yaml`,
`catalogo_espacios.yaml`; `datos/normativa/san_diego_rs_1_7.yaml` (nuevo); `proyectos/ejemplo/insumos/lote.yaml` y
salidas 01–07; `herramientas/dibujar_esquema.py`; tests.
