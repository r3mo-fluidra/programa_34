# Módulo 0: brief

Convierte lo que dijo el usuario (`insumos/brief.yaml`) en `00_brief.yaml` (`brief@3`): una lista de briefs con
conteos enteros. Es la única salida que también se puede editar a mano. El módulo 3 la lee.

```
python -m programa_34.m0_brief proyectos/<id> [--raiz .] [--generado 2026-12-22T00:00:00Z]
```

Sale con 2 y lista todas las fallas juntas si alguna entrada está mal.

## Entradas

| archivo | contrato | qué trae |
|---|---|---|
| `proyectos/<id>/insumos/brief.yaml` | `entrada_brief@1` | `perfil`, `modo` y `briefs` |
| `datos/esquema_brief.yaml` | `esquema_brief@1` | los campos con su tipo y rango; las edades de corte de `miembros` |
| `datos/perfiles/<perfil>/arquetipos_familia.yaml` | `arquetipos@1` | arquetipos que completan lo que falta; `por_defecto` |

Modos:

- `default`: lo que falta se completa con el arquetipo por defecto. Con `briefs: []` sale un brief igual al arquetipo.
- `dado`: no se completa nada; faltar un campo es error. Lo que se infiere de `miembros` cuenta como dado.
- `catalogo`: un brief por arquetipo; `briefs` debe ir vacía.

Cada brief puede traer:

- `id`;
- `campos`: cualquier campo del esquema;
- `miembros`: `[{edad, movilidad_reducida?, teletrabajo?}]`;
- `forzar` y `excluir`: ids de espacios;
- `tope_construida_m2`.

## Salida

Por brief:

- `campos`, en el orden del esquema;
- `origen` de cada campo: `usuario`, `inferido` o `default`;
- `forzar`, `excluir` y `tope_construida_m2`, copiados;
- `advertencias`, en texto.

Para cada campo manda el primero que exista: usuario, luego inferido, luego arquetipo.

## Validación

Errores (no se escribe el 00):

- tipos y rangos de los campos;
- `true`/`false`, que solo vale en los campos binarios;
- edades fuera de 0–110;
- un conteo inferido de `miembros` fuera de rango, salvo que el usuario dé ese campo;
- ids de brief repetidos o que no son texto;
- un tipo que está en `forzar` y en `excluir` a la vez;
- un `tope_construida_m2` que no es positivo;
- un arquetipo incompleto o con un id que no es texto.

Si el perfil no es válido, igual se valida el resto de la entrada. Así las fallas salen todas de una vez.

Advertencias (el 00 sí se escribe):

- campos o claves desconocidos;
- un hogar sin adultos;
- teletrabajo mayor que el número de adultos;
- `movilidad_reducida` con `dorm_principal` excluido;
- un campo del usuario que no coincide con lo que sale de `miembros` (manda el usuario);
- más de dos adultos (adultos + mayores): el programa no les suma dormitorio (decisión 28, solo aviso por ahora);
- campos que el programa todavía no usa:
  - `mayores` sin `movilidad_reducida`;
  - `servicio_interno: 1`.

## Qué campos usa el módulo 3

Hoy el catálogo del perfil california lee:

- `hijos`;
- `vehiculos`;
- `teletrabajo`;
- `visitas`;
- `movilidad_reducida`.

El módulo 0 usa `adultos` y `mayores` solo para revisar contradicciones. `servicio_interno` no tiene efecto. Los avisos lo dicen.

Pendiente: la decisión 28 (`parejas`) es por ahora solo un aviso. No hay campo nuevo. El tope de `dorm` (4) está en
el catálogo y lo revisa el módulo 3.
