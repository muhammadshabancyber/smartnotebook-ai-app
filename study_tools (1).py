"""Studio tools: summaries, key points, concept explanations, flashcards and quizzes."""

from __future__ import annotations

from typing import Sequence

import numpy as np
from pydantic import BaseModel

from . import config
from .gemini_client import GeminiClient, GeminiError

STUDY_SYSTEM_PROMPT = """You are SmartNotebook AI's study assistant.
Use ONLY the source material supplied by the user. Never invent facts that are not in the sources.
If the sources are too short or unrelated for the request, say so plainly. Write in clear Markdown."""

SUMMARY_MODES = {
    "short": "Short summary",
    "detailed": "Detailed summary",
    "key_points": "Key points",
    "explain": "Explain difficult concepts",
}


# ---------------------------------------------------------------- schemas
class Flashcard(BaseModel):
    question: str
    answer: str


class FlashcardSet(BaseModel):
    cards: list[Flashcard]


class QuizQuestion(BaseModel):
    question: str
    options: list[str]
    correct_answer: str
    explanation: str


class Quiz(BaseModel):
    questions: list[QuizQuestion]


# ---------------------------------------------------------------- context
def build_study_context(chunks: Sequence[dict], max_chars: int = config.MAX_STUDY_CONTEXT_CHARS) -> tuple[str, bool]:
    """Join chunks into one context string, sampling evenly if over budget.

    Returns (context, truncated?).
    """
    if not chunks:
        return "", False
    chunks = list(chunks)
    truncated = False
    total = sum(len(c["text"]) for c in chunks)
    if total > max_chars:
        keep = max(1, int(len(chunks) * max_chars / total))
        idxs = sorted(set(np.linspace(0, len(chunks) - 1, keep).round().astype(int).tolist()))
        chunks = [chunks[i] for i in idxs]
        truncated = True
    parts: list[str] = []
    current = None
    for c in chunks:
        if c["filename"] != current:
            parts.append(f"=== Source: {c['filename']} ===")
            current = c["filename"]
        prefix = f"[page {c['page']}] " if c.get("page") else ""
        parts.append(prefix + c["text"])
    return "\n\n".join(parts), truncated


def _match_option(options: list[str], answer: str) -> int | None:
    answer = (answer or "").strip()
    for i, opt in enumerate(options):
        if opt.strip() == answer:
            return i
    low = answer.lower()
    for i, opt in enumerate(options):
        if opt.strip().lower() == low:
            return i
    letters = "ABCDEF"
    if len(answer) >= 1 and answer[0].upper() in letters[: len(options)] and (len(answer) == 1 or answer[1] in ").: "):
        return letters.index(answer[0].upper())
    # Fuzzy fallback: accept only an unambiguous containment match of a meaningful length.
    hits = [
        i for i, opt in enumerate(options)
        if len(low) >= 4 and len(opt.strip()) >= 4 and (low in opt.lower() or opt.strip().lower() in low)
    ]
    return hits[0] if len(hits) == 1 else None


# ---------------------------------------------------------------- tools
class StudyTools:
    def __init__(self, ai: GeminiClient):
        if ai is None:
            raise GeminiError("No Gemini API key configured. Add GEMINI_API_KEY to use the Studio tools.")
        self.ai = ai

    def _text(self, instruction: str, context: str, temperature: float = 0.3) -> str:
        prompt = f"{instruction}\n\nSOURCE MATERIAL:\n{context}"
        return self.ai.generate_text(prompt, system=STUDY_SYSTEM_PROMPT, temperature=temperature)

    def summarize(self, context: str, mode: str = "short") -> str:
        if mode == "short":
            instruction = (
                "Write a short summary (one paragraph of 4-6 sentences) of the source material, "
                "capturing its main purpose and most important ideas."
            )
        else:
            instruction = (
                "Write a detailed, well-structured summary of the source material. Use Markdown headings "
                "for the main sections/themes, explain each section in a few sentences or bullets, and "
                "finish with a short 'Conclusion' section. If there are several sources, cover each."
            )
        return self._text(instruction, context)

    def key_points(self, context: str) -> str:
        instruction = (
            "Extract the 8-12 most important points from the source material as a Markdown bullet list. "
            "Make each bullet one or two sentences, bold the key term at the start of each bullet, and "
            "order them from most to least important. Mention the source file in brackets if there are several."
        )
        return self._text(instruction, context)

    def explain_concepts(self, context: str, topic: str | None = None) -> str:
        if topic and topic.strip():
            instruction = (
                f"Explain the concept '{topic.strip()}' as it appears in the source material, in simple language "
                "a beginner can follow. Use a short definition, a plain-language explanation, an everyday analogy, "
                "and a small example. If the concept is not in the sources, say so clearly."
            )
        else:
            instruction = (
                "Identify the 3-5 most difficult or technical concepts in the source material and explain each in "
                "simple language a beginner can follow. For each concept use a '### Concept name' heading, then give "
                "a one-line definition, a plain-language explanation, and an everyday analogy or example."
            )
        return self._text(instruction, context)

    def flashcards(self, context: str, count: int = 10) -> list[dict]:
        prompt = (
            f"Create exactly {count} flashcards for studying the source material below. Each card has a clear, "
            "specific question on the front and a concise, accurate answer (1-3 sentences) on the back. Cover the "
            "most important facts, definitions and ideas, without duplicates.\n\n"
            f"SOURCE MATERIAL:\n{context}"
        )
        data = self.ai.generate_json(prompt, FlashcardSet, system=STUDY_SYSTEM_PROMPT)
        raw = data.get("cards", []) if isinstance(data, dict) else data
        cards = []
        for item in raw or []:
            if not isinstance(item, dict):
                continue
            q = str(item.get("question", "")).strip()
            a = str(item.get("answer", "")).strip()
            if q and a:
                cards.append({"question": q, "answer": a})
        if not cards:
            raise GeminiError("Gemini did not return any usable flashcards. Please try again.")
        return cards[:count]

    def quiz(self, context: str, count: int = 5, difficulty: str = "medium") -> list[dict]:
        prompt = (
            f"Create exactly {count} multiple-choice questions of {difficulty} difficulty that test understanding "
            "of the source material below. Each question must have exactly 4 distinct answer options, only one of "
            "which is correct. 'correct_answer' must be copied exactly from one of the options. 'explanation' "
            "explains in 1-2 sentences why it is correct, based on the sources. Do not prefix options with letters.\n\n"
            f"SOURCE MATERIAL:\n{context}"
        )
        data = self.ai.generate_json(prompt, Quiz, system=STUDY_SYSTEM_PROMPT)
        raw = data.get("questions", []) if isinstance(data, dict) else data
        questions = []
        for item in raw or []:
            if not isinstance(item, dict):
                continue
            q = str(item.get("question", "")).strip()
            options = [str(o).strip() for o in item.get("options", []) if str(o).strip()]
            if not q or not 2 <= len(options) <= 6:
                continue
            idx = _match_option(options, str(item.get("correct_answer", "")))
            if idx is None:
                continue
            questions.append(
                {
                    "question": q,
                    "options": options,
                    "correct_index": idx,
                    "explanation": str(item.get("explanation", "")).strip(),
                }
            )
        if not questions:
            raise GeminiError("Gemini did not return any usable quiz questions. Please try again.")
        return questions[:count]
