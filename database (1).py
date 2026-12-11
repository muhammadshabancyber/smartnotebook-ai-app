"""SQLite persistence for notebooks, sources, chunks, chat, notes and studio items."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Sequence

import numpy as np

SCHEMA = """
CREATE TABLE IF NOT EXISTS notebooks (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS documents (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    notebook_id  INTEGER NOT NULL REFERENCES notebooks(id) ON DELETE CASCADE,
    filename     TEXT NOT NULL,
    file_type    TEXT NOT NULL,
    num_pages    INTEGER,
    num_chars    INTEGER NOT NULL,
    content_hash TEXT NOT NULL,
    embedded     INTEGER NOT NULL DEFAULT 0,
    created_at   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS chunks (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id  INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    notebook_id  INTEGER NOT NULL,
    chunk_index  INTEGER NOT NULL,
    page         INTEGER,
    text         TEXT NOT NULL,
    embedding    BLOB
);
CREATE INDEX IF NOT EXISTS idx_chunks_notebook ON chunks(notebook_id);
CREATE INDEX IF NOT EXISTS idx_chunks_document ON chunks(document_id);

CREATE TABLE IF NOT EXISTS messages (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    notebook_id  INTEGER NOT NULL REFERENCES notebooks(id) ON DELETE CASCADE,
    role         TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content      TEXT NOT NULL,
    sources_json TEXT,
    created_at   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS notes (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    notebook_id  INTEGER NOT NULL REFERENCES notebooks(id) ON DELETE CASCADE,
    title        TEXT NOT NULL,
    content      TEXT NOT NULL,
    created_at   TEXT NOT NULL,
    updated_at   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS studio_items (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    notebook_id  INTEGER NOT NULL REFERENCES notebooks(id) ON DELETE CASCADE,
    kind         TEXT NOT NULL,
    title        TEXT NOT NULL,
    content_json TEXT NOT NULL,
    created_at   TEXT NOT NULL
);
"""


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _to_blob(vec: np.ndarray | None) -> bytes | None:
    if vec is None:
        return None
    return np.asarray(vec, dtype=np.float32).tobytes()


def _from_blob(blob: bytes | None) -> np.ndarray | None:
    if blob is None:
        return None
    return np.frombuffer(blob, dtype=np.float32)


class Database:
    """Small repository class wrapping all SQL. Opens one connection per operation,
    which is safe with Streamlit's multi-threaded script runs."""

    def __init__(self, path: str | Path):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with self._conn() as conn:
            conn.executescript(SCHEMA)

    @contextmanager
    def _conn(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path, timeout=30)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    # ------------------------------------------------------------------ notebooks
    def create_notebook(self, name: str) -> int:
        now = _now()
        with self._conn() as conn:
            cur = conn.execute(
                "INSERT INTO notebooks (name, created_at, updated_at) VALUES (?, ?, ?)",
                (name, now, now),
            )
            return int(cur.lastrowid)

    def list_notebooks(self) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT n.*, (SELECT COUNT(*) FROM documents d WHERE d.notebook_id = n.id) AS doc_count
                   FROM notebooks n ORDER BY n.updated_at DESC, n.id DESC"""
            ).fetchall()
        return [dict(r) for r in rows]

    def get_notebook(self, notebook_id: int) -> dict | None:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM notebooks WHERE id = ?", (notebook_id,)).fetchone()
        return dict(row) if row else None

    def rename_notebook(self, notebook_id: int, name: str) -> None:
        with self._conn() as conn:
            conn.execute(
                "UPDATE notebooks SET name = ?, updated_at = ? WHERE id = ?",
                (name, _now(), notebook_id),
            )

    def touch_notebook(self, notebook_id: int) -> None:
        with self._conn() as conn:
            conn.execute("UPDATE notebooks SET updated_at = ? WHERE id = ?", (_now(), notebook_id))

    def delete_notebook(self, notebook_id: int) -> None:
        with self._conn() as conn:
            # chunks reference documents (cascade), documents reference notebooks (cascade)
            conn.execute("DELETE FROM notebooks WHERE id = ?", (notebook_id,))

    # ------------------------------------------------------------------ documents
    def add_document(
        self,
        notebook_id: int,
        filename: str,
        file_type: str,
        num_pages: int | None,
        num_chars: int,
        content_hash: str,
        chunks: Sequence[dict],
        embeddings: np.ndarray | None = None,
    ) -> int:
        """Insert a document and all of its chunks in a single transaction."""
        if embeddings is not None and len(embeddings) != len(chunks):
            raise ValueError("Number of embeddings does not match number of chunks")
        with self._conn() as conn:
            cur = conn.execute(
                """INSERT INTO documents (notebook_id, filename, file_type, num_pages, num_chars,
                                          content_hash, embedded, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    notebook_id,
                    filename,
                    file_type,
                    num_pages,
                    num_chars,
                    content_hash,
                    1 if embeddings is not None else 0,
                    _now(),
                ),
            )
            doc_id = int(cur.lastrowid)
            conn.executemany(
                """INSERT INTO chunks (document_id, notebook_id, chunk_index, page, text, embedding)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                [
                    (
                        doc_id,
                        notebook_id,
                        c["chunk_index"],
                        c.get("page"),
                        c["text"],
                        _to_blob(embeddings[i]) if embeddings is not None else None,
                    )
                    for i, c in enumerate(chunks)
                ],
            )
            conn.execute("UPDATE notebooks SET updated_at = ? WHERE id = ?", (_now(), notebook_id))
            return doc_id

    def document_exists(self, notebook_id: int, content_hash: str) -> bool:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT 1 FROM documents WHERE notebook_id = ? AND content_hash = ?",
                (notebook_id, content_hash),
            ).fetchone()
        return row is not None

    def list_documents(self, notebook_id: int) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT d.*, (SELECT COUNT(*) FROM chunks c WHERE c.document_id = d.id) AS chunk_count
                   FROM documents d WHERE d.notebook_id = ? ORDER BY d.id""",
                (notebook_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    def delete_document(self, document_id: int) -> None:
        with self._conn() as conn:
            conn.execute("DELETE FROM documents WHERE id = ?", (document_id,))

    def get_document_preview(self, document_id: int, max_chars: int = 2000) -> str:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT text FROM chunks WHERE document_id = ? ORDER BY chunk_index LIMIT 4",
                (document_id,),
            ).fetchall()
        text = "\n\n".join(r["text"] for r in rows)
        return text[:max_chars] + ("…" if len(text) > max_chars else "")

    def get_chunks(self, notebook_id: int, document_ids: Sequence[int] | None = None) -> list[dict]:
        """Return chunks (with decoded embeddings) for a notebook, optionally filtered."""
        sql = """SELECT c.id, c.document_id, c.chunk_index, c.page, c.text, c.embedding, d.filename
                 FROM chunks c JOIN documents d ON d.id = c.document_id
                 WHERE c.notebook_id = ?"""
        params: list[Any] = [notebook_id]
        if document_ids is not None:
            if not document_ids:
                return []
            sql += f" AND c.document_id IN ({','.join('?' * len(document_ids))})"
            params.extend(int(i) for i in document_ids)
        sql += " ORDER BY c.document_id, c.chunk_index"
        with self._conn() as conn:
            rows = conn.execute(sql, params).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["embedding"] = _from_blob(d["embedding"])
            out.append(d)
        return out

    # ------------------------------------------------------------------ chat
    def add_message(self, notebook_id: int, role: str, content: str, sources: list | None = None) -> int:
        with self._conn() as conn:
            cur = conn.execute(
                "INSERT INTO messages (notebook_id, role, content, sources_json, created_at) VALUES (?, ?, ?, ?, ?)",
                (notebook_id, role, content, json.dumps(sources) if sources else None, _now()),
            )
            return int(cur.lastrowid)

    def list_messages(self, notebook_id: int) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM messages WHERE notebook_id = ? ORDER BY id", (notebook_id,)
            ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["sources"] = json.loads(d.pop("sources_json")) if d.get("sources_json") else []
            out.append(d)
        return out

    def clear_messages(self, notebook_id: int) -> None:
        with self._conn() as conn:
            conn.execute("DELETE FROM messages WHERE notebook_id = ?", (notebook_id,))

    # ------------------------------------------------------------------ notes
    def create_note(self, notebook_id: int, title: str, content: str) -> int:
        now = _now()
        with self._conn() as conn:
            cur = conn.execute(
                "INSERT INTO notes (notebook_id, title, content, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                (notebook_id, title, content, now, now),
            )
            return int(cur.lastrowid)

    def update_note(self, note_id: int, title: str, content: str) -> None:
        with self._conn() as conn:
            conn.execute(
                "UPDATE notes SET title = ?, content = ?, updated_at = ? WHERE id = ?",
                (title, content, _now(), note_id),
            )

    def delete_note(self, note_id: int) -> None:
        with self._conn() as conn:
            conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))

    def get_note(self, note_id: int) -> dict | None:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
        return dict(row) if row else None

    def list_notes(self, notebook_id: int) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM notes WHERE notebook_id = ? ORDER BY updated_at DESC, id DESC",
                (notebook_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    # ------------------------------------------------------------------ studio
    def save_studio_item(self, notebook_id: int, kind: str, title: str, content: Any) -> int:
        with self._conn() as conn:
            cur = conn.execute(
                "INSERT INTO studio_items (notebook_id, kind, title, content_json, created_at) VALUES (?, ?, ?, ?, ?)",
                (notebook_id, kind, title, json.dumps(content), _now()),
            )
            return int(cur.lastrowid)

    def latest_studio_item(self, notebook_id: int, kind: str) -> dict | None:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM studio_items WHERE notebook_id = ? AND kind = ? ORDER BY id DESC LIMIT 1",
                (notebook_id, kind),
            ).fetchone()
        if not row:
            return None
        d = dict(row)
        d["content"] = json.loads(d.pop("content_json"))
        return d

    def delete_studio_item(self, item_id: int) -> None:
        with self._conn() as conn:
            conn.execute("DELETE FROM studio_items WHERE id = ?", (item_id,))
