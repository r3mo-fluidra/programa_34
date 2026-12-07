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
3. **Implantación:** producto de `alternativas.implantacion` en el orden del catálogo. Un parámetro cuyo
   nombre es un tipo del catálogo (la escalera) solo varía si el programa tiene ese tipo en varios pisos.
4. **Deduplicación global** (misma clave, misma implantación e isomorfo; gana el de menos cambios, luego el de
   mayor puntaje, luego el id menor) **antes** de recortar, y **selección de máxima diversidad** hasta `n_max`
   por programa: grafo aún no elegido → mayor distancia mínima → mayor suma de distancias → orden canónico.
   Distancia = alternativas en la diferencia simétrica + parámetros de implantación distintos.

Los espacios de cada variante no se copian: solo se guardan los `cambios` respecto al programa de origen,
en el orden en que hay que aplicarlos (primero intercambios, luego fusiones).

## Arquitectura

Solo `__main__.py` lee y escribe archivos; calcula `generado` y los `sha256_12` y se los pasa al núcleo.
El resto recibe dicts y devuelve dicts, de forma determinista. El código no conoce ids de espacios.

| Archivo | Qué hace |
|---|---|
| `validacion.py` | Valida 03_programa.yaml y el catálogo (incluida `alternativas`); junta todos los errores |
| `modelos.py` | Dataclasses inmutables: Programa, Espacio, Planta, TipoCatalogo, Fusion, Intercambio, Alternativas |
| `grafo.py` | Programa → `networkx.Graph`, `clave_grafo`, confirmación isomorfa |
| `alternativas.py` | Fusiones, intercambios y sus combinaciones, con `cambios` y `descartadas` |
| `implantacion.py` | Combinaciones de implantación según los pisos |
| `seleccion.py` | Deduplicación de programas y de candidatos, selección de máxima diversidad |
| `motor.py` | `generar_variantes(programa_yaml, catalogo, generado, entradas) -> dict` |
| `salida.py` | Arma `04_variantes.yaml` (`variantes@1`) |

## Salida (`variantes@1`)

`meta`, `perfil`, `resumen` {programas, candidatos, variantes, duplicados, descartadas}, `variantes` (id
`<programa>-vN`, `programa`, `clave_grafo`, `puntaje_programa`, `cambios`, `implantacion`, `rasgos`),
`duplicados` ({programa, igual_a} o {variante_candidata, igual_a}) y `descartadas` ({programa, alternativa,
motivo}). Los programas van por `puntaje_programa` descendente y sus variantes en orden de selección.
`puntaje_programa` es el del módulo 3: el módulo 4 no vuelve a puntuar.
