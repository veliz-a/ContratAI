"""Genera (o reanuda) los embeddings de data/normativa/ una sola vez.

    uv run python build_embeddings.py

Con el plan gratuito de Gemini tarda ~20 min; se puede interrumpir y reanudar.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from contratai.llm import GeminiService  # noqa: E402
from contratai.retrieval import DocumentRetriever  # noqa: E402

r = DocumentRetriever(GeminiService())
r.build(progress=lambda m: print(m, flush=True))
print("LISTO" if r.complete else "Incompleto")
