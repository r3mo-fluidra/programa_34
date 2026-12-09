"""Alternativas del catálogo sobre el grafo de un programa: fusiones, intercambios y reubicaciones.

Cada alternativa se prueba sobre un `Estado` (espacios, relaciones y útil por piso) y da:
- `None`: no aplica (falta algún tipo en el programa); no se reporta;
- un `Descarte(motivo)`: aplicaría, pero viola una regla; va a `descartadas`;
- un `Aplicada(estado, cambio)`: el estado nuevo y la fila de `cambios` que lo describe.

Las alternativas que no comparten tipos se combinan (D4); una reubicación sí se combina con lo que
comparta su tipo (primero se mueve, luego se fusiona). Una variante lleva como mucho `max_cambios`.
Dentro de una combinación se aplican primero los intercambios, luego las reubicaciones y al final las
fusiones, cada grupo en el orden del catálogo,
y `cambios` se escribe en ese mismo orden: así el módulo 5 puede reproducir la variante
aplicando los cambios uno tras otro.

Módulos del paquete:
- `estado`: el `Estado` de un grafo y lo que devuelve una alternativa (`Aplicada`, `Descarte`, `GrafoVariante`);
- `fusiones`, `intercambios`, `reubicaciones`: cada clase de alternativa;
- `comprobaciones`: reglas que se revisan después de aplicar (útil, dependencias, grupos);
- `combinaciones`: qué alternativas se combinan y en qué orden (`grafos_de_programa`).
"""
from programa_34.m4_variantes.alternativas.combinaciones import FUSION, INTERCAMBIO, REUBICACION, grafos_de_programa
from programa_34.m4_variantes.alternativas.comprobaciones import (comprobar_dependencias, comprobar_grupos,
                                                                  comprobar_util)
from programa_34.m4_variantes.alternativas.estado import Aplicada, Descarte, Estado, GrafoVariante, estado_inicial
from programa_34.m4_variantes.alternativas.fusiones import aplicar_fusion
from programa_34.m4_variantes.alternativas.intercambios import aplicar_intercambio
from programa_34.m4_variantes.alternativas.reubicaciones import aplicar_reubicacion

__all__ = ["FUSION", "INTERCAMBIO", "REUBICACION", "Aplicada", "Descarte", "Estado", "GrafoVariante",
           "aplicar_fusion", "aplicar_intercambio", "aplicar_reubicacion",
           "comprobar_dependencias", "comprobar_grupos", "comprobar_util", "estado_inicial", "grafos_de_programa"]
