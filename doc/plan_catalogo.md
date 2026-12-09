# Plan: modularizar el catálogo (y los perfiles)

Fecha: 2026-12-08. **Estado: aprobado solo E1a.** E2 a E6 quedan escritos para cuando llegue el segundo perfil
o el segundo arquetipo de hogar (decisión del usuario, 2026-12-08). Críticas del plan: arquitectura 7,3 y
código 7,6. Este documento ya incorpora sus correcciones.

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
