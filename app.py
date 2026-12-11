"""SmartNotebook AI — chat with your documents and turn them into study materials.

Run locally with:  streamlit run app.py
"""

import html

import streamlit as st

st.set_page_config(
    page_title="SmartNotebook AI",
    page_icon="📓",
    layout="wide",
    initial_sidebar_state="expanded",
)

from ui import chat, sidebar, sources, studio, styles  # noqa: E402
from ui.state import get_ai, get_db, show_flashes  # noqa: E402


def render_welcome() -> None:
    st.markdown(
        '<div class="sn-hero"><h1>Welcome to SmartNotebook <span style="color:#6366f1">AI</span></h1>'
        "<p>Upload your PDFs, Word documents and text files, ask questions with cited answers, "
        "and turn them into summaries, flashcards and quizzes.</p></div>",
        unsafe_allow_html=True,
    )
    features = [
        ("📚 Sources", "Upload PDF, DOCX and TXT files into separate notebooks."),
        ("💬 Grounded chat", "Answers come only from your documents, with page references."),
        ("🎓 Studio", "Summaries, key points, simple explanations, flashcards and quizzes."),
        ("🗒️ Notes", "Write your own notes and save AI answers for later."),
    ]
    cols = st.columns(len(features))
    for col, (title, text) in zip(cols, features):
        col.markdown(f'<div class="sn-feature"><b>{title}</b>{text}</div>', unsafe_allow_html=True)
    st.write("")
    st.info("👈 Create your first notebook in the sidebar to get started.")


def main() -> None:
    styles.inject()
    db = get_db()
    notebook_id = sidebar.render(db)
    if notebook_id is None:
        show_flashes()
        render_welcome()
        return

    notebook = db.get_notebook(notebook_id)
    ai = get_ai()

    docs_count = len(db.list_documents(notebook_id))
    notes_count = len(db.list_notes(notebook_id))
    st.markdown(
        f'<div class="sn-header-title">📓 {html.escape(notebook["name"])}</div>'
        f'<div class="sn-header-meta">{docs_count} source(s) · {notes_count} note(s)</div>',
        unsafe_allow_html=True,
    )
    if ai is None:
        st.warning(
            "AI features are off until a Gemini API key is configured — see **AI settings** in the sidebar.",
            icon="🔑",
        )
    show_flashes()

    col_sources, col_chat, col_studio = st.columns([1.05, 2, 1.45], gap="medium")
    with col_sources:
        selected_ids, docs = sources.render(db, ai, notebook_id)
    with col_chat:
        chat.render(db, ai, notebook_id, selected_ids, docs)
    with col_studio:
        studio.render(db, ai, notebook_id, selected_ids)


main()
