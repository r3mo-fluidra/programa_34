"""Registro de los códigos de falla que emiten los módulos 6 (`regla`) y 7 (`codigo`).

`pesos_evaluacion.yaml` declara cuáles son blandos; validar contra este registro evita que una errata vuelva dura
una falla sin aviso. Un código nuevo en el 06 o el 07 se agrega aquí (una prueba lo exige).
"""
from __future__ import annotations

DEL_06 = ("sin_acceso", "sin_bano", "sin_recorrido", "sin_muro", "puerta_no_cabe", "barrido", "sin_puerta_principal",
          "porton_no_cabe", "sin_fachada", "luz_insuficiente", "egreso", "habitable_sin_bano",
          "accesibilidad_puerta")
DEL_07 = ("pisos_max", "huella_max", "indice_construccion", "retiros", "lado_catalogo", "area_min", "lado_min",
          "escalera", "pasillo", "accesibilidad", "cruce_recorrido", "negativa_adyacente", "bajo_mobiliario",
          "circulacion_excesiva")
TODOS = DEL_06 + DEL_07
