"""Main chat panel: grounded Q&A over the notebook's sources."""

from __future__ import annotations

import html

import streamlit as st

from core.database import Database
from core.gemini_client import GeminiClient, GeminiError
from core.notes import NotesService
from core.rag import RAGEngine, format_source_ref
from ui.state import flash, require_ai

SUGGESTIONS = [
    "Summarize the main ideas of these sources",
    "What are the most important terms and definitions?",
    "What questions do these sources leave unanswered?",
]


def render_sources(sources: list[dict]) -> None:
    if not sources:
        return
    cited = [s for s in sources if s.get("cited")]
    shown = cited or sources
    seen, chips = set(), []
    for s in shown:
        ref = format_source_ref(s["filename"], s.get("page"))
        if ref not in seen:
            seen.add(ref)
            chips.append(f'<span class="sn-chip">📄 {html.escape(ref)}</span>')
    title = "Sources cited" if cited else "Retrieved from"
    st.markdown(f'<div class="sn-muted">{title}</div>{"".join(chips)}', unsafe_allow_html=True)
    with st.expander("View passages"):
        for s in shown:
            st.markdown(f"**[{s['label']}] {format_source_ref(s['filename'], s.get('page'))}**")
            st.caption(s["text"])


def _save_answer_to_notes(db: Database, notebook_id: int, question: str, answer: str) -> None:
    title = f"Q: {question[:80]}" if question else "Saved chat answer"
    NotesService(db).create(notebook_id, title, answer)
    flash("success", "Answer saved to Notes.")


def _queue_question(q: str) -> None:
    st.session_state.pending_question = q


def render(db: Database, ai: GeminiClient | None, notebook_id: int, selected_ids: list[int], docs: list[dict]) -> None:
    messages = db.list_messages(notebook_id)
    with st.container(border=True):
        head, action = st.columns([3, 1], vertical_alignment="center")
        head.markdown('<div class="sn-panel-title">💬 Chat</div>', unsafe_allow_html=True)
        if messages:
            with action.popover("Clear", icon=":material/delete_sweep:", width="stretch"):
                st.write("Delete this notebook's chat history?")
                if st.button("Clear chat", type="primary", key=f"clear_chat_{notebook_id}"):
                    db.clear_messages(notebook_id)
                    st.rerun()

        box = st.container(height=540, border=False)
        with box:
            if not messages:
                if docs:
                    st.markdown("#### Ask anything about your sources")
                    st.caption("Answers are grounded in your documents, with citations and page numbers.")
                    for i, s in enumerate(SUGGESTIONS):
                        st.button(f"💡 {s}", key=f"sugg_{notebook_id}_{i}", on_click=_queue_question, args=(s,))
                else:
                    st.info("Upload a source in the **Sources** panel to start chatting.", icon="📚")

            last_question = ""
            for m in messages:
                if m["role"] == "user":
                    last_question = m["content"]
                with st.chat_message(m["role"], avatar="🧑" if m["role"] == "user" else "✨"):
                    st.markdown(m["content"])
                    if m["role"] == "assistant":
                        render_sources(m["sources"])
                        st.button(
                            "📝 Save to notes",
                            key=f"save_msg_{m['id']}",
                            on_click=_save_answer_to_notes,
                            args=(db, notebook_id, last_question, m["content"]),
                        )

        typed = st.chat_input(
            "Ask a question about your sources…" if docs else "Upload a source to start chatting",
            key=f"chat_input_{notebook_id}",
            disabled=not docs,
            max_chars=2000,
        )
        question = typed or st.session_state.pop("pending_question", None)
        if not question:
            return
        if not require_ai(ai):
            return
        if not selected_ids:
            st.warning("Select at least one source in the Sources panel.", icon="☑️")
            return

        history = [{"role": m["role"], "content": m["content"]} for m in messages]
        with box:
            with st.chat_message("user", avatar="🧑"):
                st.markdown(question)
            with st.chat_message("assistant", avatar="✨"):
                with st.spinner("Searching your sources and thinking…"):
                    try:
                        answer, sources = RAGEngine(db, ai).answer(notebook_id, question, history, selected_ids)
                    except GeminiError as exc:
                        st.error(str(exc), icon="⚠️")
                        return
        db.add_message(notebook_id, "user", question)
        db.add_message(notebook_id, "assistant", answer, sources)
        st.rerun()
