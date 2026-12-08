# Módulo 4 — Variantes → `04_variantes.yaml`

**Entradas:** `proyectos/<id>/03_programa.yaml` (`programa@3`; solo los programas con `viable: true`) y
`datos/perfiles/<perfil>/catalogo_espacios.yaml`, donde `<perfil>` sale del campo `perfil` del 03. Del
catálogo se usan la sección `alternativas` (`n_max`, `redondeo_area_hash_m2`, `fusiones`, `intercambios`,
`implantacion`) y, para los intercambios, `espacios` y `relaciones`.

## Uso

```bash
pip install -r requirements.txt          # pyyaml, pytest y networkx==3.6.1 (Python 3.12)
python -m programa_34.m4_variantes proyectos/ejemplo
python -m programa_34.m4_variantes proyectos/ejemplo --raiz . --generado 2026-12-07T00:00:00Z
python -m pytest tests/m4_variantes
```

- `--raiz`: carpeta donde está `datos/` (por defecto, la actual). Las rutas de `meta.entradas` son relativas a ella.
- `--generado`: fija `meta.generado` (para comparar corridas byte a byte).
- Si la validación falla, imprime **todos** los errores (archivo, campo y lo esperado) y sale con código 2 sin escribir nada.

## Pasos

1. **Programas idénticos:** grafo no dirigido del programa (nodo = `"<tipo>|<área redondeada a 0,5>|<planta>"`,
   la escalera con planta `"1-2"`; arista = `relacion`). Clave = `weisfeiler_lehman_graph_hash` recortado a 12;
   si dos claves coinciden se confirma con `is_isomorphic`. Queda el de mayor puntaje (empate: id menor).
2. **Alternativas:** fusiones (contraen nodos, suman áreas, unen relaciones; D1, D2, D3) e intercambios
   (área de catálogo × factor de escala del reemplazado; D6, D6b). Se combinan si no comparten tipos.
   Lo que viola una regla va a `descartadas`; lo que no aplica (falta un tipo) no se reporta.
   Reglas agregadas el 2026-12-07 (bugs B1 a B3):
   - Una fusión solo une partes con el mismo `computa_util` (el catálogo lo valida y, si un programa no
     coincide, la fusión se descarta con "mezcla espacios útiles y no útiles").
   - El espacio fusionado **cubre** los tipos que absorbe (campo `cubre` del cambio): cumple el `requiere` y
     el `misma_planta_que` de otros espacios. Así `great_room` sigue siendo la cocina que pide la despensa.
   - Después de cada alternativa se revisan las dependencias de todos los espacios contando los tipos
     cubiertos (`comprobar_dependencias`); un intercambio que quita un tipo requerido se descarta.
   - Un intercambio se descarta si el id `<a>_1` ya existe; en el catálogo, el `en` de una fusión no puede
     ser un tipo de `espacios` ni el `en` de otra fusión.
3. **Implantación:** producto de `alternativas.implantacion` en el orden del catálogo. Un parámetro cuyo
   nombre es un tipo del catálogo (la escalera) solo varía si el programa tiene ese tipo en varios pisos.
4. **Deduplicación global** (misma clave, misma implantación e isomorfo; gana el de menos cambios, luego el de
   mayor puntaje, luego el id menor) **antes** de recortar, y **selección de máxima diversidad** hasta `n_max`
   por programa: grafo aún no elegido → mayor distancia mínima → mayor suma de distancias → orden canónico.
   Distancia = alternativas en la diferencia simétrica + parámetros de implantación distintos.

Los espacios de cada variante no se copian: solo se guardan los `cambios` respecto al programa de origen,
en el orden en que hay que aplicarlos (primero intercambios, luego fusiones).

## Arquitectura

Tres capas, igual que el módulo 3:

1. **Adaptador** (`__main__.py`): arma un `AlmacenLocal` sobre `--raiz`, pone la hora en `generado` e imprime
   el resumen. Un handler de Lambda haría lo mismo con un almacén de S3 (`programa_34/comun/almacen.py`).
2. **Caso de uso** (`aplicacion.py`): `ejecutar(almacen, proyecto, generado)` lee `03_programa.yaml` y el
   catálogo de su perfil por el almacén, calcula los `sha256_12`, llama al núcleo y escribe `04_variantes.yaml`.
3. **Núcleo** (el resto): recibe dicts y devuelve dicts, de forma determinista y sin I/O. No conoce ids de espacios.

| Archivo | Qué hace |
|---|---|
| `__main__.py` | CLI: almacén local, hora actual y resumen impreso |
| `aplicacion.py` | `ejecutar(almacen, proyecto, generado)` por el puerto `Almacen` |
| `validacion.py` | Valida 03_programa.yaml y el catálogo (incluida `alternativas`); junta todos los errores |
| `modelos.py` | Dataclasses inmutables (Programa, Espacio, Planta, TipoCatalogo, Fusion, Intercambio, Alternativas) y ayudas de planta (`pisos_de`, `texto_planta`, `planta_yaml`, `id_variante`) |
| `grafo.py` | Programa → `networkx.Graph`, `clave_grafo`, confirmación isomorfa |
| `alternativas.py` | Fusiones, intercambios y sus combinaciones, con `cambios` y `descartadas` |
| `implantacion.py` | Combinaciones de implantación según los pisos |
| `candidatos.py` | `Candidato` y `candidatos_de_programa`: grafos × implantaciones (reutiliza el grafo base del paso 1) |
| `seleccion.py` | Deduplicación de programas y de candidatos, selección de máxima diversidad |
| `motor.py` | `generar(programas, catalogo)` (pasos 1 a 4) y `generar_variantes(programa_yaml, catalogo, generado, entradas) -> dict` |
| `salida.py` | Arma `04_variantes.yaml` (`variantes@1`) |

## Salida (`variantes@1`)

`meta`, `perfil`, `resumen` {programas, candidatos, variantes, duplicados, descartadas}, `variantes` (id
`<programa>-vN`, `programa`, `clave_grafo`, `puntaje_programa`, `cambios`, `implantacion`, `rasgos`),
`duplicados` ({programa, igual_a} o {variante_candidata, igual_a, igual_a_variante}) y `descartadas`
({programa, alternativa, motivo}).

- Filas de `cambios`: cada una empieza con `alternativa` (el id de la alternativa del catálogo), para que el
  módulo 5 saque de ahí el tipo, la zona, el `lado_min_m` y el `paso` del espacio nuevo sin leer su id.
  - Fusión: {alternativa: <fusiones[].id>, fusionar: [ids], en, area_m2, planta, cubre: [tipos absorbidos]}.
  - Intercambio: {alternativa: "<de>-><a>", intercambiar: id, por: id, area_m2, planta}.
- Duplicados de candidatos: `variante_candidata` e `igual_a` son ids de candidato `<programa>-cN` (posición
  canónica interna; no aparecen en `variantes`). `igual_a_variante` es el id `<programa>-vN` del conservado
  si quedó elegido, o `null` si `n_max` lo dejó fuera. Los duplicados de programas no llevan ese campo. Los programas van por `puntaje_programa` descendente y sus variantes en orden de selección.
`puntaje_programa` es el del módulo 3: el módulo 4 no vuelve a puntuar.
