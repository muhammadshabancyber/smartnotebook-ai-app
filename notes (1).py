"""Personal notes: validation on top of the database layer."""

from __future__ import annotations

from .database import Database

MAX_TITLE_LEN = 120
MAX_CONTENT_LEN = 50_000


class NoteError(ValueError):
    """Raised for invalid note input (message is user-facing)."""


def _clean(title: str, content: str) -> tuple[str, str]:
    title = (title or "").strip()[:MAX_TITLE_LEN] or "Untitled note"
    content = (content or "").strip()
    if not content:
        raise NoteError("A note can't be empty.")
    if len(content) > MAX_CONTENT_LEN:
        raise NoteError(f"Notes are limited to {MAX_CONTENT_LEN:,} characters.")
    return title, content


class NotesService:
    def __init__(self, db: Database):
        self.db = db

    def list(self, notebook_id: int) -> list[dict]:
        return self.db.list_notes(notebook_id)

    def create(self, notebook_id: int, title: str, content: str) -> int:
        title, content = _clean(title, content)
        note_id = self.db.create_note(notebook_id, title, content)
        self.db.touch_notebook(notebook_id)
        return note_id

    def update(self, note_id: int, title: str, content: str) -> None:
        if self.db.get_note(note_id) is None:
            raise NoteError("That note no longer exists.")
        title, content = _clean(title, content)
        self.db.update_note(note_id, title, content)

    def delete(self, note_id: int) -> None:
        self.db.delete_note(note_id)
