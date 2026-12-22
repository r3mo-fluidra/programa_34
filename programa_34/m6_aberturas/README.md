# Módulo 6: aberturas

Pone puertas, vanos y ventanas en cada planta del 05. Escribe `06_aberturas.yaml` (`aberturas@1`), que el módulo 7
evalúa.

```
python -m programa_34.m6_aberturas proyectos/<id> [--raiz .] [--generado ...] [--aceptar-desactualizado]
```

## Entradas

| archivo | contrato |
|---|---|
| `proyectos/<id>/05_plantas.yaml` | `plantas@2` |
| `proyectos/<id>/02_envolvente.yaml` | `envolvente@1` |
| `proyectos/<id>/01_sitio.yaml` | `sitio@1` |
| `datos/perfiles/<perfil>/aberturas.yaml` | `datos_aberturas@1` |

Vigencia en cadena: el 05 tiene que haberse hecho con el 02 actual, y el 02 con el 01 actual. Si no, el módulo
sale con 2. Con `--aceptar-desactualizado`, solo avisa.

`aberturas.yaml` se valida entero antes de usarlo (`datos.py`). Toda lista de tipos se revisa contra las claves de
`espacios`; esto incluye `hacia`, `evitar`, `desde_tipos`, `bano_de_dormitorio`, `bano_de_habitable`,
`puerta_patio*` y `puerta_accesible`. Así una errata es error y no cambia el resultado en silencio.

## Pasos por planta (`aberturas.py`)

1. **Muros.**
   - Los muros compartidos salen de los rectángulos del 05.
   - Un muro es exterior si nada del mismo piso lo toca del otro lado.
   - Cada muro exterior mira a un lado del lote del 01 y lleva su distancia al lindero.
2. **Interiores.**
   - Una abertura por cada par comunicado en las `adyacencias` del 05.
   - Los satélites abren solo a su anfitrión.
   - Las puertas quedan a un marco o más de las esquinas, con barridos que no chocan.
   - R328.1.3: en el nivel de entrada, un dormitorio y un baño llevan hoja de `puerta_accesible.hoja_m`.
3. **Exteriores.**
   - La puerta principal, a la vía, en el frente primero.
   - El portón del garaje, a la vía.
   - La puerta al patio. Si no cabe, sale un aviso.
4. **Ventanas.**
   - Luz y ventilación (R325).
   - Egreso de los dormitorios (R319), con neto según la operación y una hoja mínima.
   - Cerca del lindero, la tabla R302.1(1) o (2), según `rociadores` en la normativa.
5. **Recorridos (`recorridos.py`).**
   - Un grafo de aberturas pesado con distancias Manhattan dentro de cada espacio.
   - Las escaleras de pisos seguidos se unen con `tramo_escalera_m`.
   - Si una circulación tiene varios rectángulos, el paso entre ellos se busca en sus bordes compartidos de al menos
     `paso_min_m`: los extremos, el punto medio y la proyección de cada puerta.
   - Los recintos `evitar` pesan `RODEO`: el camino los cruza solo si no hay otro.
6. **Fallas.** Lo que no se cumple va a `fallas` de la planta y no detiene la corrida.

## Salida (`06_aberturas.yaml`)

- `meta`: esquema, módulo, `generado` y `entradas` con `sha256_12`.
- `perfil` y `resumen`: número de plantas, `sin_fallas`, aberturas, ventanas, `plantas_con_cruces` y
  `fallas_por_regla`.
- `advertencias`: textos, por ejemplo los de R302.6 del garaje o una circulación partida.
- `ventilacion_mecanica_norma`: la cita general.
- `plantas[]`, una por planta del 05:
  - `aberturas[]`: `id`, `piso`, `clase` (puerta, vano, cortafuego, principal, portón…), `entre` (dos espacios o
    `exterior`), `ancho_m` (la hoja), `paso_libre_m`, `de_m`, `a_m`, `abre_hacia`, `operacion`, `bisagra`, `montaje`.
    Los bolsillos llevan además `cavidad_m`, y las cortafuego, `herrajes`.
  - `ventanas[]`: `id`, `piso`, `recinto`, `fachada`, `posicion`, `de_m`, `a_m`, `ancho_m`, `alto_m`, `antepecho_m`,
    `operacion`, `egreso`.
  - `cumplimiento[]`, por recinto: área, luz y ventilación pedidas y logradas, `egreso` (o null si no aplica) y `ok`.
  - `ventilacion_mecanica[]`: `recinto`, `equipo`, `con_ventana`, `norma` (por tipo de recinto).
  - `recorridos[]`: `recorrido`, `hacia`, `largo_m`, `pasa_por` y `cruza`. Los que salen de varios recintos
    (`desde_tipos`) llevan también `desde`. Los que llegan al exterior (`hacia_salidas`, como `evacuacion`) llevan
    `salida`: el id de la puerta. Si no hay camino, `largo_m` es null; en esa fila `hacia` es `exterior` en los de
    salida y `-` en los demás.
  - `cruces`: el total de recintos `evitar` cruzados.
  - `fallas[]`: `regla`, `recinto` y `detalle`. Las reglas posibles son las de `comun/codigos_falla.DEL_06`.

Los cambios al contrato son solo aditivos. El módulo 7 valida el 06 que lee, incluido que cada `regla` esté en
`DEL_06`.
