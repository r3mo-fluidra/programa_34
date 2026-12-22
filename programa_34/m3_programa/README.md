# Módulo 3 — Programa → `03_programa.yaml`

**Entradas:** `00_brief.yaml` (`brief@3`: `perfil` y `tope_construida_m2`, que reemplaza a
`presupuesto_construida_m2` del PDF; es un tope de área, no dinero), `02_envolvente.yaml`
(`envolvente@1`), `datos/perfiles/<perfil>/catalogo_espacios.yaml` (`catalogo@4`) y
`datos/perfiles/<perfil>/factores.yaml` (`factores@1`), donde `<perfil>` sale del campo `perfil` del brief.
Cada entrada debe declarar en `meta.esquema` exactamente esa versión (`programa_34/comun/esquemas.py`), y el
catálogo y los factores deben declarar el mismo `perfil` que el brief.

## Uso

```bash
pip install -r requirements.txt          # pyyaml y pytest (Python 3.12)
python -m programa_34.m3_programa proyectos/ejemplo   # o, con el paquete instalado: programa34-m3 proyectos/ejemplo
python -m programa_34.m3_programa proyectos/ejemplo --raiz . --generado 2026-12-07T00:00:00Z
python -m pytest                         # pruebas en tests/m3_programa/
```

- `--raiz`: carpeta donde está `datos/` (por defecto, la actual). La carpeta del proyecto es **relativa a
  `--raiz`** (no a la carpeta actual); una ruta absoluta debe quedar dentro de `--raiz`. Ninguna ruta puede
  salir de la raíz (`..`, rutas absolutas o `\\`), y las rutas de `meta.entradas` son siempre relativas a ella.
- `--generado`: fija `meta.generado` (para comparar corridas byte a byte).
- Si la validación falla, imprime **todos** los errores (archivo, campo y lo esperado) y sale con código 2 sin
  escribir nada. Eso incluye un archivo faltante, un YAML mal formado o no UTF-8, un `meta.esquema` de otra
  versión, un `perfil` que no es un nombre simple (`[a-z0-9_-]+`) y valores de tipo inesperado.
- La salida se escribe de forma atómica (temporal + `os.replace`): un corte no deja un archivo a medias.

## Arquitectura

Tres capas, de afuera hacia adentro:

1. **Adaptador** (`__main__.py`): arma un `AlmacenLocal` sobre `--raiz` y pone la hora en `generado`.
   Un handler de Lambda haría lo mismo con un almacén de S3 (solo `leer`, `existe` y `escribir`; ver
   `programa_34/comun/almacen.py`).
2. **Caso de uso** (`aplicacion.py`): `ejecutar(almacen, proyecto, generado)` lee las 4 entradas por el
   almacén, resuelve el perfil, calcula los `sha256_12`, llama al núcleo y escribe `03_programa.yaml`.
   No toca el disco ni el reloj por sí mismo.
3. **Núcleo** (el resto): recibe dicts y devuelve dicts, de forma determinista y sin I/O.

| Archivo | Qué hace |
|---|---|
| `__main__.py` | CLI: almacén local y hora actual (adaptador) |
| `aplicacion.py` | `ejecutar(almacen, proyecto, generado)`: lectura, hashes, núcleo y escritura por el puerto `Almacen` |
| `validacion.py` | Valida las 4 entradas y las reglas cruzadas; junta todos los errores (una función por sección del catálogo) |
| `modelos.py` | Dataclasses inmutables, `desde_dicts(...)`, orden topológico y las reglas del catálogo que comparten modelos y validación (`es_en_todas`, `dependencias_de`, `POR_DEFECTO_ESPACIO`) |
| `capacidad.py` | Factor útil, capacidad útil por piso y topes (crítica 1) |
| `espacios.py` | Núcleo, opcionales, elegibles por nivel, `forzar` / `excluir` |
| `forma.py` | `lado_min_m` (+ pasillo si el paso es propio) contra `ancho_util_m` (crítica 2) |
| `banda.py` | Banda útil min/opt/max desde el catálogo (crítica 3) |
| `plantas.py` | Asignación por plantas y factibilidad |
| `mochila.py` | Opcionales: búsqueda completa o en haz (crítica 5) |
| `reparto.py` | Reparto del sobrante con fracción común t (crítica 6) |
| `motor.py` | `preparar_grupo` (lo común a los 3 niveles de un brief × pisos), `resolver_nivel`, `resolver_grupo` (unidad paralelizable), `calcular` y `generar_programa` (todo el archivo) |
| `salida.py` | Serialización al esquema `programa@4` |
| `recalibrar.py` | `recalibrar(factores, mediciones, fecha) -> dict` (crítica 4), pura; la usa el módulo 7 |

El código no conoce ids de espacios: la escalera se reconoce por `planta: todas`, el garaje por
`cuenta_como: parqueadero`, lo no útil por `computa_util: false` y lo habitable por `habitable: true`.

## Pasos (por brief, por número de pisos de 1 a `pisos_max` y por nivel min / opt / max)

1. Validar: dependencias sin ciclos, `min <= opt <= max`, valores conocidos, habitables contra `norma_minimos`.
2. Factor útil = 1 − (muros_pct + circulacion_pct) / 100. Capacidad útil del piso i =
   (min(huella_max_m2, área del polígono del piso i) − no útil del piso) × (1 − reserva / 100) × factor.
   `reserva` es `reserva_huella_pct` de `factores.yaml` para ese número de pisos (opcional, 0 si falta, < 50):
   la parte de la huella útil que el 03 deja sin llenar para el módulo 5 (pasillo, grilla, escalera). Solo pesa
   cuando la huella es el tope; con reserva > 0 el caso lleva una advertencia `reserva_huella_pct …` con los m²
   reservados por piso, y el aviso de alcance dice «menos reserva_huella_pct X %». `recalibrar` no la toca.
3. Núcleo: `nucleo`, `nucleo_desde_pisos` <= pisos, `forzar` con sus dependencias (pasa por encima de
   `activa`), menos `excluir` y lo que dependa de ello. `existe_desde_pisos` quita el espacio.
4. Elegibles del nivel: núcleo + opcionales activos con prioridad >= `umbral_prioridad[nivel]`.
5. Forma: si un espacio del núcleo no cabe en el ancho, el caso no es viable (`geometría: ...`);
   un opcional se descarta con advertencia.
6. Banda: min = núcleo con áreas mínimas; opt y max = elegibles con las áreas del nivel. Un grupo con
   `parametros.max_por_grupo` (estar: 2) deja entrar como mucho ese número de tipos, contando el núcleo:
   quedan los de mayor prioridad. `nucleo` puede ser una condición `{campo, min?, max?}` del brief (la sala
   es núcleo solo sin hijos; con hijos el estar del núcleo es la sala familiar).
   La escalera cuenta siempre su área mínima en cada piso; lo no útil queda fuera.
7. Plantas: `todas` → `baja` → `alta` → `misma_planta_que` → `cualquiera`, de mayor a menor área
   mínima. `alta` intenta el piso superior y baja si no cabe. `cualquiera` va al piso con mayor suma
   de relaciones con lo ya ubicado (desempate: más espacio libre, luego piso menor). Una pieza se
   revisa junto con las que van en su misma planta. Si algo no cabe: `plantas: ...`.
8. Opcionales: mochila con dependencias y capacidad por piso. Puntaje = Σ prioridad × cantidad +
   `peso_afinidad` × Σ relaciones por par de tipos presentes. Búsqueda completa con
   `max_opcionales_completa` candidatos o menos; si hay más, haz de ancho `ancho_haz`. La búsqueda
   completa ordena los subconjuntos por clave (−puntaje, ids) y verifica plantas solo hasta el primero
   factible; la clave de cada subconjunto se calcula una vez.
9. Reparto: t = min(1, t de cada piso, t de los topes); área = min + t·(nivel − min), redondeada
   hacia abajo a 0,1 m², devolviendo el residuo en pasos de 0,1 a los de mayor resto sin pasar el
   área exacta del piso. Lo no útil toma el área de su nivel; la escalera, su mínimo por piso.
   Si el caso no llega a su banda (lo limita el lote o el brief), se resuelve otra vez con lo no útil en
   su área mínima, y se acepta solo si gana área útil: el garaje cede área antes que lo habitable. Si aun así no llega, se agrega la advertencia
   `alcance N % de la banda <nivel>: limitado por <huella | FAR | tope del brief>; quedan fuera X m² útiles`.
10. Topes: útil del lote = `area_construible_m2` × factor (restando antes lo no útil si
    `parqueadero_cuenta_ic`); útil del brief = (`tope_construida_m2` − no útil) × factor.

## Salida (`programa@4`)

```yaml
# Salida del módulo 3. No editar a mano: ...
meta: {esquema: programa@4, modulo: 3, generado, entradas: {brief, envolvente, catalogo, factores: {archivo, sha256_12}}}
perfil: california
factibilidad:                    # resumen, una fila por caso
- {brief, pisos, nivel, viable, util_m2, construida_m2, motivo}
programas:
- id: familia_tipo-p2-opt        # <brief>-p<pisos>-<nivel>
  brief, pisos, nivel, viable, motivo   # motivo empieza por geometría | plantas | envolvente
  metodo_seleccion: completa     # completa | haz
  opcionales_elegidos: [...]
  puntaje                        # puntaje de la mochila
  factor_util
  fraccion_reparto               # t común del reparto (1.0 = todo en el área del nivel)
  banda_util_m2: {min, opt, max}
  tope_util_m2                   # min(banda del nivel, tope del lote, tope del brief)
  util_m2                        # suma de los espacios con computa_util: true
  no_util_m2                     # garaje y demás computa_util: false
  construida_m2                  # util / factor + no útil
  computable_m2                  # construida que cuenta en el índice (FAR): sin lo no útil si
                                 # parqueadero_cuenta_ic es false; sin la escalera si escalera_cuenta_ic es false
  alcance_banda_pct              # util / banda del nivel × 100
  plantas: {1: {util_m2, no_util_m2, capacidad_util_m2}, ...}
  espacios:                      # todas las filas con la misma forma; planta es siempre un piso
  - {id, tipo, zona, area_m2, planta, vertical: null, unidades: 1, lado_min_m, paso, computa_util, cuenta_como}
  - {id: garaje_1, ..., area_m2: 40.0, unidades: 2, lado_min_m: 6.0, ...}   # agrupar: una fila (área × unidades);
                                 # lado_min_m = el del rectángulo de plazas lado a lado
  - {id: escalera_1_p1, ..., area_m2: 5.5, planta: 1, vertical: escalera_1, ...}   # una fila por piso
  - {id: escalera_1_p2, ..., area_m2: 5.5, planta: 2, vertical: escalera_1, ...}
  relaciones:                    # mismo piso (o el mismo vertical, directa), relación distinta de nula
  - [sala_1, comedor_1, directa]
  - [escalera_1_p1, escalera_1_p2, directa]
  advertencias: []               # alcance, parqueaderos_min, núcleo excluido, monotonía, geometría, forzar
```

## Pruebas

`tests/m3_programa/`: validación, etapa 2 (pisos, ancho, banda calculada), plantas, mochila
(`test_haz_vence_a_voraz`), reparto (`test_reparto_sobrante`) y motor (6 casos del ejemplo,
determinismo byte a byte, núcleo sin I/O, CLI), `test_recalibrar` (crítica 4), caso de uso con un
almacén en memoria (`test_aplicacion`) y la búsqueda completa contra la versión ingenua con 25
catálogos al azar (`test_completa_igual_a_la_ingenua`).

## Recalibración de factores (crítica 4)

```python
from programa_34.m3_programa.recalibrar import recalibrar
nuevo = recalibrar(factores, [{"pisos": 2, "muros_pct": 9.5, "circulacion_pct": 13.0}], "2026-12-07")
```

- Promedia lo medido por número de pisos y aplica `nuevo = (1 − alfa) × actual + alfa × medido`
  (`recalibracion.alfa`, 0,2 en california), redondeado a 0,001.
- Devuelve una copia: no modifica la entrada ni escribe archivos. Escribir `factores.yaml`
  (con control de concurrencia) le toca al adaptador del módulo 7.
- Cada campo que cambia agrega a `historial` `{fecha, pisos, campo, antes, medido, despues, plantas_usadas}`
  y el piso queda con `fuente: calibrado`. Los pisos sin medidas no cambian.
