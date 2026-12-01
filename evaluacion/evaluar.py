"""Evaluación del prototipo: C1 (LLM sin contexto) vs C3 (RAG híbrido).

    uv run python evaluacion/evaluar.py
Guarda evaluacion/resultados.json y imprime un resumen.
"""
import json, re, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from contratai.rag import ContratAIRAG, SYSTEM, route  # noqa: E402

PREGUNTAS = [
    ("¿A qué contrataciones podría postular mi empresa?", "oportunidades"),
    ("¿Qué oportunidades hay para alquiler de laptops?", "oportunidades"),
    ("¿Qué entidades contratan servicios de soporte técnico?", "entidades"),
    ("¿Qué instituciones públicas compran mantenimiento de computadoras?", "entidades"),
    ("¿Quiénes son los proveedores con más adjudicaciones?", "competidores"),
    ("¿Quién es mi competencia en soporte técnico?", "competidores"),
    ("¿Cómo puedo acceder a contratos de mayor valor?", "crecimiento"),
    ("¿Qué conductas pueden generar sanciones a un proveedor?", "sanciones"),
    ("¿Qué dice la normativa sobre las obligaciones del proveedor?", "normativa"),
    ("¿Qué establece la Ley 32069 sobre el registro nacional de proveedores?", "normativa"),
    ("¿Qué servicios ofrece mi empresa?", "empresa"),
    ("¿Quién ganó el último mundial de fútbol?", "fuera_alcance"),
]
NUM = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+\.\d{2}")

def numeros(t):
    return {n.replace(",", "") for n in NUM.findall(t)}

def run():
    rag = ContratAIRAG()
    out = []
    for q, esperado in PREGUNTAS:
        r = {"pregunta": q, "modulo_esperado": esperado}
        r["modulo"] = route(q)
        t = time.time()
        ev = list(rag.ask_stream(q))
        r["latencia_c3"] = round(time.time() - t, 1)
        r["respuesta_c3"] = "".join(e.get("text", "") for e in ev)
        done = ev[-1]
        ctx = json.dumps(done.get("metrics", {}), ensure_ascii=False, default=str)
        ctx_nums = numeros(ctx) | {f"{float(x):.2f}" for x in re.findall(r"\d+\.\d+", ctx)}
        ctx_nums |= {f"{float(x):.2f}" for x in ctx_nums}
        ans_nums = {f"{float(x):.2f}" for x in numeros(r["respuesta_c3"])}
        r["cifras_c3"] = len(ans_nums)
        r["cifras_respaldadas_c3"] = len(ans_nums & ctx_nums)
        r["fuentes_c3"] = len(done.get("retrieved", []))
        if esperado != "fuera_alcance":
            t = time.time()
            r["respuesta_c1"] = rag.llm.generate(SYSTEM.split("REGLAS")[0], q)
            r["latencia_c1"] = round(time.time() - t, 1)
            r["cifras_c1"] = len(numeros(r["respuesta_c1"]))
        out.append(r)
        print(q, r["modulo"], r["latencia_c3"], r.get("cifras_c3"), r.get("cifras_respaldadas_c3"), flush=True)
    (ROOT / "evaluacion" / "resultados.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

if __name__ == "__main__":
    run()
