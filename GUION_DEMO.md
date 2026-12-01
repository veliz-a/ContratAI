# Guion de demo — ContratAI

**Antes de presentar (en la máquina de la demo)**
1. `uv sync` y `.env` con `GEMINI_API_KEY` válida.
2. Opcional: `uv run python build_embeddings.py` (~20 min, una sola vez) para búsqueda semántica. Sin esto la normativa funciona igual con búsqueda léxica (BM25).
3. Opcional: poner `CONOSCE_ADJUDICACIONES2025_0.xlsx` (Portal de Datos Abiertos del OECE) en `data/raw/` para usar datos oficiales en vez de los sintéticos.
4. `uv run streamlit run streamlit_app.py` → http://localhost:8501. Verificar en la barra lateral "Gemini configurado".

**Preguntas (en este orden, ~1 min cada una)**

| # | Pregunta | Qué mostrar |
|---|----------|-------------|
| 1 | ¿Qué servicios ofrece mi empresa y cuál es su capacidad? | Módulo *empresa*: usa el perfil MYPE |
| 2 | ¿A qué contrataciones podría postular mi empresa? | Módulo *oportunidades*: expandir "Datos calculados (Pandas)" → los números salen de código, no del LLM |
| 3 | ¿Qué entidades contratan servicios de soporte técnico? | Módulo *entidades* |
| 4 | ¿Y cuál de esas me conviene más? | Pregunta de seguimiento: mantiene el contexto |
| 5 | ¿Quiénes son los proveedores con más adjudicaciones? | Módulo *competidores* |
| 6 | ¿Cómo puedo acceder a contratos de mayor valor? | Módulo *crecimiento* |
| 7 | ¿Qué dice la normativa sobre las obligaciones del proveedor? | Módulo *normativa*: expandir "Fragmentos recuperados" → texto real de la Ley 32069 y su Reglamento = RAG |
| 8 | ¿Quién ganó el mundial? | Fuera de alcance: no inventa, explica qué sabe hacer |

**Mensaje clave:** RAG híbrido — Pandas calcula las cifras (reproducibles), la normativa se recupera de documentos oficiales, y Gemini solo redacta con ese contexto.

**Si algo falla en vivo:** error 429/503 de Gemini = cuota; esperar 1 minuto y repetir. Tener capturas de pantalla de respaldo.
