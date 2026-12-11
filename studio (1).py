"""Studio panel: summaries, flashcards, quizzes and personal notes."""

from __future__ import annotations

import html

import streamlit as st

from core.database import Database
from core.gemini_client import GeminiClient, GeminiError
from core.notes import NoteError, NotesService
from core.study_tools import SUMMARY_MODES, StudyTools, build_study_context
from ui.state import flash, require_ai


# ------------------------------------------------------------------ helpers
def _context(db: Database, notebook_id: int, selected_ids: list[int]) -> tuple[str, list[str]] | None:
    if not selected_ids:
        st.warning("Select at least one source in the Sources panel.", icon="☑️")
        return None
    chunks = db.get_chunks(notebook_id, selected_ids)
    if not chunks:
        st.warning("The selected sources contain no text.", icon="📄")
        return None
    context, truncated = build_study_context(chunks)
    if truncated:
        flash("info", "Your sources are long, so a representative sample of them was used.")
    names = list(dict.fromkeys(c["filename"] for c in chunks))
    return context, names


def _source_caption(item: dict) -> None:
    names = item["content"].get("sources", [])
    st.caption(f"Generated {item['created_at']} UTC · from {', '.join(names) if names else 'your sources'}")


def _save_note(db: Database, notebook_id: int, title: str, content: str) -> None:
    NotesService(db).create(notebook_id, title, content)
    flash("success", "Saved to Notes.")


# ------------------------------------------------------------------ summary
def _summary_tab(db: Database, ai: GeminiClient | None, notebook_id: int, selected_ids: list[int]) -> None:
    mode = st.selectbox("What would you like?", list(SUMMARY_MODES), format_func=SUMMARY_MODES.get,
                        key=f"sum_mode_{notebook_id}")
    topic = ""
    if mode == "explain":
        topic = st.text_input("Concept to explain (optional)", placeholder="Leave empty to explain the hardest concepts",
                              key=f"sum_topic_{notebook_id}")

    if st.button("✨ Generate", type="primary", width="stretch", key=f"sum_gen_{notebook_id}"):
        if require_ai(ai) and (ctx := _context(db, notebook_id, selected_ids)):
            context, names = ctx
            with st.spinner(f"Creating {SUMMARY_MODES[mode].lower()}…"):
                try:
                    tools = StudyTools(ai)
                    if mode in ("short", "detailed"):
                        text = tools.summarize(context, mode)
                    elif mode == "key_points":
                        text = tools.key_points(context)
                    else:
                        text = tools.explain_concepts(context, topic)
                except GeminiError as exc:
                    st.error(str(exc), icon="⚠️")
                else:
                    title = SUMMARY_MODES[mode] + (f": {topic.strip()}" if topic.strip() else "")
                    db.save_studio_item(notebook_id, f"summary_{mode}", title, {"text": text, "sources": names})
                    st.rerun()

    item = db.latest_studio_item(notebook_id, f"summary_{mode}")
    if not item:
        st.caption("Nothing generated yet for this option.")
        return
    st.markdown(f"##### {item['title']}")
    _source_caption(item)
    with st.container(height=380, border=False):
        st.markdown(item["content"]["text"])
    c1, c2, c3 = st.columns(3)
    c1.button("📝 To notes", key=f"sum_note_{item['id']}", width="stretch",
              on_click=_save_note, args=(db, notebook_id, item["title"], item["content"]["text"]))
    c2.download_button("⬇️ .md", data=item["content"]["text"], file_name=f"{mode}_summary.md",
                       mime="text/markdown", key=f"sum_dl_{item['id']}", width="stretch")
    if c3.button("🗑 Delete", key=f"sum_del_{item['id']}", width="stretch"):
        db.delete_studio_item(item["id"])
        st.rerun()


# ------------------------------------------------------------------ flashcards
def _fc_move(item_id: int, delta: int, total: int) -> None:
    key = f"fc_idx_{item_id}"
    st.session_state[key] = max(0, min(total - 1, st.session_state.get(key, 0) + delta))
    st.session_state[f"fc_flip_{item_id}"] = False


def _fc_flip(item_id: int) -> None:
    key = f"fc_flip_{item_id}"
    st.session_state[key] = not st.session_state.get(key, False)


def _flashcards_tab(db: Database, ai: GeminiClient | None, notebook_id: int, selected_ids: list[int]) -> None:
    count = st.slider("Number of cards", 5, 25, 10, key=f"fc_count_{notebook_id}")
    if st.button("🃏 Generate flashcards", type="primary", width="stretch", key=f"fc_gen_{notebook_id}"):
        if require_ai(ai) and (ctx := _context(db, notebook_id, selected_ids)):
            context, names = ctx
            with st.spinner("Creating flashcards…"):
                try:
                    cards = StudyTools(ai).flashcards(context, count)
                except GeminiError as exc:
                    st.error(str(exc), icon="⚠️")
                else:
                    db.save_studio_item(notebook_id, "flashcards", f"{len(cards)} flashcards",
                                        {"cards": cards, "sources": names})
                    st.rerun()

    item = db.latest_studio_item(notebook_id, "flashcards")
    if not item:
        st.caption("No flashcards yet.")
        return
    cards = item["content"]["cards"]
    total = len(cards)
    idx = min(st.session_state.get(f"fc_idx_{item['id']}", 0), total - 1)
    flipped = st.session_state.get(f"fc_flip_{item['id']}", False)
    card = cards[idx]

    _source_caption(item)
    side, text = ("Answer", card["answer"]) if flipped else ("Question", card["question"])
    st.markdown(
        f'<div class="sn-card {"answer" if flipped else ""}">'
        f'<div class="sn-card-side">{side} · {idx + 1} / {total}</div>'
        f'<div class="sn-card-text">{html.escape(text)}</div></div>',
        unsafe_allow_html=True,
    )
    st.progress((idx + 1) / total)
    c1, c2, c3 = st.columns(3)
    c1.button("◀ Prev", key=f"fc_prev_{item['id']}", width="stretch", disabled=idx == 0,
              on_click=_fc_move, args=(item["id"], -1, total))
    c2.button("🔄 Flip", key=f"fc_flip_btn_{item['id']}", width="stretch", type="primary",
              on_click=_fc_flip, args=(item["id"],))
    c3.button("Next ▶", key=f"fc_next_{item['id']}", width="stretch", disabled=idx >= total - 1,
              on_click=_fc_move, args=(item["id"], 1, total))

    with st.expander("All cards"):
        for i, c in enumerate(cards, 1):
            st.markdown(f"**{i}. {c['question']}**  \n{c['answer']}")
        md = "\n\n".join(f"**Q{i}. {c['question']}**\n\nA: {c['answer']}" for i, c in enumerate(cards, 1))
        st.button("📝 Save all to notes", key=f"fc_note_{item['id']}",
                  on_click=_save_note, args=(db, notebook_id, "Flashcards", md))


# ------------------------------------------------------------------ quiz
def _quiz_submit(item_id: int) -> None:
    st.session_state[f"quiz_submitted_{item_id}"] = True


def _quiz_reset(item_id: int, n: int) -> None:
    st.session_state[f"quiz_submitted_{item_id}"] = False
    for i in range(n):
        st.session_state.pop(f"quiz_{item_id}_{i}", None)


def _quiz_tab(db: Database, ai: GeminiClient | None, notebook_id: int, selected_ids: list[int]) -> None:
    c1, c2 = st.columns(2)
    count = c1.slider("Questions", 3, 15, 5, key=f"quiz_count_{notebook_id}")
    difficulty = c2.selectbox("Difficulty", ["easy", "medium", "hard"], index=1, key=f"quiz_diff_{notebook_id}")
    if st.button("❓ Generate quiz", type="primary", width="stretch", key=f"quiz_gen_{notebook_id}"):
        if require_ai(ai) and (ctx := _context(db, notebook_id, selected_ids)):
            context, names = ctx
            with st.spinner("Writing quiz questions…"):
                try:
                    questions = StudyTools(ai).quiz(context, count, difficulty)
                except GeminiError as exc:
                    st.error(str(exc), icon="⚠️")
                else:
                    db.save_studio_item(notebook_id, "quiz", f"{len(questions)}-question {difficulty} quiz",
                                        {"questions": questions, "sources": names})
                    st.rerun()

    item = db.latest_studio_item(notebook_id, "quiz")
    if not item:
        st.caption("No quiz yet.")
        return
    questions = item["content"]["questions"]
    item_id = item["id"]
    submitted = st.session_state.get(f"quiz_submitted_{item_id}", False)
    st.markdown(f"##### {item['title']}")
    _source_caption(item)

    letters = "ABCDEF"
    score = 0
    with st.container(height=430, border=False):
        for i, q in enumerate(questions):
            st.markdown(f"**{i + 1}. {q['question']}**")
            opts = q["options"]
            choice = st.radio(
                f"Question {i + 1}",
                list(range(len(opts))),
                format_func=lambda j, o=opts: f"{letters[j]}. {o[j]}",
                index=None,
                key=f"quiz_{item_id}_{i}",
                disabled=submitted,
                label_visibility="collapsed",
            )
            if submitted:
                correct = q["correct_index"]
                if choice == correct:
                    score += 1
                    st.success(f"Correct! {q['explanation']}", icon="✅")
                else:
                    picked = "no answer" if choice is None else f"you chose {letters[choice]}"
                    st.error(
                        f"Incorrect ({picked}). Correct answer: **{letters[correct]}. {opts[correct]}**  \n"
                        f"{q['explanation']}",
                        icon="❌",
                    )

    if not submitted:
        answered = sum(st.session_state.get(f"quiz_{item_id}_{i}") is not None for i in range(len(questions)))
        st.caption(f"Answered {answered} of {len(questions)}")
        st.button("✅ Submit answers", type="primary", width="stretch", key=f"quiz_submit_{item_id}",
                  on_click=_quiz_submit, args=(item_id,))
    else:
        pct = round(100 * score / len(questions))
        st.markdown(f'<div class="sn-score">Score: {score} / {len(questions)} ({pct}%)</div>', unsafe_allow_html=True)
        st.progress(score / len(questions))
        st.button("🔁 Retake quiz", width="stretch", key=f"quiz_retake_{item_id}",
                  on_click=_quiz_reset, args=(item_id, len(questions)))


# ------------------------------------------------------------------ notes
def _notes_tab(db: Database, notebook_id: int) -> None:
    service = NotesService(db)
    editing_key = f"editing_note_{notebook_id}"
    editing = st.session_state.get(editing_key)  # None, "new" or a note id

    if editing is None:
        if st.button("＋ New note", type="primary", width="stretch", key=f"new_note_{notebook_id}"):
            st.session_state[editing_key] = "new"
            st.rerun()
    else:
        note = None if editing == "new" else db.get_note(editing)
        with st.form(f"note_form_{notebook_id}_{editing}", border=True):
            title = st.text_input("Title", value=note["title"] if note else "", max_chars=120)
            content = st.text_area("Note", value=note["content"] if note else "", height=220,
                                   placeholder="Write your thoughts… (Markdown supported)")
            s1, s2 = st.columns(2)
            save = s1.form_submit_button("💾 Save", type="primary", width="stretch")
            cancel = s2.form_submit_button("Cancel", width="stretch")
        if save:
            try:
                if note:
                    service.update(note["id"], title, content)
                else:
                    service.create(notebook_id, title, content)
            except NoteError as exc:
                st.error(str(exc))
            else:
                st.session_state[editing_key] = None
                flash("success", "Note saved.")
                st.rerun()
        if cancel:
            st.session_state[editing_key] = None
            st.rerun()

    notes = service.list(notebook_id)
    if not notes:
        st.caption("No notes yet. Write one, or save chat answers and summaries here.")
        return
    for n in notes:
        with st.expander(f"🗒️ {n['title']}"):
            st.markdown(n["content"])
            st.caption(f"Updated {n['updated_at']} UTC")
            c1, c2 = st.columns(2)
            if c1.button("✏️ Edit", key=f"edit_note_{n['id']}", width="stretch"):
                st.session_state[editing_key] = n["id"]
                st.rerun()
            if c2.button("🗑 Delete", key=f"del_note_{n['id']}", width="stretch"):
                service.delete(n["id"])
                if st.session_state.get(editing_key) == n["id"]:
                    st.session_state[editing_key] = None
                flash("success", "Note deleted.")
                st.rerun()


# ------------------------------------------------------------------ panel
def render(db: Database, ai: GeminiClient | None, notebook_id: int, selected_ids: list[int]) -> None:
    with st.container(border=True):
        st.markdown('<div class="sn-panel-title">🎓 Studio</div>', unsafe_allow_html=True)
        t1, t2, t3, t4 = st.tabs(["📝 Summary", "🃏 Cards", "❓ Quiz", "🗒️ Notes"])
        with t1:
            _summary_tab(db, ai, notebook_id, selected_ids)
        with t2:
            _flashcards_tab(db, ai, notebook_id, selected_ids)
        with t3:
            _quiz_tab(db, ai, notebook_id, selected_ids)
        with t4:
            _notes_tab(db, notebook_id)
