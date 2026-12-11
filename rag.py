"""Retrieval-augmented generation: indexing, hybrid retrieval and grounded answers.

Retrieval combines Gemini embeddings (cosine similarity with NumPy — a simple,
dependency-free vector search) with BM25 keyword scoring. If embeddings are not
available (e.g. quota errors while indexing) keyword search still works.
"""

from __future__ import annotations

import logging
import math
import re
from collections import Counter
from dataclasses import asdict, dataclass
from typing import Sequence

import numpy as np

from . import config
from .database import Database
from .document_processor import ProcessedDocument
from .gemini_client import GeminiClient, GeminiError

logger = logging.getLogger(__name__)

NOT_FOUND_MESSAGE = "I couldn't find this information in your uploaded sources."

GROUNDED_SYSTEM_PROMPT = f"""You are SmartNotebook AI, a research assistant that answers ONLY from the source excerpts provided by the user.

Rules:
1. Base every statement strictly on the SOURCES. Do not use outside knowledge, even if you know the answer.
2. Cite the excerpts you used with their labels in square brackets right after the relevant sentence, e.g. [S1] or [S2][S4].
3. If the SOURCES do not contain the answer, reply with: "{NOT_FOUND_MESSAGE}" Then, if useful, briefly mention what related information the sources do contain.
4. If the sources only partly answer the question, answer that part and clearly say what is missing.
5. Use the conversation history only to understand follow-up questions (what "it", "that", "more" refer to). Still answer from the SOURCES.
6. Write clearly, using short paragraphs or bullet points where helpful. Use Markdown."""

_STOPWORDS = set(
    """a an and are as at be been but by can could did do does for from had has have how i if in into is it
    its me my no not of on or our so than that the their them then there these they this to was we were what
    when where which who whom why will with would you your about tell explain describe please give more""".split()
)


@dataclass
class RetrievedChunk:
    label: str
    chunk_id: int
    document_id: int
    filename: str
    page: int | None
    text: str
    score: float


def tokenize(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in _STOPWORDS and len(t) > 1]


def bm25_scores(query_tokens: Sequence[str], docs_tokens: Sequence[Sequence[str]], k1: float = 1.5, b: float = 0.75) -> np.ndarray:
    n = len(docs_tokens)
    scores = np.zeros(n, dtype=np.float32)
    if n == 0 or not query_tokens:
        return scores
    avgdl = (sum(len(d) for d in docs_tokens) / n) or 1.0
    df: Counter = Counter()
    for d in docs_tokens:
        df.update(set(d))
    q_terms = set(query_tokens)
    for i, d in enumerate(docs_tokens):
        tf = Counter(d)
        dl = len(d)
        s = 0.0
        for t in q_terms:
            f = tf.get(t, 0)
            if not f:
                continue
            idf = math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
            s += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * dl / avgdl))
        scores[i] = s
    return scores


def format_source_ref(filename: str, page: int | None) -> str:
    return f"{filename}, page {page}" if page else filename


class RAGEngine:
    def __init__(self, db: Database, ai: GeminiClient | None):
        self.db = db
        self.ai = ai

    # ---------------------------------------------------------------- indexing
    def index_document(self, notebook_id: int, doc: ProcessedDocument) -> tuple[int, bool]:
        """Embed and store a processed document. Returns (document_id, embedded?)."""
        embeddings = None
        if self.ai is not None and doc.chunks:
            try:
                embeddings = self.ai.embed_texts([c["text"] for c in doc.chunks], "RETRIEVAL_DOCUMENT")
            except GeminiError as exc:
                logger.warning("Embedding failed for %s, using keyword search only: %s", doc.filename, exc)
                embeddings = None
        doc_id = self.db.add_document(
            notebook_id=notebook_id,
            filename=doc.filename,
            file_type=doc.file_type,
            num_pages=doc.num_pages,
            num_chars=doc.num_chars,
            content_hash=doc.content_hash,
            chunks=doc.chunks,
            embeddings=embeddings,
        )
        return doc_id, embeddings is not None

    # ---------------------------------------------------------------- retrieval
    def retrieve(
        self,
        notebook_id: int,
        query: str,
        document_ids: Sequence[int] | None = None,
        top_k: int = config.TOP_K,
    ) -> list[RetrievedChunk]:
        chunks = self.db.get_chunks(notebook_id, document_ids)
        if not chunks:
            return []

        kw = bm25_scores(tokenize(query), [tokenize(c["text"]) for c in chunks])
        if kw.max() > 0:
            kw = kw / kw.max()

        has_vec = np.array([c["embedding"] is not None for c in chunks])
        query_vec = None
        if self.ai is not None and has_vec.any():
            try:
                query_vec = self.ai.embed_texts([query], "RETRIEVAL_QUERY")[0]
            except GeminiError as exc:
                logger.warning("Query embedding failed, falling back to keyword search: %s", exc)

        if query_vec is not None:
            scores = np.zeros(len(chunks), dtype=np.float32)
            for i, c in enumerate(chunks):
                emb = c["embedding"]
                if emb is not None and emb.shape == query_vec.shape:
                    scores[i] = 0.75 * float(np.dot(emb, query_vec)) + 0.25 * kw[i]
                else:
                    scores[i] = 0.6 * kw[i]
        else:
            scores = kw
            if scores.max() <= 0:
                # No keyword overlap (e.g. "summarise this"): use the opening chunks.
                scores = np.linspace(1.0, 0.0, len(chunks), dtype=np.float32)

        order = np.argsort(-scores)[:top_k]
        results = []
        for rank, idx in enumerate(order, start=1):
            c = chunks[int(idx)]
            results.append(
                RetrievedChunk(
                    label=f"S{rank}",
                    chunk_id=c["id"],
                    document_id=c["document_id"],
                    filename=c["filename"],
                    page=c["page"],
                    text=c["text"],
                    score=float(scores[int(idx)]),
                )
            )
        return results

    # ---------------------------------------------------------------- answering
    @staticmethod
    def build_context(chunks: Sequence[RetrievedChunk]) -> str:
        return "\n\n".join(
            f"[{c.label}] (from {format_source_ref(c.filename, c.page)})\n{c.text}" for c in chunks
        )

    @staticmethod
    def _clean_history(history: Sequence[dict]) -> list[dict]:
        cleaned = []
        for m in history[-config.CHAT_HISTORY_TURNS :]:
            text = re.sub(r"\s*\[S\d+\]", "", m["content"]) if m["role"] == "assistant" else m["content"]
            cleaned.append({"role": m["role"], "content": text})
        # Gemini expects the history to start with a user turn.
        while cleaned and cleaned[0]["role"] != "user":
            cleaned.pop(0)
        return cleaned

    def answer(
        self,
        notebook_id: int,
        question: str,
        history: Sequence[dict] = (),
        document_ids: Sequence[int] | None = None,
    ) -> tuple[str, list[dict]]:
        """Answer a question grounded in the notebook's sources.

        Returns (markdown answer, list of source dicts with a ``cited`` flag).
        """
        if self.ai is None:
            raise GeminiError("No Gemini API key configured. Add GEMINI_API_KEY to use the chat.")
        question = question.strip()
        # Follow-ups like "explain that further" need the previous question for retrieval.
        previous_user = [m["content"] for m in history if m["role"] == "user"][-1:]
        retrieval_query = " ".join(previous_user + [question])

        retrieved = self.retrieve(notebook_id, retrieval_query, document_ids)
        if not retrieved:
            return (
                "There are no sources selected in this notebook yet. Upload or select a document "
                "in the Sources panel, then ask again.",
                [],
            )

        prompt = (
            f"SOURCES:\n{self.build_context(retrieved)}\n\n"
            f"QUESTION: {question}\n\n"
            "Answer using only the SOURCES above and cite them like [S1]."
        )
        answer = self.ai.generate_text(
            prompt, system=GROUNDED_SYSTEM_PROMPT, history=self._clean_history(history), temperature=0.2
        )
        cited = {int(n) for n in re.findall(r"\[S(\d+)\]", answer)}
        sources = []
        for c in retrieved:
            d = asdict(c)
            d["cited"] = int(c.label[1:]) in cited
            d["text"] = c.text[:600]
            sources.append(d)
        return answer, sources
