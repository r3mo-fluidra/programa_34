# Handoff: cabida (qué casa cabe en el lote) — siguiente paso E4 (2026-12-25)

Leer primero. Rama `m5-rediseno`. Commits: `c142de3` (E1–E2) y `3a553bb` (E3). La etiqueta `familia-tipo-p2-v1`
(sobre `26fe42f`) congela las plantas aceptadas de la familia tipo 2; **no deben cambiar**.

Cómo trabajar con el usuario: en español, por etapas, respondiendo solo lo que pregunta. Antes de codificar,
proponer el diseño y esperar su aprobación; commitear solo cuando lo pide. Memoria: `cabida-decisiones`.

## 1. Qué decidió el usuario

- **Arquetipo**: los ocupantes (familia primeriza, nido vacío…), los espacios que necesitan y el carácter de la
  casa (abierta, de verano, de invierno). **Tipología**: la forma de la planta (los árboles de `tipologias.py`).
  Sin arquetipo dado, la app lista los que caben. El catálogo de arquetipos y el carácter de la casa quedan para
  después de E5.
- **Cabe**: cumple las áreas del programa y los lados mínimos, y se estima que hay solución. Si no cabe nada, se
  dice "sin solución" con lo que falta.
- **Frente F**: el ancho del edificable sobre la línea del retiro de frente.
  - Esquina: el frente es la calle más corta y el garaje va del lado interior.
  - Cul-de-sac: se permite retrasar la casa para ganar ancho.
  - **Lote bandera: no se desarrolla.**
- **Óptimo**: la casa que ocupa todo F; si varias, la mayor. En un lote muy grande, la última que cumple, es decir,
  la mayor que cabe.
- **Primera corrida: solo el óptimo** (decisión **a'**). La cabida fija la tipología, los pisos y el espejo. El m5
  recorre solo esa cadena min → opt → max hasta el nivel del óptimo y muestra solo el óptimo. El resto se genera a
  pedido. No hay mutación hacia abajo, y las plantas protegidas no cambian.
- **`frente_esquina` en San Diego**: la regla existe como dato opcional, por defecto `calle_corta`. No se agregó al
  archivo de la normativa porque cambia su firma y vence la cadena 01–07. Agregarla solo cuando se regenere la
  cadena.

## 2. Qué está hecho

| Etapa | Dónde | Qué |
|---|---|---|
| E1 | `programa_34/m2_envolvente/huella.py` | `huella_partida(sitio, envolvente, ancho_min)`: marco del frente, F, P, opciones de rectángulo, `tipo_lote` (medianera, esquina, pasante, cul_de_sac), `forma` y `lado_via`. No escribe en el 02. |
| E1 | `comun/normativa.py` y `m1_sitio/sitio.py` | `frente_esquina` opcional: `calle_corta` o `calle_larga`. |
| E2 | `programa_34/cabida/` | `python -m programa_34.cabida proyectos/<id>` escribe `cabida.yaml` (`cabida@1`). Por programa y por variante × tipología: si cabe, el motivo, `ancho_min_m`, `ancho_max_m` y `sin_solucion`. Tarda 0,2 s en el ejemplo; el m5 tarda 254 s en las mismas 36 variantes. |
| E2 | `m5_distribucion/esquema/__init__.py` | `bloques_piso_1` y `reparto_inicial`, públicas y sin cambiar resultados. |
| E3 | `programa_34/cabida/cabida.py` | `ancho_justo_m`, `exceso_en_frente_pct`, `ocupa_frente`, `adecuada`, `orden`, `clase_lote` y `optimo` (programa, variante, tipología, ancho, retraso, garaje, cadena y razón). |
| E3 | `datos/perfiles/california/cabida.yaml` | Tope de área de más del 15 %, clases de lote 1,3 y 2,2, y familias de tipologías. |

Tests: `tests/m2_envolvente/test_huella.py` y `tests/cabida/test_cabida.py`; los segundos arman lotes sintéticos
(estrecho, ancho, esquina, cul-de-sac) con los módulos 0 a 4 en una copia. La suite completa tiene las 4 fallas
conocidas de siempre: `test_bisagras_de_z3...`, `test_m5_10_igual_al_05...`, `test_pipeline_completo...` y el
`test_ejemplo_resumen` del m6.

Óptimo del ejemplo: `familia_tipo-p2-max-v1`, `fondo_l_porche`, 12,6 m, cadena
`[p2-min-v1, p2-opt-v1, p2-max-v1]`. Es la casa protegida.

## 3. Siguiente: E4, que el m5 genere solo el óptimo

**Hallazgo clave para diseñar E4:** el m5 de producción (`motor.generar_plantas` → `busqueda.distribuir`, que
escribe el 05) **no usa el esquema**. Las plantas aceptadas salen de `esquemas()` a través de
`herramientas/dibujar_esquema.py --mutar` (cadena min → opt → max con semilla). Preguntar al usuario dónde va E4:

1. **En la herramienta del esquema** (recomendado para empezar). Agregar `--cabida`: lee `cabida.yaml` y recorre
   solo `optimo.cadena`, con `esquemas()` restringido a la tipología del óptimo (y al espejo, si `garaje` no es
   null). Dibuja solo el óptimo; con `--todo`, los demás niveles y tipologías.
2. **En el m5 de producción (05)**: implica cerrar el m5, que hoy no usa el esquema. Es una tarea mucho mayor.

Para restringir `esquemas()` hace falta un parámetro nuevo, por ejemplo `tipologias=[(nombre, espejo|None)]`. Por
defecto vale `None`, y sin él todo tiene que dar lo mismo de siempre.

Comprobar al final que las tres PNG del p2-v1 salen idénticas byte a byte:

```
.venv/bin/python herramientas/dibujar_esquema.py proyectos/ejemplo <carpeta> --n 1 --mutar \
  familia_tipo-p2-min-v1 familia_tipo-p2-opt-v1 familia_tipo-p2-max-v1
cmp <carpeta>/familia_tipo-p2-<nivel>-v1-e1.png proyectos/ejemplo/planos/esquema_mutacion/familia_tipo-p2-<nivel>-v1-e1.png
```

Medir el tiempo: hoy son 254 s para todas las variantes y unos 3 a 10 s por variante.

## 4. Después: E5, protección y validación

- Un test que fije las plantas p2-v1 de la etiqueta (puntajes 60,85, 78,43 y 60,62, tipología y ancho).
- Medir cuánto acierta la cabida: para cada variante × tipología que la cabida acepta, ¿`esquemas()` da un esquema
  válido de esa tipología? Ajustar `AREA_MIN_FRAC` o el tope si falla mucho.

## 5. Pendientes y avisos

- **El m5 solo dibuja polígonos rectangulares** (D-M5-9). En un cul-de-sac o un trapecio, la cabida calcula y avisa
  en `advertencias`, pero el m5 no puede dibujar. Hay que preguntar si se amplía.
- **En el lote ancho (40 × 30) el óptimo es `fondo_l_porche`**, aunque la clase es "ancho": la implantación del 04
  (`social_hacia: fondo`) manda sobre la clase en el orden aprobado. Preguntar si en los lotes anchos debe mandar la
  clase; es un cambio de una línea en `_ordenar`.
- **La cabida no revisa la estructura ni las circulaciones**: estima con el primer reparto del piso 1. Por eso E5
  mide su acierto.
- Siguen abiertos los pendientes de `doc/handoff_identificar_tipologia.md` §4: propuestas P1–P5 del crítico, meta de
  10 días, dry run en rojo y cierre del m5.
