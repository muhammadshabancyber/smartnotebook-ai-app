"""Application settings.

Secrets are read from Streamlit secrets (``.streamlit/secrets.toml`` locally or the
Secrets box on Streamlit Community Cloud) first, then from environment variables
(optionally loaded from a local ``.env`` file). Nothing secret is hardcoded.
"""

from __future__ import annotations

import os
from pathlib import Path

try:  # python-dotenv is optional at runtime
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover
    pass

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "data" / "smartnotebook.db"

# ---- Uploads -----------------------------------------------------------------
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
MAX_FILE_SIZE_MB = 20
MAX_FILES_PER_UPLOAD = 10

# ---- Chunking & retrieval ----------------------------------------------------
CHUNK_SIZE = 1200  # characters
CHUNK_OVERLAP = 200  # characters
TOP_K = 6  # chunks sent to Gemini per question
CHAT_HISTORY_TURNS = 6  # previous messages sent for follow-up questions

# ---- Gemini ------------------------------------------------------------------
DEFAULT_CHAT_MODEL = "gemini-2.5-flash"
AVAILABLE_MODELS = [
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-2.5-pro",
    "gemini-3.5-flash",
]
EMBEDDING_MODEL = "gemini-embedding-001"
EMBEDDING_DIM = 768

# Max characters of source text sent for summaries / flashcards / quizzes.
# (~30k tokens: keeps requests inside free-tier per-minute token limits.)
MAX_STUDY_CONTEXT_CHARS = 120_000


def get_secret(name: str, default: str | None = None) -> str | None:
    """Return a setting from Streamlit secrets, then the environment."""
    try:
        import streamlit as st

        if name in st.secrets:
            value = st.secrets[name]
            if value not in (None, ""):
                return str(value)
    except Exception:  # no secrets.toml, or not running under Streamlit
        pass
    value = os.getenv(name)
    return value if value not in (None, "") else default


def get_api_key() -> str | None:
    return get_secret("GEMINI_API_KEY") or get_secret("GOOGLE_API_KEY")


def get_default_model() -> str:
    return get_secret("GEMINI_MODEL", DEFAULT_CHAT_MODEL) or DEFAULT_CHAT_MODEL


def get_db_path() -> str:
    return get_secret("SMARTNOTEBOOK_DB_PATH", str(DEFAULT_DB_PATH)) or str(DEFAULT_DB_PATH)
