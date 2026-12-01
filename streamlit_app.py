"""Interfaz Streamlit de ContratAI.

Ejecutar desde la raíz del repo:
    uv run streamlit run streamlit_app.py
"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from contratai.analytics import SOURCE, load_awards  # noqa: E402
from contratai.config import API_KEY  # noqa: E402
from contratai.rag import ContratAIRAG  # noqa: E402

st.set_page_config(page_title="ContratAI", page_icon="📑", layout="wide")


@st.cache_resource
def get_rag():
    return ContratAIRAG()


with st.sidebar:
    st.title("ContratAI")
    st.caption("Asistente de contrataciones públicas para MYPE tecnológica")
    if API_KEY and API_KEY != "PEGA_AQUI_TU_API_KEY":
        st.success("Gemini configurado")
    else:
        st.error("Falta GEMINI_API_KEY en el archivo .env")
    st.caption("Empresa simulada: **NovaTec Soluciones SAC** (ficticia)")
    load_awards()
    if SOURCE["oficial"]:
        st.info(f"Adjudicaciones: datos oficiales OECE ({SOURCE['dataset']})")
    else:
        st.warning(
            "Adjudicaciones: datos de demostración sintéticos. "
            "Coloca CONOSCE_ADJUDICACIONES*.xlsx en data/raw/ para usar datos oficiales."
        )
    if st.button("Limpiar conversación"):
        st.session_state.messages = []
        st.rerun()

if "messages" not in st.session_state:
    st.session_state.messages = []


def render_extras(msg):
    if msg.get("module"):
        st.caption(f"Módulo: {msg['module']}")
    if msg.get("retrieved"):
        with st.expander("Fragmentos recuperados"):
            for c in msg["retrieved"]:
                st.markdown(f"**{c['fuente']}** (similitud {c['similitud']}, {c.get('metodo', '')})")
                st.text(c["fragmento"])
    if msg.get("metrics"):
        with st.expander("Datos calculados (Pandas)"):
            st.json(msg["metrics"], expanded=False)


for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        render_extras(msg)

SUGERENCIAS = [
    "¿A qué contrataciones podría postular mi empresa?",
    "¿Qué entidades contratan servicios de soporte técnico?",
    "¿Quiénes son los proveedores con más adjudicaciones?",
    "¿Cómo puedo acceder a contratos de mayor valor?",
    "¿Qué dice la normativa sobre las obligaciones del proveedor?",
]

with st.bottom:
    elegida = st.pills(
        "Preguntas sugeridas",
        SUGERENCIAS,
        key=f"sugerencia_{len(st.session_state.messages)}",
        label_visibility="collapsed",
    )
    escrita = st.chat_input("Escribe tu pregunta...")

if question := (escrita or elegida):
    history = list(st.session_state.messages)
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        reply = {"role": "assistant", "content": ""}
        placeholder = st.empty()
        try:
            for event in get_rag().ask_stream(question, history):
                kind = event.get("type")
                if kind == "meta":
                    reply["module"] = event.get("module")
                elif kind == "chunk":
                    reply["content"] += event.get("text", "")
                    placeholder.markdown(reply["content"] + "▌")
                elif kind == "done":
                    reply["retrieved"] = event.get("retrieved", [])
                    reply["metrics"] = event.get("metrics", {})
        except Exception as error:  # noqa: BLE001
            reply["content"] += f"\n\n**Error:** {error}"
        placeholder.markdown(reply["content"])
        render_extras(reply)
    st.session_state.messages.append(reply)
