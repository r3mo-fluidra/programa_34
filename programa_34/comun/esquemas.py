"""Versiones de esquema de cada archivo del contrato entre módulos (`meta.esquema`).

Es la única fuente de estas versiones: la usan los validadores (lo que se acepta) y las salidas
(lo que se escribe). Un cambio que rompe la compatibilidad de un archivo sube su número.
"""
from __future__ import annotations

BRIEF = "brief@3"                # proyectos/<id>/00_brief.yaml (módulo 0)
ENVOLVENTE = "envolvente@1"      # proyectos/<id>/02_envolvente.yaml (módulo 2)
CATALOGO = "catalogo@4"          # datos/perfiles/<perfil>/catalogo_espacios.yaml (módulos 3 y 4)
FACTORES = "factores@1"          # datos/perfiles/<perfil>/factores.yaml (módulo 3)
ALTERNATIVAS = "alternativas@3"  # datos/perfiles/<perfil>/alternativas.yaml (módulo 4)
PROGRAMA = "programa@4"          # proyectos/<id>/03_programa.yaml (salida del módulo 3)
VARIANTES = "variantes@5"        # proyectos/<id>/04_variantes.yaml (salida del módulo 4)
DISTRIBUCION = "distribucion@1"  # datos/perfiles/<perfil>/distribucion.yaml (módulo 5; luego el 6)
PLANTAS = "plantas@2"            # proyectos/<id>/05_plantas.yaml (salida del módulo 5; @2: anexos y vacíos, etapa 3)
