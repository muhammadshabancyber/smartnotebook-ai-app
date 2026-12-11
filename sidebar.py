"""Sidebar: branding, notebook navigation/management and AI settings."""

from __future__ import annotations

import streamlit as st

from core import config
from core.database import Database
from ui import styles
from ui.state import flash, get_api_key, get_model

MAX_NAME_LEN = 80


def _select(notebook_id: int | None) -> None:
    st.session_state.notebook_id = notebook_id


def _create_notebook(db: Database) -> None:
    with st.form("create_notebook", clear_on_submit=True, border=False):
        name = st.text_input(
            "New notebook", placeholder="e.g. Biology 101", max_chars=MAX_NAME_LEN, key="new_nb_name"
        )
        if st.form_submit_button("＋ Create notebook", type="primary", width="stretch"):
            name = (name or "").strip()
            if not name:
                st.error("Please enter a notebook name.")
            else:
                _select(db.create_notebook(name))
                st.rerun()


def _notebook_settings(db: Database, notebook: dict) -> None:
    with st.expander("⚙️ Notebook settings"):
        with st.form(f"rename_{notebook['id']}", border=False):
            new_name = st.text_input("Rename notebook", value=notebook["name"], max_chars=MAX_NAME_LEN)
            if st.form_submit_button("Save name", width="stretch"):
                new_name = (new_name or "").strip()
                if not new_name:
                    st.error("Name can't be empty.")
                else:
                    db.rename_notebook(notebook["id"], new_name)
                    flash("success", f"Notebook renamed to “{new_name}”.")
                    st.rerun()

        st.divider()
        confirm = st.checkbox(
            "Delete this notebook and all its sources, chats and notes",
            key=f"confirm_del_nb_{notebook['id']}",
        )
        if st.button("🗑️ Delete notebook", disabled=not confirm, width="stretch", key=f"del_nb_{notebook['id']}"):
            db.delete_notebook(notebook["id"])
            _select(None)
            flash("success", f"Deleted notebook “{notebook['name']}”.")
            st.rerun()


def _ai_settings() -> None:
    key, origin = get_api_key()
    with st.expander("🔑 AI settings", expanded=key is None):
        if origin == "config":
            st.success("Gemini API key loaded from secrets / environment.", icon="✅")
        elif origin == "session":
            st.info("Using a key entered for this session only (not saved).", icon="🔐")
            if st.button("Forget session key", width="stretch"):
                st.session_state.pop("session_api_key", None)
                st.rerun()
        else:
            st.warning("No Gemini API key found.", icon="⚠️")
            entered = st.text_input(
                "Paste a Gemini API key (kept in memory for this session only)",
                type="password",
                key="session_key_input",
            )
            if st.button("Use this key", width="stretch") and entered.strip():
                st.session_state.session_api_key = entered.strip()
                st.rerun()
            st.caption("Get a free key at aistudio.google.com/apikey.")

        current = get_model()
        options = list(dict.fromkeys([current, *config.AVAILABLE_MODELS]))
        st.selectbox(
            "Gemini model",
            options,
            key="gemini_model",  # value already initialised in session state by get_model()
            help="If a model isn't available for your key, pick another one.",
        )
        st.caption("Light/dark theme: ⋮ menu (top right) → Settings → Theme.")


def render(db: Database) -> int | None:
    """Render the sidebar and return the selected notebook id (or None)."""
    notebooks = db.list_notebooks()
    ids = [nb["id"] for nb in notebooks]
    current = st.session_state.get("notebook_id")
    if current not in ids:
        current = ids[0] if ids else None
        _select(current)

    with st.sidebar:
        st.markdown(styles.brand_html(), unsafe_allow_html=True)
        st.caption("Your AI research & study notebook")
        _create_notebook(db)

        st.markdown("**Notebooks**")
        if not notebooks:
            st.caption("No notebooks yet. Create one above to get started.")
        for nb in notebooks:
            label = f"📓 {nb['name']}"
            if nb["doc_count"]:
                label += f"  ·  {nb['doc_count']}"
            st.button(
                label,
                key=f"nb_btn_{nb['id']}",
                type="primary" if nb["id"] == current else "secondary",
                width="stretch",
                on_click=_select,
                args=(nb["id"],),
            )

        if current is not None:
            notebook = next(nb for nb in notebooks if nb["id"] == current)
            st.write("")
            _notebook_settings(db, notebook)
        _ai_settings()

    return current
