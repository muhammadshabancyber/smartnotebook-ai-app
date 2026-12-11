# smartnotebook-ai-app
# 📓 SmartNotebook AI

An AI-powered notebook inspired by NotebookLM. Upload your documents, ask questions with cited answers, and turn your sources into summaries, flashcards and quizzes — powered by Google Gemini.

## ✨ Features

| Area | What you can do |
|---|---|
| **Notebooks** | Create, rename and delete notebooks. Each one keeps its own sources, chat, notes and study materials. |
| **Sources** | Upload several PDF, DOCX and TXT files at once. Preview, select or remove sources. Files are validated (type, size, signature). |
| **AI chat (RAG)** | Ask questions about the selected sources. Answers come only from your documents, cite passages like `[S1]`, and show file names and PDF page numbers. Follow-up questions work. If the answer isn't in your sources, the app says so. |
| **Summaries** | Short summary, detailed summary, key points, and simple explanations of difficult concepts. Save results to notes or download them as Markdown. |
| **Flashcards** | Generate 5–25 cards, then use previous / flip / next. |
| **Quiz** | Generate multiple-choice questions (easy, medium or hard). After you submit, see the correct answers, explanations and your final score. You can retake the quiz. |
| **Notes** | Create, edit, save and delete personal notes. You can also save chat answers and summaries as notes. |
| **Theme** | Light and dark themes (⋮ menu → Settings → Theme). |

## 🗂 Project structure

```
smartnotebook-ai/
├── app.py                    # Main Streamlit application (layout & routing)
├── core/                     # Non-UI logic (fully testable)
│   ├── config.py             # Settings; reads secrets from st.secrets / env vars
│   ├── database.py           # SQLite storage (notebooks, sources, chunks, chat, notes, studio)
│   ├── document_processor.py # File validation, PDF/DOCX/TXT extraction, chunking
│   ├── gemini_client.py      # Gemini API wrapper (google-genai), retries, friendly errors
│   ├── rag.py                # Embeddings + BM25 hybrid retrieval, grounded answers
│   ├── study_tools.py        # Summaries, key points, explanations, flashcards, quizzes
│   └── notes.py              # Notes service (validation)
├── ui/                       # Streamlit UI components
│   ├── sidebar.py            # Notebook navigation & management, AI settings
│   ├── sources.py            # Sources panel
│   ├── chat.py               # Chat panel
│   ├── studio.py             # Studio panel (summary, flashcards, quiz, notes)
│   ├── state.py              # Cached DB / Gemini client, session helpers
│   └── styles.py             # Custom CSS
├── tests/                    # pytest suite (offline, uses a fake Gemini client)
├── .streamlit/
│   ├── config.toml           # Theme (light + dark) & upload limit
│   └── secrets.toml.example  # Template for Streamlit secrets
├── data/                     # SQLite database is created here
├── requirements.txt
├── requirements-dev.txt
├── .env.example
└── .gitignore
```

### How the RAG pipeline works

1. **Extraction.** PyMuPDF reads PDFs page by page (keeping page numbers). python-docx reads paragraphs and tables. TXT files are decoded safely.
2. **Chunking.** Text is split into ~1,200-character chunks with 200 characters of overlap, breaking at paragraph or sentence boundaries.
3. **Embedding.** Each chunk is embedded with `gemini-embedding-001` (768 dimensions) and stored in SQLite.
4. **Retrieval.** Each question is embedded and compared with the stored chunks (cosine similarity with NumPy, a simple vector search). That score is blended with BM25 keyword scoring, and the top 6 chunks are used. If embeddings aren't available (for example, a quota error), keyword search still works.
5. **Grounded answer.** Gemini receives only the retrieved passages plus recent chat history. It is told to answer only from them, cite `[S#]`, and say clearly when the information isn't there.

## 🔑 Get a Gemini API key

1. Go to **https://aistudio.google.com/apikey** and sign in with a Google account.
2. Click **Create API key** and copy it. The free tier is enough for this app.

> 🔒 **Never commit your key.** `.env` and `.streamlit/secrets.toml` are already in `.gitignore`.

## 💻 Run locally

Requires **Python 3.10–3.13**.

```bash
# 1. Unzip the project and enter the folder
cd smartnotebook-ai

# 2. Create and activate a virtual environment
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Add your API key
#    Windows: copy .env.example .env
#    macOS/Linux:
cp .env.example .env
#    Then open .env and replace "your-gemini-api-key-here" with your key.

# 5. Start the app
streamlit run app.py
```

The app opens at **http://localhost:8501**.

You can use `.streamlit/secrets.toml` instead of `.env`: copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and add your key. You can also paste a key under **AI settings** in the sidebar. A pasted key is kept in memory for that browser session only.

### Optional settings

| Variable | Default | Purpose |
|---|---|---|
| `GEMINI_API_KEY` | — | **Required** for AI features (`GOOGLE_API_KEY` also works) |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Chat/study model. You can also switch models in the sidebar. |
| `SMARTNOTEBOOK_DB_PATH` | `data/smartnotebook.db` | Location of the SQLite database |

### Run the tests (optional)

```bash
pip install -r requirements-dev.txt
pytest -q
```

The 30 tests cover document processing, validation, the database, retrieval, study tools, notes, and full UI flows (via Streamlit's `AppTest`). They use a fake Gemini client, so no API key or internet is needed.

## 🐙 Upload to GitHub

1. Create a new **empty** repository at https://github.com/new (for example `smartnotebook-ai`). Don't add a README there.
2. In the project folder, run:

```bash
git init
git add .
git commit -m "Initial commit: SmartNotebook AI"
git branch -M main
git remote add origin https://github.com/<your-username>/smartnotebook-ai.git
git push -u origin main
```

3. Before pushing, run `git status` and confirm that **`.env` and `.streamlit/secrets.toml` are NOT listed**. The `.gitignore` excludes them.

*No command line?* On the new repo page, click **uploading an existing file** and drag the project files in. Don't upload `.env` or `secrets.toml`. Note that the web uploader may skip hidden folders such as `.streamlit`; that's fine, because the app runs without it.

## ☁️ Deploy on Streamlit Community Cloud

1. Go to **https://share.streamlit.io** and sign in with GitHub.
2. Click **Create app** → **Deploy a public app from GitHub**.
3. Choose your repository, branch `main`, and main file **`app.py`**.
4. Open **Advanced settings**:
   - **Python version:** 3.12 (recommended)
   - **Secrets:** paste the following:
     ```toml
     GEMINI_API_KEY = "your-real-gemini-api-key"
     # optional:
     # GEMINI_MODEL = "gemini-2.5-flash"
     ```
5. Click **Deploy**. The first build takes a few minutes.

You can change secrets later under **App → ⋮ → Settings → Secrets**. The app restarts automatically.

> ⚠️ **Storage note:** Community Cloud's file system is temporary. The SQLite database (notebooks, notes, uploads) is reset when the app restarts or redeploys. That's fine for demos and personal study. For permanent storage, point `SMARTNOTEBOOK_DB_PATH` at a persistent disk on your own host.
>
> 🔐 **Privacy note:** This MVP has no login, so everyone who opens a deployed app shares the same notebooks. If you need privacy, set the app to private in Community Cloud's sharing settings.

## 🛠 Troubleshooting

| Problem | Fix |
|---|---|
| "Gemini API key missing" | Add `GEMINI_API_KEY` to `.env` or secrets, then restart the app. |
| "API key was rejected" | Copy the key again from AI Studio. Check for extra spaces or quotes. |
| "Model … is not available" | Pick another model under **AI settings** (for example `gemini-2.5-flash-lite`). |
| "Rate limit or quota reached" | Free-tier limits are per minute. Wait a minute, or use a lighter model. |
| "No readable text was found" in a PDF | The PDF is scanned (image-only). Use a text-based PDF, or run OCR first. |
| Source shows "keyword search" | It was added while embeddings were unavailable. Remove it and upload it again with a working key to get semantic search. |
| Upload limit | 20 MB per file, 10 files per upload (see `core/config.py`). |

## 📄 License

MIT. Use and modify freely.
