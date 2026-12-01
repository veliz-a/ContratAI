"""Recuperación documental sobre data/normativa/.

Usa embeddings de Gemini (con caché en disco, reanudable). Si los embeddings
no están completos o la API falla (p. ej. cuota del plan gratuito), recurre a
una búsqueda léxica local (BM25) para que la demo nunca se quede sin respuesta.
"""
import json
import math
import re
import time
import unicodedata
from collections import Counter

from pypdf import PdfReader

from .config import DATA

CACHE = DATA / "normativa" / "embeddings_cache.json"
BATCH = 50


def load_documents():
    docs = []
    folder = DATA / "normativa"
    for p in sorted(folder.rglob("*")):
        if not p.is_file() or p.name == "LEEME.md":
            continue
        try:
            if p.suffix.lower() == ".pdf":
                text = "\n".join(
                    page.extract_text() or "" for page in PdfReader(str(p)).pages
                )
            elif p.suffix.lower() in (".txt", ".md"):
                text = p.read_text(encoding="utf-8", errors="ignore")
            else:
                continue
            text = re.sub(r"\s+", " ", text).strip()
            for i in range(0, len(text), 900):
                chunk = text[i:i + 1100].strip()
                if len(chunk) > 80:
                    docs.append({"text": chunk, "source": p.name, "chunk": i // 900 + 1})
        except Exception as e:  # noqa: BLE001
            print(f"No se pudo leer {p.name}: {e}")
    return docs


def tokenize(text):
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return [w for w in re.findall(r"[a-z0-9]+", text) if len(w) > 2]


class DocumentRetriever:
    def __init__(self, gemini):
        self.gemini = gemini
        self.docs = load_documents()
        self.vectors = []
        self._bm25 = None

    # ---------- embeddings ----------
    def _signature(self):
        return [[d["source"], d["chunk"], len(d["text"])] for d in self.docs]

    def build(self, max_wait=None, progress=print):
        """Calcula (o reanuda) los embeddings. max_wait en segundos limita el
        tiempo total; si se agota, quedan parciales y se usa BM25."""
        if not self.docs:
            return
        sig = self._signature()
        if CACHE.exists():
            try:
                obj = json.loads(CACHE.read_text(encoding="utf-8"))
                if obj.get("signature") == sig:
                    self.vectors = obj["vectors"]
            except Exception:  # noqa: BLE001
                self.vectors = []
        start = time.time()
        while len(self.vectors) < len(self.docs):
            if max_wait is not None and time.time() - start > max_wait:
                return
            i = len(self.vectors)
            batch = [d["text"] for d in self.docs[i:i + BATCH]]
            try:
                self.vectors.extend(self.gemini.embed(batch))
            except Exception as e:  # noqa: BLE001
                msg = str(e)
                if not any(c in msg for c in ("429", "RESOURCE_EXHAUSTED", "503")):
                    raise
                if max_wait is not None:
                    return
                progress("Cuota de embeddings alcanzada; esperando 65 s...")
                time.sleep(65)
                continue
            CACHE.write_text(json.dumps({"signature": sig, "vectors": self.vectors}), encoding="utf-8")
            progress(f"Embeddings {len(self.vectors)}/{len(self.docs)}")

    @property
    def complete(self):
        return bool(self.docs) and len(self.vectors) == len(self.docs)

    # ---------- BM25 ----------
    def _bm25_search(self, query, k):
        if self._bm25 is None:
            toks = [tokenize(d["text"]) for d in self.docs]
            df = Counter(w for t in toks for w in set(t))
            n = len(toks)
            idf = {w: math.log(1 + (n - f + 0.5) / (f + 0.5)) for w, f in df.items()}
            avg = sum(map(len, toks)) / max(n, 1)
            self._bm25 = (toks, [Counter(t) for t in toks], idf, avg)
        toks, tfs, idf, avg = self._bm25
        q = set(tokenize(query))
        scores = []
        for t, tf in zip(toks, tfs):
            s = 0.0
            for w in q:
                f = tf.get(w)
                if f:
                    s += idf[w] * f * 2.2 / (f + 1.2 * (0.25 + 0.75 * len(t) / avg))
            scores.append(s)
        ids = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)[:k]
        top = scores[ids[0]] if ids and scores[ids[0]] else 1.0
        return [{**self.docs[i], "score": scores[i] / top, "metodo": "BM25 (léxico)"} for i in ids]

    def search(self, query, k=5):
        if not self.docs:
            return []
        if self.complete:
            try:
                import numpy as np
                q = np.array(self.gemini.embed([query])[0], dtype=float)
                q = q / (np.linalg.norm(q) + 1e-12)
                mat = np.array(self.vectors, dtype=float)
                mat = mat / (np.linalg.norm(mat, axis=1, keepdims=True) + 1e-12)
                scores = mat @ q
                ids = np.argsort(scores)[::-1][:k]
                return [
                    {**self.docs[int(i)], "score": float(scores[i]), "metodo": "embeddings Gemini"}
                    for i in ids
                ]
            except Exception as e:  # noqa: BLE001
                print(f"Búsqueda vectorial no disponible ({e}); usando BM25.")
        return self._bm25_search(query, k)
