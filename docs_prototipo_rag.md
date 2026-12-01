# ContratAI — Prototipo RAG híbrido con Gemini

Demo académica ejecutable. Flask recibe la consulta, el enrutador selecciona un módulo, Pandas calcula indicadores sobre CSV sintéticos y el recuperador documental usa embeddings de Gemini para buscar fragmentos de PDF/TXT/MD. Finalmente Gemini genera la respuesta usando el perfil MYPE y el contexto recuperado.

## 1. Requisitos
- Python 3.10 o superior.
- Conexión a Internet para la API Gemini.
- API Key de Google AI Studio.

## 2. Crear API Key
1. Entra a https://aistudio.google.com/apikey e inicia sesión con Google.
2. Pulsa **Create API key** y selecciona o crea un proyecto.
3. Copia la clave. No la publiques ni la subas a Git.
4. En la raíz del proyecto, copia `.env.example` como `.env`.
5. Abre `.env` y reemplaza `PEGA_AQUI_TU_API_KEY` por tu clave:

```env
GEMINI_API_KEY=tu_clave_real
GEMINI_MODEL=gemini-3.8-flash
GEMINI_EMBEDDING_MODEL=gemini-embedding-001
```

El modelo puede cambiarse editando `GEMINI_MODEL`. Se utiliza `google-genai`, el SDK oficial de Google.

## 3. Instalar y ejecutar (Windows PowerShell)
Abre PowerShell en la carpeta donde descomprimiste el ZIP:

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
python app.py
```

Si PowerShell bloquea la activación: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` y vuelve a activar el entorno. También puedes ejecutar `.venv\Scripts\python.exe app.py` sin activar.

Abre http://127.0.0.1:5000. Para detener: Ctrl+C.

## 4. Ejecutar (macOS/Linux)
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
nano .env
python app.py
```

## 5. Cómo demostrar que sí es RAG y no respuestas estáticas
Prueba preguntas distintas, por ejemplo:
- ¿A qué contrataciones podría postular mi empresa?
- ¿Qué entidades contratan servicios de soporte técnico?
- ¿Quiénes son los proveedores que más adjudicaciones tienen?
- ¿Qué contratos de mayor valor aparecen y qué debería fortalecer?
- ¿Qué dice la normativa sobre las obligaciones del proveedor?

En cada consulta el backend: (1) enruta la pregunta, (2) calcula datos con Pandas o recupera fragmentos documentales, (3) construye un contexto JSON con perfil empresarial, métricas y fuentes, y (4) llama a Gemini `generate_content`. En la respuesta aparecen el módulo y los fragmentos recuperados. No hay respuestas preescritas por pregunta.

## 6. Cargar normativa real (necesario para respuestas legales)
Copia documentos oficiales PDF, TXT o MD a `data/normativa/` y reinicia la aplicación. En la primera consulta normativa se crean embeddings con `gemini-embedding-001` y se guardan en `data/normativa/embeddings_cache.json`. Al cambiar documentos, elimina ese caché para regenerarlo. El ZIP no incluye la Ley 32069 ni su Reglamento: mientras no cargues los textos oficiales, el sistema debe reconocer que no tiene evidencia normativa.

## 7. Datos y limitaciones
Los archivos `data/demo/*.csv` son enteramente sintéticos. No son los 45,620 registros OECE, la muestra SEACE de 499 procedimientos ni los 200 registros TCE descritos en el inventario. La fecha de corte de demostración es ficticia (30/11/2026). No presentar resultados como datos oficiales. Los datos históricos no representan convocatorias vigentes. La muestra TCE sintética no permite inferir si un proveedor real está sancionado o libre de sanciones.

Para sustituir los datos, conserva los nombres de columnas o adapta `src/contratai/analytics.py`; añade procedencia, fecha de corte, cobertura y limitaciones.

## 8. Estructura
```text
app.py
src/contratai/
  llm.py          # cliente Gemini y embeddings
  retrieval.py    # extracción, fragmentación y búsqueda vectorial
  analytics.py    # Pandas y perfil MYPE
  rag.py          # enrutador, contexto y generación
  templates/      # interfaz
  static/         # CSS y JavaScript
data/demo/        # CSV sintéticos
data/normativa/   # colocar aquí documentos oficiales
fichas_scripts_inventario/ # fichas y exploraciones originales
```

## 9. Nota para la revisión del profesor
La implementación demuestra RAG híbrido con generación real de Gemini y recuperación documental vectorial cuando se cargan documentos. La parte analítica estructurada es una recuperación/consulta calculada por código (no se indexan filas tabulares como prosa), lo que permite que los números sean reproducibles. Para la demo, los datasets son sintéticos y la base normativa requiere que el equipo agregue documentos oficiales.
