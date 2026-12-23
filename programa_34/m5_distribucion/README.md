# Módulo 5 — Distribución → `05_plantas.yaml`

Convierte el grafo de cada variante del `04_variantes.yaml` en recintos rectangulares dentro del polígono de cada
piso. Diseño, decisiones D-M5-n (revisadas el 2026-12-09, §7 bis) y criterios M5-n: `doc/handoff_modulo5.md`.

**Entradas:** `proyectos/<id>/04_variantes.yaml` (`variantes@5`), `proyectos/<id>/03_programa.yaml` (solo su hash:
vigencia del 04), `proyectos/<id>/02_envolvente.yaml` (`envolvente@1`: polígonos por piso, rectangulares en la v1;
`huella_max_m2`, `area_construible_m2`, `pisos_max`), `datos/perfiles/<perfil>/catalogo_espacios.yaml` (ids y pares
negativa para validar), `datos/perfiles/<perfil>/distribucion.yaml` (`distribucion@1`) y
`datos/perfiles/<perfil>/aberturas.yaml` (solo los criterios de acceso del m6, por `comun/acceso.py`: `paso_min_m`,
`una_abertura` y `bano_de_dormitorio`).

**Criterios del m6 como reglas duras** (plan de m4/m5, paso A): `circulacion` (la circulación de cada piso es una
sola pieza con pasos de al menos `paso_min_m`; un recinto no hace de puente), `bano` (cada dormitorio llega a un baño
completo sin cruzar otro dormitorio ni un satélite) y, en `conexion`, un satélite de una abertura (closet, despensa,
medio baño) nunca es de paso. Así el 05 no aprueba lo que el 06 rechaza.

**Vigencia:** el 04 debe haberse hecho con el 03, el 02 y el catálogo actuales; si no, código 2 (o advertencia con
`--aceptar-desactualizado`).

## Uso

```bash
python -m programa_34.m5_distribucion proyectos/ejemplo --generado 2026-12-08T00:00:00Z   # o programa34-m5
python -m pytest tests/m5_distribucion
```

## Algoritmo (v1)

Por variante, en celdas de `grilla_m` desde la esquina del polígono del piso 1 (la vía es el lado de `y` mínima):

1. **Huella:** del ancho del polígono hasta 4,8 m menos (se prueban); el largo sale del empaque. El piso `k` va
   dentro del `k-1`; la planta alta puede perder hasta 2,4 m en la franja sin escalera.
2. **Pasillo longitudinal** (`ancho_pasillo_m`) que parte el piso en dos franjas; misma posición en todos los pisos.
   Con lo social hacia el fondo o un lateral se prueba además una **franja social** de ancho completo al fondo del
   piso 1 (el pasillo llega hasta ella).
3. **Escalera** (U) fija en el piso 1 y copiada arriba, nunca en la fila de la vía: contra el muro exterior de una
   franja, con su lado corto (descanso) hacia el pasillo.
4. **Orden guiado por el grafo:** objetivo de 0 (vía) a 1 (fondo) por fachada, zona e implantación, suavizado con
   los vecinos por `directa`; los satélites (closets, despensa, cuarto de máquinas) van con su anfitrión
   atravesable, la suite con su dormitorio y el baño compartido entre sus dormitorios.
5. **Reparto en franjas:** por avance o por zonas (servicio con el garaje; entrada y privado en la otra) y
   equilibrio de largos (moviendo bloques enteros).
6. **Empaque en filas** (árbol de cortes de dos niveles): recinto solo, anfitrión con pila de satélites, varios
   lado a lado, o fila parcial (lo que sobra, hacia el pasillo, es circulación); las filas se estiran para cerrar
   huecos.
7. **Búsqueda:** cada combinación (pasillo × franja social × escalera × reparto) con el orden inicial y después
   búsqueda local sobre los mejores (perturbar el orden de un piso; se acepta si no empeora reglas duras, de forma,
   huella y puntaje). Presupuesto: `algoritmo.intentos` por variante (300: ~20 s el ejemplo). Determinista (semilla = sha256 del id).

Reglas duras y métricas: `reglas.py` (validador independiente del generador, sobre la planta en metros) y
`metricas.py`. Una variante sin planta válida va a `sin_planta` con el conteo de fallas.

| Archivo | Qué hace |
|---|---|
| `__main__.py` | CLI |
| `aplicacion.py` | `ejecutar(almacen, proyecto, generado, aceptar_desactualizado=False)` |
| `motor.py` | `generar_plantas(datos, archivos, generado, entradas)`: núcleo sin I/O |
| `validacion.py` | `distribucion.yaml`, variantes del 04, polígonos rectangulares y vigencia |
| `modelos.py` | `Config`, `Espacio`, `Contexto` (vínculos, fachada, proporción, área de referencia) |
| `geometria.py` | Rectángulos (solape, contención, muro compartido, bordes) |
| `empaque.py` | `repartir` y `empacar` (filas de una franja) |
| `bolsillos.py` | bolsillos de circulación como closets de guardado (`anexos`, decisión D1) |
| `zonificacion.py` | Objetivo vía–fondo, orden guiado por el grafo, satélites y suite, perturbación, semilla |
| `generador.py` | Huella, pasillo, escalera, reparto, franja social y equilibrio: construye una planta por combo |
| `busqueda.py` | `distribuir`: combinaciones, búsqueda local y elección de la mejor planta válida |
| `casa_en_l.py` | Vacío de esquina y recorte del pasillo junto a él (funciones puras, de arriba abajo) |
| `vigas.py` | Vigas declaradas del piso alto, dinteles y tramos sin apoyo (rediseño R2; solo medida) |
| `reglas.py` | Reglas duras y grafo de comunicación (networkx) |
| `metricas.py` | Puntaje, `medido` y `adyacencias` |
| `salida.py` | `plantas@2` |
| `esquema/` | Etapa Z1 del plan por zonas (`doc/plan_m5_zonas_ejes.md`): `esquemas(ctx, poligonos, frente, config)` da los 3 mejores esquemas de zonas y ejes de una variante (bloques por zona, ejes comunes a los pisos, conexiones, exteriores y envolvente). Sección `esquema` de `distribucion.yaml` (`activo: false`); en Z1 no escribe en el 05 (decisión E2). Dibujo: `herramientas/dibujar_esquema.py` |
