# Decisiones pendientes para el usuario

Las anota la corrida diaria cuando algo toca el catálogo congelado, borra o renombra un campo de un contrato, o es
una preferencia del usuario. Cada una con recomendación. Ninguna se aplica hasta que el usuario la apruebe.

## De las críticas de m3 y m4 (2026-12-09; detalle en `doc/criticas_m3_m4_2026-12-09.md`)
1. `cuenta_como: dormitorio` en dorm, dorm_principal, dorm_huespedes y estudio (catálogo). Recomiendo sí.
2. Con `movilidad_reducida = 1` en 2 pisos, un baño completo por piso con dormitorios (catálogo). Recomiendo sí.
3. `bano_compartido` y `ala_privada` publicados por el 04 (contrato `variantes`, aditivo). Recomiendo sí.
4. Tope `max_opcionales_completa` ≤ 14 en `catalogo@4`. Recomiendo sí.
5. Citas del catálogo a CRC 2025 (comentarios del catálogo). Recomiendo sí.
6. Familia sin pasar por nodos de servicio; lavandería con relaciones a ≤ 1 zona fuera de servicio (alternativas). Recomiendo evaluarlo tras el D7.
7. Suite en planta baja usable para envejecer en casa (baño ≥ 6,7 m², lado ≥ 1,6). Recomiendo dejarlo para un segundo arquetipo.

## De los módulos 1, 2, 6 y 7 (2026-12-22)
8. **Factores medidos** (07 del ejemplo, 16 plantas): 1 piso muros 11,3 % y circulación 29,4 %; 2 pisos 11,6 % y
   25,2 %. La propuesta con alfa 0,2 (1 piso: 8,66 / 13,88; 2 pisos: 9,11 / 14,64) está en `factores_propuestos`.
   Recomiendo **no aplicarla todavía**: cambia el 03 y todo lo que sigue, y la circulación medida incluye la
   reserva del pasillo que el m5 aún no recorta (D-M5-14). Revisarla después del pase de críticos del m5.
9. **Closet de blancos sin acceso** en `p2-opt-v6-d1` (06 y 07): el m5 lo dejó tocando solo el baño por su lado de
   0,6 m. Recomiendo que el m5 exija a un satélite un muro de comunicación >= su puerta (regla de m5; sin tocar el catálogo).
10. **Supuestos nuevos en datos** para revisar: `ancho_min_habitable_m: 4.0` y `arboles.margen_raiz_m: 1.0`
    (normativa sintética); medidas de puertas y ventanas y `luz` por tipo (`aberturas.yaml`); pesos del puntaje
    (`pesos_evaluacion.yaml`). Recomiendo dejarlos como están hasta tener referencias.
