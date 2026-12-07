# Reporte del módulo 3 (Programa)

Rama `m3-programa`, 2026-12-07. Trabajo hecho sin supervisión, siguiendo `doc/handoff_modulo3.md`.
Sin AWS (ni Lambda, ni S3, ni CDK), sin `recalibrar` y sin módulo 4.

## Etapas

| # | Etapa | Estado |
|---|---|---|
| 1 | `comun/` (yaml_io, meta, errores), `modelos.py`, `validacion.py` | Terminada |
| 2 | `capacidad.py`, `espacios.py`, `banda.py`, `forma.py` | Terminada |
| 3 | `plantas.py` | Terminada |
| 4 | `mochila.py` | Terminada |
| 5 | `reparto.py` | Terminada |
| 6 | `motor.py`, `salida.py`, `__main__.py` y `proyectos/ejemplo/03_programa.yaml` | Terminada |

Cada etapa tiene su commit en la rama y se subió con `git push origin m3-programa`.

## Resultado de pytest

Python 3.12 (`.venv`, ignorado por git), `pyyaml` 6.0 y `pytest` 9.2:

```
$ python -m pytest -q
51 passed in 0.66s
```

Archivos: `test_validacion.py`, `test_etapa2.py` (`test_banda_calculada`, `test_ancho`, pisos y escalera),
`test_plantas.py`, `test_mochila.py` (`test_haz_vence_a_voraz`), `test_reparto.py` (`test_reparto_sobrante_*`),
`test_motor.py` (6 casos, determinismo, CLI, geometría, plantas, tope del brief, advertencias,
el código no menciona ids) y `test_comun.py`.

## Los 6 casos: obtenidos contra esperados

Perfil california, brief `familia_tipo`, lote de 50 × 100 ft. Áreas en m². Ningún valor tuvo que cambiar:
las pruebas usan la tabla del handoff tal cual (tolerancia 0,1 m²).

| Caso | Útil (esp. / obt.) | Garaje (esp. / obt.) | Construida (esp. / obt.) | FAR sin garaje (esp. / obt.) | t | Opcionales elegidos |
|---|---|---|---|---|---|---|
| p1 min | 80,5 / 80,5 | 36 / 36,0 | 134,2 / 134,2 | 98,2 / 98,2 | 1,0 | — |
| p1 opt | 125,2 / 125,2 | 40 / 40,0 | 192,7 / 192,7 | 152,7 / 152,7 | 1,0 | medio_bano, vestier, sala_familiar |
| p1 max | 132,0 / 132,0 | 48 / 48,0 | 209,0 / 209,0 | 161,0 / 161,0 | 0,385 | + despensa, closet_abrigos, closet_blancos |
| p2 min | 93,3 / 93,3 | 36 / 36,0 | 153,4 / 153,4 | 117,4 / 117,4 | 1,0 | — |
| p2 opt | 136,2 / 136,2 | 40 / 40,0 | 211,3 / 211,3 | 171,3 / 171,3 | 1,0 | vestier, sala_familiar |
| p2 max | 206,9 / 206,9 | 48 / 48,0 | 308,3 / 308,3 | 260,3 / 260,3 | 1,0 | + loft, despensa, closet_abrigos, closet_blancos |

También se cumple: en 1 piso máx la sala queda en 18,6 m²; en 2 pisos la lavandería va al piso 2 y el
cuarto de máquinas al 1; el baño principal y el vestier van con el dormitorio principal; la búsqueda
completa y el haz eligen lo mismo en los 4 casos opt/max; FAR ≤ 278,7 en todos.

## Decisiones que tomé por mi cuenta

1. **Redondeo del reparto.** Redondear hacia abajo cada espacio a 0,1 m² da 131,2 m² en p1 máx (se pierden
   hasta 0,1 m² por unidad), no los 132,0 de la tabla. Se redondea hacia abajo cada espacio y luego el residuo
   vuelve en pasos de 0,1 m² a los de mayor resto (desempate por orden del catálogo), sin pasar el área exacta
   del piso ni el área del nivel. Así la suma de cada piso queda redondeada hacia abajo, ningún piso pasa su
   capacidad y la sala sigue en 18,6. Los espacios siguen siendo múltiplos de 0,1 y suman exactamente `util_m2`.
2. **Bloques `misma_planta_que`.** Al elegir piso para un espacio (`baja`, `alta`, `cualquiera`) se revisa
   junto con los que van en su misma planta. Sin esto, el dormitorio principal podía subir a un piso 2 chico
   y dejar al baño principal sin lugar (motivo `plantas` falso).
3. **Unidades del mismo tipo en el mismo piso** (los 2 dormitorios, los 2 garajes).
4. **Factibilidad de la mochila con áreas mínimas** (primero el programa, después el tamaño), más el tope útil
   total con áreas mínimas.
5. **Puntaje:** Σ prioridad × cantidad de todo lo presente + `peso_afinidad` × Σ relaciones por par de tipos.
   La parte del núcleo es constante y no cambia la elección. A igual puntaje gana la lista de ids ordenada menor.
6. **Haz:** guarda los `ancho_haz` mejores estados por paso (sin repetidos) y devuelve el mejor visto; con
   `ancho_haz: 1` es el voraz.
7. **Banda:** opt y max usan los elegibles que pasan la forma y cuyas dependencias se pueden cumplir. La
   escalera cuenta su mínimo por piso en los tres niveles. Lo no útil no entra en la banda.
8. **Lo no útil del núcleo** (garaje) toma el área de su nivel aunque eso deje al caso sin lugar: si el garaje
   máximo no cabe, el caso máx sale no viable con motivo `plantas`.
9. **FAR:** campo `computable_m2` = construida, menos lo no útil si `parqueadero_cuenta_ic` es false, y menos
   el área de la escalera / factor si `escalera_cuenta_ic` es false.
10. **Otros campos de salida** que agregué a `programa@3`: `brief`, `opcionales_elegidos`, `puntaje`,
    `factor_util`, `fraccion_reparto`, `presupuesto_util_m2`; por espacio `paso`, `computa_util`, `cuenta_como`;
    y `util_m2` en `factibilidad`. `perfil` va en el nivel superior (junto a `meta`), igual que en el brief
    y el catálogo.
11. **forzar / excluir:** `forzar` no pasa por encima de `existe_desde_pisos` (da advertencia) y con cantidad 0
    usa 1. `excluir` también quita lo que depende del tipo excluido, con advertencia `nucleo excluido`.
12. **Polígonos:** si falta el polígono de un piso se usa `poligono_edificable_m`; si tampoco existe, `huella_max_m2`.
13. **Validación:** `presupuesto_construida_m2` en el brief es error (renombrado en `brief@3`); los campos del
    brief que lee el catálogo (`cantidad`, `activa`, `planta_si`) deben existir; la escalera (`planta: todas`)
    se valida contra `norma_minimos.ancho_escalera_m`.
14. `pyproject.toml` desactiva la caché de pytest (`-p no:cacheprovider`) para no dejar `.pytest_cache`.

## Pendientes

- **Tope del brief.** Seguí el handoff literalmente: tope útil = `tope_construida_m2` × factor. Pero la
  construida incluye el garaje (útil / factor + no útil), así que con tope 300 m² y garaje de 48 m² la
  construida final puede llegar a 348 m². Lo coherente sería (`tope_construida_m2` − no útil) × factor.
  No afecta al ejemplo (`tope_construida_m2: null`); falta que el usuario decida.
- `recalibrar` (crítica 4) y `test_recalibrar`: fuera de alcance en esta tarea.
- Handler de Lambda, almacén S3 y CDK: fuera de alcance.
- No se valida `meta.esquema` de las entradas (por ejemplo, exigir `brief@3` y `catalogo@2`).
- La búsqueda en haz solo se ejercita con el caso sintético: el ejemplo tiene a lo más 6 opcionales,
  así que siempre usa búsqueda completa.
- El chequeo de forma solo mira el ancho; el fondo y los polígonos irregulares quedan para el módulo 5.
