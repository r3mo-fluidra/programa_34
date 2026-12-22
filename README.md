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
| `datos/` | Conocimiento en YAML: perfiles (catálogo, factores y alternativas por referencia, hoy `california`), normativa, referencias | Sí |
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
- Cada módulo exige la versión exacta de `meta.esquema` de cada entrada (`programa_34/comun/esquemas.py`):
  `brief@3`, `envolvente@1`, `catalogo@4`, `factores@1`, `alternativas@3` y `programa@4`; escribe `programa@4` y `variantes@5`.
  La meta de calidad de las salidas está en `doc/meta_v1.md` y se verifica con `tests/meta/`.
- El módulo 4 exige que el catálogo sea el mismo con el que corrió el módulo 3 (por su hash en `meta.entradas`).
- Cualquier entrada inválida (falta, YAML roto, otro esquema, tipos inesperados, rutas fuera de la raíz) termina
  con código 2 y la lista completa de errores, sin escribir nada.

## Cambios al plan general del workflow (2026-12-08)

El PDF de `doc/` es el plan general. Estas decisiones lo actualizan (detalle en `doc/plan_catalogo.md`):

- **El catálogo no es un módulo.** Los módulos 0–7 corren por lote y escriben `proyectos/<id>/NN_*.yaml`; el
  catálogo corre por perfil y lo leen varios módulos (3, 4 y luego 6). No lleva número: su código vive en
  `programa_34/comun/`. Para ver sus avisos: `python -m programa_34.comun.catalogo_cli revisar <perfil>` (E1a).
- **Nada generado vive en `datos/`.** Refuerza la convención 1 del PDF.
- **`datos/` va por perfil:** `datos/perfiles/<perfil>/` (catálogo, factores, alternativas y, con el módulo 5,
  distribución), no archivos sueltos en `datos/`.
- **Módulos 5 y 6:** `datos/perfiles/<perfil>/distribucion.yaml` lleva, por tipo de espacio, `exige_fachada`,
  `proporcion_max` y forma de escalera; por par de espacios, el tipo de vínculo (puerta, vano o abierto); y los
  parámetros del algoritmo (grilla, tolerancia, pesos). Va aparte para no cambiar el hash del catálogo, que el
  módulo 4 compara con el del 03.
- **Cada capa del catálogo entra con el módulo que la usa:**

  | Capa | Llega por | Cuándo |
  |---|---|---|
  | Norma | `normativa/` → `02_envolvente.yaml` → m3, m4, m5 (`norma_minimos` sale del catálogo) | Con los módulos 1–2 |
  | Arquetipo de hogar | preset → m0; cambios al catálogo → m3 y m4 | Con el módulo 0 |
  | Sistema constructivo | `factores.yaml` por perfil | Con el segundo perfil |
  | `fuente` y calibración | `referencias/` | Con el módulo 7 |

## Instalar y exportar a otro proyecto

El código es un paquete Python instalable (`pyproject.toml`, Python 3.12 o más; probado también con 3.14):

```bash
pip install /ruta/a/programa_34            # o: pip install "programa_34 @ git+https://github.com/<org>/programa_34"
programa34-m3 proyectos/<id> --raiz /ruta/al/proyecto
programa34-m4 proyectos/<id> --raiz /ruta/al/proyecto
programa34-m5 proyectos/<id> --raiz /ruta/al/proyecto
```

El paquete no trae datos. El proyecto que lo use necesita, bajo `--raiz`:

```
datos/perfiles/<perfil>/catalogo_espacios.yaml   # catalogo@4
datos/perfiles/<perfil>/factores.yaml            # factores@1
datos/perfiles/<perfil>/alternativas.yaml        # alternativas@3
datos/perfiles/<perfil>/distribucion.yaml        # distribucion@1 (módulo 5)
proyectos/<id>/00_brief.yaml                     # brief@3 (en el workflow completo, módulo 0)
proyectos/<id>/02_envolvente.yaml                # envolvente@1 (en el workflow completo, módulo 2)
```

Desde código (por ejemplo, un handler de Lambda con un almacén de S3 que implemente `leer`, `existe` y `escribir`):

```python
from programa_34.m3_programa import aplicacion as m3
from programa_34.m4_variantes import aplicacion as m4
from programa_34.m5_distribucion import aplicacion as m5
m3.ejecutar(almacen, "proyectos/<id>", generado)   # escribe proyectos/<id>/03_programa.yaml
r = m4.ejecutar(almacen, "proyectos/<id>", generado)   # escribe proyectos/<id>/04_variantes.yaml
r.advertencias                                     # avisos para el log
m5.ejecutar(almacen, "proyectos/<id>", generado)   # escribe proyectos/<id>/05_plantas.yaml
```

Las entradas `00_brief.yaml` y `02_envolvente.yaml` de `proyectos/ejemplo/` se escriben a mano. En el workflow completo las generan los módulos 0 y 2.
