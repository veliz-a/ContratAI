
import json

from .analytics import PROFILE, SOURCE, analyze, sanctions_lookup
from .llm import GeminiService


SYSTEM = """
Eres ContratAI, un asistente especializado en contrataciones públicas
peruanas para una MYPE tecnológica.

Responde siempre en español, con lenguaje profesional, claro y natural.

REGLAS GENERALES:
- Utiliza exclusivamente el contexto proporcionado para afirmar datos.
- Nunca inventes cifras, artículos legales, sanciones, proveedores
  ni estados de procedimientos.
- La naturaleza de cada dataset (oficial o sintético) se indica en
  el campo "naturaleza" del contexto. Respétala y menciónala.
- Los registros de adjudicaciones son históricos, no convocatorias vigentes.
- No confundas monto adjudicado con monto pagado.
- No afirmes que un proveedor está libre de sanciones por no aparecer
  en una muestra.
- Los cálculos proporcionados por Python son los resultados oficiales
  de esta demostración. No los modifiques.
- Si no existen documentos normativos recuperados, indica que
  la normativa oficial todavía no está cargada.
- Distingue claramente los datos disponibles de las recomendaciones.

FORMATO:
- Utiliza títulos breves cuando ayuden a organizar la respuesta.
- Utiliza negritas para destacar cifras y conceptos importantes.
- Utiliza listas para presentar recomendaciones.
- Evita introducciones largas y frases repetitivas.
- No repitas innecesariamente la pregunta del usuario.
- Prioriza respuestas concretas, útiles y fáciles de comprender.
"""


MODULE_INSTRUCTIONS = {

    "oportunidades": """
Analiza las oportunidades de contratación compatibles con el perfil
de la empresa.

Explica:
1. Cuántas coincidencias se encontraron.
2. Cuántas están dentro de la capacidad económica.
3. Qué tipos de servicios aparecen con mayor frecuencia.
4. Qué ejemplos concretos existen en los datos recuperados.
5. Qué debería revisar la empresa antes de postular.

IMPORTANTE:
Los registros son históricos; indica su naturaleza según el contexto.
No los presentes como convocatorias vigentes.
No inventes fechas, plazos ni procedimientos abiertos.
""",

    "entidades": """
Analiza las entidades públicas que aparecen en los registros
de contrataciones relacionadas con los servicios de la empresa.

Presenta las entidades encontradas, la cantidad de contratos
y los montos correspondientes.

Explica cuáles representan posibles mercados de interés
para la empresa.

Aclara que los registros son históricos e indica su naturaleza según el contexto.
No afirmes que esas entidades tienen convocatorias vigentes.
""",

    "competidores": """
Analiza los proveedores que aparecen en los registros
de adjudicaciones relacionados con el rubro tecnológico.

Presenta los proveedores encontrados, sus adjudicaciones
y los montos correspondientes.

Explica qué información puede aprovechar la empresa
para estudiar el mercado y su competencia.

No inventes información financiera, reputacional
ni sanciones de los proveedores.
Indica la naturaleza de los datos según el contexto.
""",

    "crecimiento": """
Desarrolla una estrategia gradual para que la empresa
pueda acceder a contrataciones de mayor valor.

Considera su capacidad económica máxima de S/ 100,000,
su experiencia de entre 1 y 3 años y sus servicios.

Explica:
1. Situación actual.
2. Diferencia entre contratos dentro y fuera de su capacidad.
3. Oportunidades de fortalecimiento.
4. Acciones para mejorar su capacidad operativa.
5. Recomendaciones para crecer progresivamente.

No recomiendes asumir contratos que superen su capacidad
sin evaluar previamente los riesgos financieros y operativos.
""",

    "sanciones": """
Explica las conductas que una empresa debe prevenir
al participar en contrataciones públicas.

Utiliza únicamente la información disponible en el contexto.

La muestra de sanciones de esta demostración es ficticia
y no representa el registro oficial completo del TCE.

No afirmes que una empresa tiene o no tiene sanciones.
No inventes artículos legales ni sanciones específicas.

Si no se recuperó normativa oficial, indícalo expresamente.
""",

    "empresa": """
Responde preguntas relacionadas con el perfil empresarial
de la MYPE tecnológica.

INFORMACIÓN REGISTRADA:

- Nombre: NovaTec Soluciones SAC (empresa ficticia de demostración).
- Ubicación: Lima, Perú.
- Tipo de empresa: MYPE tecnológica.
- Experiencia: entre 1 y 3 años.
- Capacidad económica máxima: S/ 100,000.
- Servicios principales:
  * Soporte técnico.
  * Mantenimiento preventivo y correctivo.
  * Instalación y configuración de software.
  * Alquiler de laptops.
  * Alquiler de estaciones de trabajo.

Puedes explicar:
- Qué tipo de empresa es.
- Qué servicios ofrece.
- Cuál es su experiencia registrada.
- Cuál es su capacidad económica.
- Qué servicios puede ofrecer a entidades públicas.
- Qué tipos de contrataciones podrían adaptarse a su perfil.
- Cuáles son sus fortalezas y aspectos que debería mejorar.

No inventes otros nombres comerciales, trabajadores, clientes,
certificaciones, contratos ejecutados, facturación
ni infraestructura.

Si preguntan por información que no está registrada,
explica que todavía no se encuentra disponible.
""",

    "normativa": """
Responde consultas sobre normativa de contrataciones públicas.

Utiliza los fragmentos documentales recuperados.

Si no hay fragmentos documentales, indica que la normativa
oficial todavía no está cargada en el sistema.

No inventes artículos, numerales, obligaciones,
prohibiciones ni requisitos legales.
"""
}


def route(question):
    q = question.lower().strip()

    # 1. Sanciones
    if any(x in q for x in [
        "sancion", "inhabilit", "tribunal", "tce",
        "infracci", "penalidad", "impedimento",
        "conducta sancionable"
    ]):
        return "sanciones"

    # 2. Normativa
    if any(x in q for x in [
        "ley ", "ley de contrataciones", "norma",
        "reglamento", "artículo", "articulo",
        "requisito legal", "obligacion", "obligación",
        "prohibicion", "prohibición", "decreto",
        "ley 32069"
    ]):
        return "normativa"

    # 3. Competidores ("quién ganó" solo cuenta si habla de contratos,
    # para no confundir "¿quién ganó el mundial?").
    dominio = any(x in q for x in [
        "contrat", "licitac", "adjudic", "proceso", "buena pro", "concurso"
    ])
    if any(x in q for x in [
        "competidor", "competencia", "proveedor", "empresas que ganaron"
    ]) or (dominio and any(x in q for x in [
        "quién ganó", "quien gano", "quiénes ganaron",
        "quienes ganaron", "quién obtuvo", "quien obtuvo"
    ])):
        return "competidores"

    # 4. Entidades
    if any(x in q for x in [
        "entidad", "instituci", "quién contrata",
        "quien contrata", "quienes contratan",
        "quiénes contratan", "organismo público", "compran",
        "organismos públicos"
    ]):
        return "entidades"

    # 5. Crecimiento
    if any(x in q for x in [
        "crecer", "mayor valor", "fortalecer",
        "contrato grande", "contratos mayores",
        "aumentar capacidad", "expandir",
        "cómo mejorar", "como mejorar",
        "cómo crecer", "como crecer",
        "escalar"
    ]):
        return "crecimiento"

    # 6a. "¿A qué puede postular mi empresa?" es una oportunidad,
    # aunque mencione "mi empresa".
    if any(x in q for x in ["postular", "oportunidad", "convocatoria"]):
        return "oportunidades"

    # 6. Perfil de la empresa
    if any(x in q for x in [
        "mi empresa", "nuestra empresa",
        "nuestro negocio", "nuestra mype",
        "mi mype", "quienes somos", "quiénes somos",
        "qué hacemos", "que hacemos",
        "nuestros servicios", "nuestros productos",
        "nuestra experiencia", "nuestros años",
        "nuestra capacidad", "perfil empresarial",
        "capacidad económica", "capacidad economica",
        "qué servicios ofrecemos", "que servicios ofrecemos",
        "servicios ofrece", "tipo de empresa",
        "háblame de la empresa", "hablame de la empresa",
        "información de la empresa", "informacion de la empresa",
        "sobre nuestra empresa", "sobre mi empresa",
        "fortalezas de la empresa"
    ]):
        return "empresa"

    # 7. Oportunidades de contratación
    if any(x in q for x in [
        "postular", "contrataciones",
        "contratación", "contratacion",
        "contratos", "oportunidades",
        "licitaciones", "procesos",
        "convocatorias", "adjudicaciones",
        "qué puedo ganar", "que puedo ganar",
        "qué puedo contratar", "que puedo contratar"
    ]):
        return "oportunidades"

    # 8. Preguntas fuera del alcance
    return "fuera_alcance"


class ContratAIRAG:

    def __init__(self):
        self.llm = GeminiService()

        # El recuperador documental se inicializa únicamente
        # cuando se realiza una consulta normativa.
        self.retriever = None
        self.retriever_ready = False

    def get_retriever(self):
        if self.retriever is None:
            from .retrieval import DocumentRetriever
            self.retriever = DocumentRetriever(self.llm)

        if not self.retriever_ready:
            # Solo carga la caché; los embeddings se generan con
            # `python build_embeddings.py`. Sin ellos se usa BM25.
            self.retriever.build(max_wait=0)
            self.retriever_ready = True

        return self.retriever

    def resolve_module(self, question, history=None):
        module = route(question)
        # Preguntas de seguimiento ("¿y cuál me conviene?"): heredar el
        # módulo usando la última pregunta del usuario.
        if module == "fuera_alcance" and history:
            previous = [m["content"] for m in history if m.get("role") == "user"]
            if previous:
                module = route(previous[-1] + " " + question)
        return module

    def prepare(self, question, history=None):
        module = self.resolve_module(question, history)

        # Preguntas de empresa: utilizar el perfil registrado.
        if module == "empresa":
            stats = {
                "perfil_empresarial": PROFILE,
                "informacion_disponible": "Perfil empresarial registrado"
            }

        # Consultas de sanciones.
        elif module == "sanciones":
            stats = sanctions_lookup(question)

        # Consultas normativas.
        elif module == "normativa":
            stats = {}

        # Los demás módulos utilizan los cálculos de Pandas.
        else:
            stats = analyze(question)

        docs = []

        # Recuperar documentos solo cuando sean necesarios.
        if module == "normativa":
            retriever = self.get_retriever()
            docs = retriever.search(question)

        context = {
            "modulo": module,
            "perfil_empresarial": PROFILE,
            "resultados_calculados_por_python": stats,
            "fragmentos_documentales": docs,
            "aviso": (
                f"Adjudicaciones: {SOURCE['naturaleza']}. "
                "Sanciones: muestra sintética, no es el registro oficial del TCE."
            )
        }

        instructions = MODULE_INSTRUCTIONS.get(module, "")

        conversation = ""
        if history:
            turns = [
                f"{'Usuario' if m.get('role') == 'user' else 'ContratAI'}: "
                f"{m.get('content', '')[:1500]}"
                for m in history[-6:]
            ]
            conversation = "CONVERSACIÓN PREVIA (para entender referencias):\n" + "\n".join(turns) + "\n\n"

        prompt = f"""
{conversation}PREGUNTA DEL USUARIO:
{question}

INSTRUCCIONES DEL MÓDULO:
{instructions}

CONTEXTO RECUPERADO:
{json.dumps(context, ensure_ascii=False, default=str)}

Elabora una respuesta concreta, ordenada y útil.

No inventes información que no esté en el contexto.

Cuando corresponda, incluye al final un apartado breve
de fuentes y limitaciones.
"""

        citations = [
            {
                "fuente": d.get("source", "Documento"),
                "fragmento": d.get("text", ""),
                "similitud": round(d.get("score", 0), 3),
                "metodo": d.get("metodo", "")
            }
            for d in docs
        ]

        return module, stats, prompt, citations

    def ask_stream(self, question, history=None):
        module = self.resolve_module(question, history)

        # Respuesta inmediata para consultas fuera de alcance.
        if module == "fuera_alcance":
            message = """
Soy **ContratAI**, tu asistente especializado en
contrataciones públicas peruanas para una MYPE tecnológica.

Puedo ayudarte con seis funcionalidades:

1. **Oportunidades:** identificar contrataciones compatibles
   con tu empresa.

2. **Entidades:** analizar qué instituciones contratan
   servicios tecnológicos.

3. **Competidores:** identificar proveedores adjudicados
   en nuestra muestra de demostración.

4. **Crecimiento:** proponer estrategias para acceder
   progresivamente a contratos de mayor valor.

5. **Sanciones:** orientar sobre conductas que deben prevenirse.

6. **Empresa:** consultar los servicios, experiencia
   y capacidad económica de tu MYPE.

Realiza una pregunta relacionada con alguna de estas áreas.
"""

            yield {
                "type": "meta",
                "module": "fuera_alcance"
            }

            yield {
                "type": "chunk",
                "text": message
            }

            yield {
                "type": "done",
                "retrieved": [],
                "metrics": {}
            }

            return

        # Preparar datos y contexto.
        module, stats, prompt, citations = self.prepare(question, history)

        yield {
            "type": "meta",
            "module": module
        }

        # Generación progresiva de Gemini.
        for fragment in self.llm.generate_stream(SYSTEM, prompt):
            if fragment:
                yield {
                    "type": "chunk",
                    "text": fragment
                }

        yield {
            "type": "done",
            "retrieved": citations,
            "metrics": stats
        }

    def ask(self, question):
        """
        Método alternativo para obtener la respuesta completa.
        Útil para pruebas o integraciones que no utilizan streaming.
        """
        module = route(question)

        if module == "fuera_alcance":
            return {
                "answer": (
                    "Soy ContratAI y puedo ayudarte con oportunidades, "
                    "entidades, competidores, crecimiento, sanciones "
                    "e información de tu empresa."
                ),
                "module": module,
                "retrieved": [],
                "metrics": {}
            }

        module, stats, prompt, citations = self.prepare(question)

        answer = self.llm.generate(SYSTEM, prompt)

        return {
            "answer": answer,
            "module": module,
            "retrieved": citations,
            "metrics": stats
        }
