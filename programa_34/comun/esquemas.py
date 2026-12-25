"""Versiones de esquema de cada archivo del contrato entre módulos (`meta.esquema`).

Es la única fuente de estas versiones: la usan los validadores (lo que se acepta) y las salidas
(lo que se escribe). Un cambio que rompe la compatibilidad de un archivo sube su número.
"""
from __future__ import annotations

ENTRADA_BRIEF = "entrada_brief@1"  # proyectos/<id>/insumos/brief.yaml (lo que dijo el usuario; entrada del módulo 0)
ESQUEMA_BRIEF = "esquema_brief@1"  # datos/esquema_brief.yaml (campos del brief; módulo 0)
ARQUETIPOS = "arquetipos@1"      # datos/perfiles/<perfil>/arquetipos_familia.yaml (módulo 0)
ENTRADA_SITIO = "entrada_sitio@1"  # proyectos/<id>/insumos/lote.yaml (el lote que describe el usuario; módulo 1)
NORMATIVA = "normativa@1"        # datos/normativa/<nombre>.yaml (módulos 1 y 2)
SITIO = "sitio@1"                # proyectos/<id>/01_sitio.yaml (salida del módulo 1)
BRIEF = "brief@3"                # proyectos/<id>/00_brief.yaml (salida del módulo 0)
ENVOLVENTE = "envolvente@1"      # proyectos/<id>/02_envolvente.yaml (módulo 2)
CATALOGO = "catalogo@4"          # datos/perfiles/<perfil>/catalogo_espacios.yaml (módulos 3 y 4)
FACTORES = "factores@1"          # datos/perfiles/<perfil>/factores.yaml (módulo 3)
ALTERNATIVAS = "alternativas@3"  # datos/perfiles/<perfil>/alternativas.yaml (módulo 4)
PROGRAMA = "programa@4"          # proyectos/<id>/03_programa.yaml (salida del módulo 3)
VARIANTES = "variantes@5"        # proyectos/<id>/04_variantes.yaml (salida del módulo 4)
DATOS_CABIDA = "datos_cabida@1"  # datos/perfiles/<perfil>/cabida.yaml (cabida: óptimo y orden)
CABIDA = "cabida@1"              # proyectos/<id>/cabida.yaml (cabida, entre el m4 y el m5: qué casas caben)
DISTRIBUCION = "distribucion@1"  # datos/perfiles/<perfil>/distribucion.yaml (módulo 5; luego el 6)
PLANTAS = "plantas@2"            # proyectos/<id>/05_plantas.yaml (salida del módulo 5; @2: anexos y vacíos, etapa 3)
DATOS_ABERTURAS = "datos_aberturas@1"  # datos/perfiles/<perfil>/aberturas.yaml (módulo 6)
ABERTURAS = "aberturas@1"        # proyectos/<id>/06_aberturas.yaml (salida del módulo 6)
PESOS_EVALUACION = "pesos_evaluacion@1"  # datos/perfiles/<perfil>/pesos_evaluacion.yaml (módulo 7)
EVALUACION = "evaluacion@1"      # proyectos/<id>/07_evaluacion.yaml (salida del módulo 7)
