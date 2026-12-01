
import json
import os

from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    Response,
    stream_with_context
)

from contratai.rag import ContratAIRAG
from contratai.config import API_KEY


app = Flask(
    __name__,
    template_folder="src/contratai/templates",
    static_folder="src/contratai/static"
)

rag = None


def get_rag():
    global rag

    if rag is None:
        rag = ContratAIRAG()

    return rag


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/health")
def health():
    return jsonify({
        "ok": True,
        "gemini_configured": bool(
            API_KEY and API_KEY != "PEGA_AQUI_TU_API_KEY"
        )
    })


@app.post("/api/chat")
def chat():
    data = request.get_json(silent=True) or {}
    question = (data.get("message") or "").strip()

    if not question:
        return jsonify({"error": "Escribe una pregunta."}), 400

    def generate():
        try:
            assistant = get_rag()

            for event in assistant.ask_stream(question):
                yield json.dumps(
                    event,
                    ensure_ascii=False,
                    default=str
                ) + "\n"

        except Exception as error:
            print(f"Error en ContratAI: {error}")

            yield json.dumps({
                "type": "error",
                "message": str(error)
            }, ensure_ascii=False) + "\n"

    return Response(
        stream_with_context(generate()),
        mimetype="application/x-ndjson",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )


if __name__ == "__main__":
    app.run(
        host=os.getenv("FLASK_HOST", "127.0.0.1"),
        port=int(os.getenv("FLASK_PORT", "5000")),
        debug=False,
        threaded=True
    )
