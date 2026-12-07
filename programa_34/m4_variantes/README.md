# Módulo 4 — Variantes → `04_variantes.yaml`

**Entradas:** `03_programa.yaml` (solo los programas con `viable: true`), la sección `alternativas` de `datos/perfiles/<perfil>/catalogo_espacios.yaml` y `n_max`.

**Pasos:**
1. Eliminar los programas idénticos con `networkx.weisfeiler_lehman_graph_hash` (atributos: tipo, área redondeada a 0,5 m² y planta).
2. Aplicar las alternativas: una fusión contrae nodos (suma las áreas y une las relaciones); un intercambio reemplaza un tipo por otro.
3. Combinar con la implantación: `social_hacia` (vía o fondo) y `escalera` (frontal, central o lateral).
4. Volver a deduplicar y quedarse con `n_max` variantes por programa, ordenadas por el puntaje del módulo 3.

Los espacios de cada variante no se copian: solo se guardan los `cambios` respecto al programa de origen.

**Pruebas:** dos briefs con el mismo programa producen una sola variante base; una fusión conserva el área total.
