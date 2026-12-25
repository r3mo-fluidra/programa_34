# Handoff: identificar la tipología de planta a partir del lote y el programa (2026-12-25)

Leer primero. Rama `m5-rediseno`. **Nada está commiteado** y el usuario no pidió commit. Antecedentes:
`doc/handoff_referencias.md` (plantas desde las referencias), `doc/plan_referencias.md` (patrones G1–G16) y la memoria
`m5-planta-baja-social-entrada` (decisiones 1–12 del piso 1).

Cómo trabajar con el usuario: en español, por etapas, código solo cuando lo pida, **responder solo lo que pregunta**,
sin análisis extra. Antes de codificar, proponer y esperar su aprobación.

## 1. Estado de las plantas (cerrado)

**El usuario está conforme con las plantas.** No reabrir el m5 salvo que él lo pida.

La planta de referencia es la cadena v1 de `familia_tipo-p2`, mutada del min al opt y al max sin conflictos:

| | Archivo | Puntaje |
|---|---|---|
| min | `proyectos/ejemplo/planos/esquema_mutacion/familia_tipo-p2-min-v1-e1.png` | 60,85 |
| opt | `proyectos/ejemplo/planos/esquema_mutacion/familia_tipo-p2-opt-v1-e1.png` | 78,43 |
| max | `proyectos/ejemplo/planos/esquema_mutacion/familia_tipo-p2-max-v1-e1.png` | 60,62 |

Regenerarlas:
`.venv/bin/python herramientas/dibujar_esquema.py proyectos/ejemplo proyectos/ejemplo/planos/esquema_mutacion --n 1 --mutar familia_tipo-p2-min-v1 familia_tipo-p2-opt-v1 familia_tipo-p2-max-v1`

### Qué tipo de planta es

Rótulo del esquema: `fondo_l_porche-der-10.8m-sobre_garaje`. Partes del rótulo:

- **Tipología `fondo_l_porche`**:
  - Garaje al frente y, detrás de él, el servicio: mudroom, lavandería y cuarto de máquinas en el garaje.
  - Del otro lado, un porche delantero en el escalón que deja el garaje, la entrada con la escalera en U (medio baño debajo) y una franja en L al pie de la escalera.
  - Al fondo, una banda social de al menos 3,6 m, en planta abierta: sala detrás de la franja en L, y cocina y comedor detrás del servicio. El vano del mudroom queda dentro de la cocina, la despensa va en nicho y el porche trasero va delante de la sala.
- **`der`**: espejo, con el garaje a la derecha.
- **`10.8m`**: frente de la casa.
- **`sobre_garaje`**: el piso 2 envuelve el garaje. El privado va arriba, con la suite al fondo y los dormitorios y el baño al frente. El hueco junto a la escalera es techo en el min, estudio en el opt y loft en el max.
- **Max**: crece a 12,6 m de ancho. El piso alto se alinea en y 15,97 y la parte de un piso queda detrás: sala familiar y comedor. El estudio va en la entrada.

Reglas estructurales: luz ≤ 5,5 m, viga ≤ 6,6 m, machón ≤ 3,6 m y muros a ≤ 0,30 m unidos en un eje.

Contexto del ejemplo:
- Lote de 15,24 × 30,48 m, zona RS-1-7 de San Diego.
- Retiros: frente 4,57, lados 1,22, fondo 3,96.
- Polígono edificable: (1,22; 4,57; 14,02; 26,52).

## 2. Cómo se elige la tipología hoy (punto de partida del siguiente tema)

- **m4** (`programa_34/m4_variantes/`) produce las variantes del `04_variantes.yaml`:
  - grafo de relaciones, puntaje del programa, `pisos` y `apilar`;
  - `implantacion`, por ejemplo `{social_hacia: fondo, garaje: via, principal_hacia: fondo}`.

  **No elige tipología.** El código de m4 no menciona tipologías.
- **m5** (`programa_34/m5_distribucion/esquema/__init__.py`, `esquemas()`, hacia la línea 527):
  - Toma los árboles de `programa_34/m5_distribucion/esquema/tipologias.py`: `SIN_PRIVADO` (privado arriba, 9 árboles) o `CON_PRIVADO` (privado en el piso 1, 8 árboles).
  - Elige el grupo según haya privado en el piso 1.
  - Prueba cada árbol con y sin espejo, hasta `max_tipologias: 20` (`datos/perfiles/california/distribucion.yaml`).
  - Se queda con el mejor según la clave (válido, corto, fallas de zona, mutación, ancho, −puntaje, nombre).

  Es fuerza bruta con puntaje: **no hay un paso que reconozca de antemano qué tipo de planta corresponde** a un lote y un programa.
- La mutación (semilla) hace que el opt y el max usen la tipología del min.

## 3. Siguiente tema: el módulo que identifica este tipo de planta

Objetivo del usuario (2026-12-25): que la aplicación **identifique este tipo de planta cuando se le presentan el lote y el programa**.

Ejemplo de lo que hay que identificar:
- lote angosto y hondo con garaje a la vía y 2 pisos dan `fondo_l_porche`, sobre el garaje, con el espejo según el lado;
- y en otros lotes, otra tipología.

No hay decisiones tomadas todavía. Preguntas para abrir con el usuario, sin adelantar análisis:

1. **Dónde vive la identificación**: dentro de m4 (la implantación ya decide hacia dónde va lo social y el garaje), un módulo nuevo entre m4 y m5, o un paso previo dentro de m5 que reduzca la lista de árboles.
2. **Qué datos la deciden**:
   - del lote: frente, fondo, retiros, orientación y lado de la vía;
   - del programa: pisos, garaje y número de plazas, privado arriba o abajo, áreas;
   - del 04: implantación.
3. **Cómo se identifica**: reglas explícitas en datos, por ejemplo una tabla de condiciones por tipología en el perfil; o una puntuación de afinidad lote/programa ↔ tipología a partir de las referencias G1–G16 y de las imágenes del usuario.
4. **Qué entrega**: una tipología, o una lista ordenada con su razón; y si m5 sigue probando las demás como respaldo.
5. **Cómo se valida**: casos sintéticos (lotes y programas de prueba en `tests/`, sin tocar los briefs del ejemplo, según la memoria `feedback-no-ampliar-alcance`) donde la tipología esperada está fijada.

## 4. Pendientes que quedan abiertos (no bloquean el tema nuevo)

- **Propuestas del crítico arquitectónico, no aplicadas** porque el usuario quedó conforme. Su nota del m5 es 7,0 (min 7,0, opt 7,5, max 6,5).
  - P1, max: comedor detrás de la cocina.
  - P2, max: ancho del loft según su área.
  - P3: hueco del aparador absorbido si mide menos de 1,8 m.
  - P4: vestíbulo del max de 1,45 m y rótulos ENTRADA/ESTUDIO superpuestos.
  - P5: garaje de 6,2 m de fondo.
- **Meta de 10 días**: ningún módulo la cumple. Promedios: m0 7,85, m1 8,03, m2 8,27, m3 7,67, m4 7,33, m5 ≈ 6,8, m6 7,83, m7 7,50. Casi todas las notas son viejas.
- **Dry run del m5 en rojo**: tarda 8,6 s (tope 6,45) y da 12 de 36 variantes con planta (antes 17).
- **Tests**: 876 pasan y 4 fallan, todas conocidas.
  - `test_bisagras_de_z3_en_una_esquina_del_recinto`: vestier del p2-max.
  - `test_m5_10_igual_al_05_del_repo_byte_a_byte` y `test_pipeline_completo_reproduce_el_ejemplo`: el 05 del repo no se regeneró.
  - m6 `test_ejemplo_resumen`.
- **Cierre del m5**: regenerar el pipeline o el 05 y commitear, solo si el usuario lo pide.
- **Interpretación de los porches**: "exterior/interior" se tomó como delantero/trasero; falta que el usuario la confirme.
- **Propuesta de mobiliario**: recordarla cuando se una el PR (memoria `propuesta-mobiliario`).

## 5. Archivos del rediseño del piso 1 (sin commit)

Nuevos en `programa_34/m5_distribucion/esquema/`:
- `zona_baja.py`: servicio, social, closet de abrigos y estudio.
- `unir_ejes.py`
- `closets.py`: closet en nicho a 0,20 m de la puerta.
- `porches.py`

Modificados: `__init__.py`, `accesos.py`, `herramientas/dibujar_esquema.py`, `datos/perfiles/california/distribucion.yaml` (claves `social_p1`, `unir_ejes_m`, `closets_dormitorios`, `porches` y `apoyos_alto.un_piso_fondo_min_m: 3.0`) y `tests/m5_distribucion/test_esquema.py`.
