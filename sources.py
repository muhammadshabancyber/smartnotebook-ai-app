"""Sources panel: upload, list, select, preview and remove documents."""

from __future__ import annotations

import streamlit as st

from core import config
from core.database import Database
from core.document_processor import DocumentError, process_file
from core.gemini_client import GeminiClient
from core.rag import RAGEngine
from ui.state import flash

ICONS = {"pdf": "📕", "docx": "📘", "txt": "📄"}


def _uploader_key(notebook_id: int) -> str:
    counter = st.session_state.setdefault(f"upload_counter_{notebook_id}", 0)
    return f"uploader_{notebook_id}_{counter}"


def _add_files(db: Database, ai: GeminiClient | None, notebook_id: int, files: list) -> None:
    rag = RAGEngine(db, ai)
    added, failed = 0, 0
    with st.status(f"Processing {len(files)} file(s)…", expanded=True) as status:
        for f in files[: config.MAX_FILES_PER_UPLOAD]:
            st.write(f"• {f.name}")
            try:
                data = f.getvalue()
                doc = process_file(f.name, data)
                if db.document_exists(notebook_id, doc.content_hash):
                    flash("warning", f"“{doc.filename}” is already in this notebook — skipped.")
                    continue
                _, embedded = rag.index_document(notebook_id, doc)
                added += 1
                if not embedded:
                    flash(
                        "warning",
                        f"“{doc.filename}” was added with keyword search only "
                        "(semantic indexing needs a working Gemini API key).",
                    )
            except DocumentError as exc:
                failed += 1
                flash("error", str(exc))
            except Exception as exc:  # unexpected parser failure: never crash the app
                failed += 1
                flash("error", f"Could not process “{f.name}”: {exc}")
        status.update(label="Done", state="complete")
    if len(files) > config.MAX_FILES_PER_UPLOAD:
        flash("warning", f"Only the first {config.MAX_FILES_PER_UPLOAD} files were processed.")
    if added:
        flash("success", f"Added {added} source(s).")
    # Reset the uploader by changing its key.
    st.session_state[f"upload_counter_{notebook_id}"] += 1
    st.rerun()


def render(db: Database, ai: GeminiClient | None, notebook_id: int) -> tuple[list[int], list[dict]]:
    """Render the panel. Returns (selected document ids, all documents)."""
    docs = db.list_documents(notebook_id)
    with st.container(border=True):
        st.markdown('<div class="sn-panel-title">📚 Sources</div>', unsafe_allow_html=True)

        files = st.file_uploader(
            "Add sources (PDF, DOCX, TXT)",
            type=[e.lstrip(".") for e in sorted(config.ALLOWED_EXTENSIONS)],
            accept_multiple_files=True,
            key=_uploader_key(notebook_id),
            help=f"Up to {config.MAX_FILES_PER_UPLOAD} files at a time, {config.MAX_FILE_SIZE_MB} MB each.",
        )
        if files:
            if st.button(f"➕ Add {len(files)} source(s)", type="primary", width="stretch"):
                _add_files(db, ai, notebook_id, files)

        if not docs:
            st.caption("No sources yet. Upload documents to chat with them and create study materials.")
            return [], docs

        st.markdown(f'<div class="sn-muted">Select sources to use ({len(docs)} total)</div>', unsafe_allow_html=True)
        selected = []
        for d in docs:
            c1, c2 = st.columns([5, 1.3], vertical_alignment="center")
            meta = f"{d['num_pages']} pages · " if d["num_pages"] else ""
            meta += f"{d['num_chars']:,} chars · {d['chunk_count']} chunks"
            if not d["embedded"]:
                meta += " · keyword search"
            with c1:
                checked = st.checkbox(
                    f"{ICONS.get(d['file_type'], '📄')} {d['filename']}",
                    value=True,
                    key=f"src_sel_{d['id']}",
                    help=meta,
                )
            confirm_key = f"confirm_rm_{d['id']}"
            c2.button("✕", key=f"ask_rm_{d['id']}", help="Remove source",
                      on_click=lambda k=confirm_key: st.session_state.update({k: True}))
            if st.session_state.get(confirm_key):
                st.caption(f"Remove **{d['filename']}** from this notebook?")
                y, n = st.columns(2)
                if y.button("Remove", key=f"del_doc_{d['id']}", type="primary", width="stretch"):
                    db.delete_document(d["id"])
                    st.session_state.pop(confirm_key, None)
                    flash("success", f"Removed “{d['filename']}”.")
                    st.rerun()
                if n.button("Cancel", key=f"cancel_rm_{d['id']}", width="stretch"):
                    st.session_state.pop(confirm_key, None)
                    st.rerun()
            if checked:
                selected.append(d["id"])

        with st.expander("👁 Preview a source"):
            names = {d["id"]: d["filename"] for d in docs}
            doc_id = st.selectbox("Source", list(names), format_func=names.get, key=f"preview_{notebook_id}")
            st.text(db.get_document_preview(doc_id))

    return selected, docs
