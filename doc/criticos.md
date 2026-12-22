# Críticos especialistas: protocolo común

Aprobado por el usuario el 2026-12-09. Los críticos son subagentes de solo lectura definidos en `.claude/agents/`.
Critican las soluciones de cada paso y proponen cómo mejorarlas. **No editan el repo y no amplían el alcance.**

## Quiénes son y qué es de cada uno

| Crítico | Archivo | Es dueño de |
|---|---|---|
| Arquitectura | `critico-arquitectonico` | Programa, áreas, zonificación, tipología (tract de California), implantación, relaciones del 04 |
| Circulaciones | `critico-circulaciones` | Recorridos, pasillos, descansos, cruces (visitas, servicio, familia), circulación privada solo hasta las puertas, baño compartido junto a sus dormitorios con puertas cercanas |
| Estructura e instalaciones | `critico-estructural` | Concepto estructural en madera (platform framing): luces de entrepiso, muros de carga y su alineación entre pisos, muros de corte y arriostramiento sísmico, aberturas grandes; y concepto de instalaciones: húmedos agrupados y apilados, muros húmedos, ductos, calentador |
| Carpintería | `critico-carpinteria` | Puertas (anchos, barrido, choques, corredizas), closets (fondo, reach-in y walk-in), ventanas (egress de dormitorios, luz y ventilación) |
| Mobiliario | `critico-mobiliario` | Composiciones de muebles mínimas, óptimas y máximas por espacio, y si cada rectángulo las admite con sus holguras |
| Normativa y accesibilidad | `critico-normativa` | CRC/IRC (egress, escaleras, separación cortafuego del garaje, alturas), accesibilidad y envejecer en casa (`movilidad_reducida`), Title 24 y CALGreen en lo que afecte a la planta |
| Código | `critico-codigo` | Modularidad, rendimiento medido, pruebas, determinismo, contratos |

Si un tema cae entre dos, lo trata el dueño y el otro solo lo menciona en una línea.

## Antes de criticar (todos)

1. Leer `doc/handoff_siguiente.md` (plan vigente y decisiones) y, para el módulo 5, `doc/handoff_modulo5.md` §7 bis.
   **No reabrir decisiones aprobadas** (D-M5-1 a 23, el plan de la etapa 3, los criterios del usuario). Si una
   decisión aprobada impide llegar a la meta, decirlo como riesgo con cifras, no como propuesta de cambio.
2. Mirar las plantas dibujadas, si el orquestador pasa las rutas de los PNG (`herramientas/dibujar_plantas.py`),
   y los números de `herramientas/medir_etapa3.py`.
3. Investigar cuando haga falta (WebSearch, WebFetch): norma, medidas de mercado, práctica de California.
   **Búsquedas genéricas**: nunca nombres, correos, ids del proyecto ni datos del cliente en una consulta.
   Citar la fuente (URL) de cada dato investigado y separar **norma**, **práctica de mercado** y **criterio**.

## Entregable común (máx. ~700 palabras salvo que el pedido diga otra cosa)

A) **Nota de 1 a 10** de lo revisado, justificada en dos líneas.
B) **Los 5 hallazgos principales**, por impacto. Cada uno con:
   - qué pasa, con ids de plantas y cifras (`archivo:línea` cuando se pueda);
   - la solución concreta y dónde va (dato YAML, lógica de qué archivo, o fuera del módulo);
   - **un criterio verificable** que pueda pasar a una métrica (`medido`) o a una regla, con su umbral;
   - si es norma, mercado o criterio, y la fuente.
C) Lo que está bien, en una línea.
D) Choques que veas con otra especialidad.

## Choques entre especialidades

Orden de prioridad: **norma > estructura > circulación > carpintería > mobiliario > preferencia**. El orquestador
consolida las críticas en una sola lista y le muestra al usuario los choques que este orden no resuelve.

## Qué críticos van en cada paso (por costo, no todos siempre)

| Paso de la etapa 3 | Críticos |
|---|---|
| 3.1 Franjas a medida | circulaciones, estructural, mobiliario |
| 3.2 Pasillo y anexos | circulaciones, carpintería, mobiliario |
| 3.3 Zonificación y cruces | arquitectura, circulaciones, normativa |
| 3.4 Baño compartido | circulaciones, carpintería, estructural (instalaciones) |
| 3.5 Suite | carpintería, mobiliario, estructural (instalaciones) |
| 3.6–3.7 Construida y búsqueda | arquitectura, estructural, código |
| 3.8 Cierre | todos |

## Alcance

Los críticos proponen; no amplían el alcance. Un dato nuevo, un campo nuevo en un contrato o un cambio del catálogo
(congelado por `doc/plan_catalogo.md`) sale como **decisión para el usuario**, con recomendación. La propuesta de
composiciones de mobiliario para el catálogo espera a que se una el PR #1: hasta entonces el crítico de mobiliario
solo critica si los muebles caben en las plantas.
