# Plan: modularizar el catálogo (y los perfiles)

Fecha: 2026-12-08. **Estado: aprobado solo E1a, reducida** (ver "Revisión del 2026-12-08" abajo, que manda sobre
el resto del documento donde se contradigan). E2 a E6 quedan escritos para cuando llegue el segundo perfil
o el segundo arquetipo de hogar (decisión del usuario, 2026-12-08). Críticas del plan: arquitectura 7,3 y
código 7,6. Este documento ya incorpora sus correcciones.

## Revisión del 2026-12-08 (aprobada por el usuario)

Segunda ronda de críticos sobre dónde encaja el catálogo en el workflow (arquitectura 6,5 y código 6 al análisis
inicial; se aplicaron sus correcciones).

**El catálogo no es un módulo.** Los módulos 0–7 corren por lote y escriben `proyectos/<id>/NN_*.yaml`; el catálogo
corre por perfil y lo leen varios módulos. No lleva número ni paquete propio: el código vive en `comun/`.
**Regla: nada generado vive en `datos/`.**

**E1a reducida** (unos 5 archivos; 03 y 04 iguales byte a byte):
1. `comun/catalogo.py`: constante `NOMBRE = "catalogo_espacios.yaml"` (la usan los dos `aplicacion.py`) y
   `revisar_catalogo(d) -> list[str]`, pura, con avisos que no fallan:
   - espacios sin relaciones;
   - tipos que nada activa;
   - lado² mayor que el área mínima;
   - `directa` entre tipos con plantas fijas distintas (`baja` y `alta`), salvo la escalera;
   - par repetido o contradictorio en `relaciones`;
   - espacio `paso: propio` sin relación con circulación (entrada, escalera u otro atravesable).
   Los que ya cubra `validar_catalogo` no se repiten.
2. `m4_variantes/modelos.py` y `siempre_presente` usan `POR_DEFECTO_ESPACIO` en lugar de repetir los valores.
3. Prueba que compara los avisos de California con la lista esperada (un aviso nuevo se nota).
4. `programa_34/comun/catalogo_cli.py`: `python -m programa_34.comun.catalogo_cli revisar <perfil> [--raiz]`,
   avisos a stdout; código 1 si el catálogo no valida. Reutiliza `perfil_de`, `ruta_perfil` y `AlmacenLocal`.

**Pasa a E3:** valores por defecto en YAML (C4: sería una entrada nueva en `meta.entradas`, cambia el 03 y suma un
GET a S3), el resolutor de capas y el comando `resolver` (C6: con una sola capa el resuelto es el mismo archivo).
Cuando llegue, imprime a stdout; `--salida` solo fuera de `datos/` y con cabecera "generado, no editar".

**Datos para m5 y m6: opción A.** `datos/perfiles/<perfil>/distribucion.yaml` (el PDF ya lo prevé como entrada del
módulo 5), validado contra los ids del catálogo, como `alternativas.yaml`. No toca el hash del catálogo, ni el 03,
ni el 04. Es un archivo de `datos/`, no una salida del 5, así que el módulo 6 también puede leerlo.
- Por tipo de espacio: `exige_fachada` (en habitables es norma, IRC R303), `proporcion_max`, forma de escalera.
- Por par de espacios: tipo de vínculo (puerta, vano o abierto).
- Del algoritmo: grilla, tolerancia de área, proporción por defecto y pesos.
Se descartaron B (campos en el catálogo + hash por consumidor: `catalogo@5`, `programa@5`, `variantes@6` y C5)
y C (hash parcial: mismo costo que B). E1b no tiene que ir antes del módulo 5.

**Cada eje entra con su consumidor:**

| Eje | Llega por | Cuándo |
|---|---|---|
| Biblioteca + mercado (incluye `alternativas.yaml` y `humedos`) | catálogo y alternativas | E3, segundo perfil |
| Norma | `normativa/` → `02_envolvente.yaml` → m3, m4, m5; `norma_minimos` sale del catálogo | Con los módulos 1–2 |
| Sistema constructivo | `factores.yaml` por perfil | E4 (perfil con mampostería) |
| Arquetipo | preset → m0; delta → m3 y m4 | Con el módulo 0 |
| Unidades | conversión en origen | E3–E4 |
| `fuente` y calibración | `referencias/` | Con el módulo 7 |
| Tipología (opcional) | m0 y m2 | Más adelante |

## Qué ganamos (y qué no)

- **De inmediato (E1a):**
  - un espacio nuevo con 5–6 campos en vez de ~15;
  - los valores por defecto en un solo lugar (datos, no Python);
  - revisión automática del catálogo como prueba;
  - una sola lectura del catálogo para m3 y m4;
  - un comando que muestra el catálogo resuelto.
- **Solo si crecemos (E2–E6):**
  - un perfil o arquetipo nuevo se escribe como diferencias, no como copia;
  - una relación universal se corrige una vez;
  - se sabe de qué capa salió cada valor.
- **No ganamos:**
  - velocidad: el catálogo cuesta ~1 ms, menos del 2 % de m3 y del 0,4 % de m4;
  - mejores casas;
  - capacidades nuevas: todo se puede hacer hoy copiando archivos, solo que más caro y con más errores.

## Problema

Cada espacio de `datos/perfiles/california/catalogo_espacios.yaml` (`catalogo@4`: 22 espacios, 46 relaciones)
mezcla en una sola línea lo que el espacio es, cómo es en el mercado y qué necesita el hogar. Por eso:

- un perfil nuevo copia todo;
- nada avisa de un espacio sin relaciones o sin uso;
- `humedos` vive en alternativas;
- las fusiones mezclan lo universal con lo del mercado.

## Ejes del dominio (para E2; las críticas agregaron norma y sistema constructivo)

| Eje | Contiene | Ejemplo |
|---|---|---|
| Biblioteca (`datos/espacios/`) | `zona`, `paso`, `requiere`, `misma_planta_que`, `agrupar`, `humedo`, `grupo`; relaciones y fusiones universales | dorm–baño directa; garaje–dorm negativa; medio baño–cocina negativa; `suite`, `cocina_comedor`, `planta_abierta` |
| Mercado / perfil | áreas, lado de mercado, `planta`, `prioridad`, tope `max_por_grupo`, costumbres (medio baño desde 2 pisos, sala núcleo sin hijos), relaciones y fusiones de mercado | garaje→mudroom→cocina; `great_room`, `lavanderia_mudroom` (EE. UU.) |
| Tipología (mezcla) | lo que cambia una tipología sobre cualquier mercado | casa de playa (social arriba), ADU |
| Arquetipo de hogar | valores por defecto del brief **y** delta (espacios extra, `prioridad`, `nucleo`, relaciones) | multigeneracional: suite abajo, cocineta |
| Norma por jurisdicción | `norma_minimos`, qué es habitable, reglas de cómputo; cadena `irc → crc → ciudad` | la cocina no es habitable (IRC/CRC) |
| Sistema constructivo | `factores.yaml` por sistema | madera ~8 % de muros, mampostería ~12 % |

## Decisiones (recomendadas, pendientes de confirmar al empezar E2)

- **C1 / D-B.** El arquetipo es un preset del brief más un delta, con el mismo formato que el delta de perfil.
  El brief siempre gana. El 03 registra el arquetipo y los campos que tomó de él.
- **C2.** `extiende: [capas]` es una lista ordenada de mezclas (mercado + tipología), sin ciclos; `quitar: [ids]`.
- **C3 / D-C. Delta de relaciones estricto:**
  - un id desconocido es error;
  - quitar un espacio que sigue referenciado (`requiere`, `misma_planta_que`, parte de fusión, relación) es error;
  - las relaciones pueden ser condicionales (`si: {pisos: 1}`);
  - clave por par no ordenado;
  - el resuelto anota el `origen` de cada relación.
- **C4.** Los valores por defecto viven en `datos/espacios/_por_defecto.yaml`. El resolutor los llena, así los
  modelos dejan de repetir `.get(..., defecto)` (hoy lo hacen `m4_variantes/modelos.py` y
  `POR_DEFECTO_ESPACIO` en `comun/catalogo.py`).
- **C5. Hash canónico del resuelto:**
  - es el principal en `meta.entradas.catalogo`;
  - los hashes por archivo quedan para auditoría;
  - sin `sort_keys`, porque el orden es semántico (`orden_topologico`, `relaciones_orden`);
  - sin `meta`, o con las fechas normalizadas;
  - hay que decidir si `fuente` entra en el hash;
  - m3 y m4 usan la misma función.
- **C6.** `python -m programa_34.catalogo resolver <perfil>` escribe `catalogo_resuelto.yaml`.
- **C7 / D-D.** Sin caché en Lambda: no ahorra el GET a S3, que es lo que domina.
- **C8.** Los orígenes en `meta` obligan a cambiar `construir_meta` (`comun/meta.py`): `programa@5` y
  `variantes@6`. Los 03 que ya existen se regeneran.
- **C9.** La revisión automática es una prueba que da **advertencias**, no fallas. Revisa:
  - espacios sin relaciones;
  - tipos que nada activa;
  - contradicciones entre capas;
  - fusiones con partes ausentes;
  - habitables bajo la norma;
  - lado² mayor que el área mínima;
  - fusiones con reglas de planta incompatibles.
- **D-A.** La capa de norma se diseña en E2 y se implementa después (toca el módulo 2 y el 02).
- **D-E.** Sistema constructivo y tipologías: en el diseño de E2, sin implementarlos todavía.
- **Unidades y `fuente`:**
  - el metro es la unidad canónica; se acepta `area_ft2` en el origen y se convierte con redondeo fijo;
  - `fuente: {tipo: norma|mercado|supuesto|calibrado, ref, fecha}`.

## Forma del código

- `comun/catalogo_resuelto.py`: `resolver(capas: list[Capa]) -> Resuelto`, función pura.
  - Cada `Capa` es `(ruta, dict)`.
  - `Resuelto` contiene el dict `catalogo@4`, el `origen` de cada campo y el hash de cada archivo.
- `comun/catalogo_io.py`: `leer_catalogo(almacen, perfil) -> Resuelto`.
  - Recorre `extiende` con `almacen.leer`.
  - La biblioteca tiene nombres fijos o un índice: no se agrega `listar` al `Almacen` (en S3 es caro y sin orden estable).
  - Reemplaza la lectura duplicada en `m3_programa/aplicacion.py` y `m4_variantes/aplicacion.py`.
- **Validación:**
  - cada capa se valida antes de fusionar, y el resuelto después;
  - `Falla.archivo` se reasigna con el mapa `origen` (hoy `validar_catalogo` atribuye todo a un solo archivo).
- **Semántica de fusión, escrita y probada:**
  - una lista se reemplaza entera;
  - `null` tiene un comportamiento definido;
  - lo agregado va al final, en el orden del delta;
  - una relación cambiada conserva su posición.

## Etapas

1. **E0. Línea base:**
   - 03 y 04 del ejemplo;
   - `tests/m4_variantes/regresion_variantes.py` (83 corridas) y la regresión de m3;
   - barrido completo.
2. **E1a (aprobada).** Resolutor identidad más valores por defecto en datos, revisión automática (advertencias) y
   comando de resuelto. Sin tocar ningún archivo de datos: 03 y 04 idénticos byte a byte, y el resuelto de
   California igual, dict por dict y en orden, al `catalogo_espacios.yaml` actual.
3. **E1b.** Hash canónico (C5) y contratos `programa@5` / `variantes@6`. Solo cambia `meta`: se regenera y se revisa.
4. **E2.** Fijar el modelo de ejes (tabla de arriba) y la semántica de fusión, sin mover datos.
5. **E3.** Partir California en biblioteca más perfil, con delta estricto de relaciones y `humedo` en el espacio.
6. **E4.** Un segundo perfil divergente (tipo Colombia: metros, mampostería, zona de ropas, alcoba de servicio),
   **solo como fixture en `tests/datos/`**, que pase por m3 y m4 completos.
7. **E5.** Arquetipos: preset más delta. Quizá `brief@4` con `arquetipo`.
8. **E6.** `fuente` estructurada, unidades y prueba de calibración (total óptimo frente a referencias; advertir
   si se desvía más de ±15 %).

**Pruebas de propiedad de la herencia** (requieren agregar `hypothesis` a las dependencias de prueba):
- extender sin cambios da un resuelto idéntico;
- resolver es idempotente;
- un id quitado no queda referenciado;
- un ciclo o la autoherencia es falla.
