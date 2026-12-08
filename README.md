# programa_34

Módulos **3 (Programa)** y **4 (Variantes)** del *Workflow de diseño de planta arquitectónica* (ver [doc/](doc/)).
Están hechos para usarse solos y para copiarse después al workflow completo (módulos 0 a 7).

```
0 Brief → 1 Sitio → 2 Envolvente → [3 Programa → 4 Variantes] → 5 Distribución → 6 Aberturas → 7 Evaluación
```

## Estructura

| Carpeta | Qué contiene | ¿Se edita? |
|---|---|---|
| `doc/` | Especificación del workflow (PDF) | — |
| `datos/` | Conocimiento en YAML: perfiles (catálogo y factores por referencia, hoy `california`), normativa, referencias | Sí |
| `programa_34/comun/` | Utilidades compartidas: carga y escritura de YAML, encabezado `meta`, hashes SHA-256, errores y vocabulario de validación, perfil (`perfil_de`, `ruta_perfil`), ayudas de los CLI y el puerto de almacenamiento (`Almacen`, `AlmacenLocal`) | Código |
| `programa_34/m3_programa/` | Módulo 3: motor de grafo → `03_programa.yaml` | Código |
| `programa_34/m4_variantes/` | Módulo 4: variantes y deduplicación → `04_variantes.yaml` | Código |
| `tests/` | Pruebas por módulo (una por crítica en el módulo 3) | Código |
| `proyectos/<id>/` | Un lote por carpeta: entradas `00_`/`02_` y salidas `03_`/`04_` | Solo las entradas |

## Contrato entre módulos

- Cada módulo lee YAML y escribe **un** YAML.
- Cada archivo lleva un encabezado `meta` con `esquema`, `modulo`, `generado` y `entradas` (con la ruta y los primeros 12 caracteres del SHA-256 de cada entrada).
- Las unidades van en el nombre del campo (`_m`, `_m2`, `_pct`, `_grados`).
- Los nombres van en español y en `snake_case`, con ids estables (`dorm_2`).
- El YAML es simple: sin anclas ni tabulaciones.

## Integración con el workflow completo

Para integrar, se copian `programa_34/comun`, `programa_34/m3_programa` y `programa_34/m4_variantes`, junto con sus archivos en `datos/`.
Las entradas `00_brief.yaml` y `02_envolvente.yaml` de `proyectos/ejemplo/` se escriben a mano. En el workflow completo las generan los módulos 0 y 2.
