# 🔍 Code Intelligence System

> **Automatically analyse source-code repositories and extract structured metadata — functions, classes, imports, instances, and more — with optional AI-powered semantic enrichment.**

---

## ✨ Features

| Feature | Description |
|---|---|
| **Multi-Source Analysis** | Analyse repos from **GitHub URLs** or **local directories** |
| **Language Parsers** | Built-in AST parsers for **Python**, **JavaScript**, **TypeScript** (`.py`, `.js`, `.jsx`, `.ts`, `.tsx`) |
| **Structured Metadata** | Extracts **functions**, **classes**, **imports**, **instances**, and **function calls** with line numbers |
| **LLM Enrichment** | Optional AI summaries & descriptions via **Google Gemini**, **OpenAI**, or **Ollama** (local) |
| **Interactive UI** | React dashboard with folder picker, sidebar navigation, and detailed file views |
| **REST API** | Clean FastAPI backend with browsable OpenAPI docs |
| **Persistent Storage** | SQLite database (upgradeable to PostgreSQL) stores all analysis results |

---

## 🏗️ Architecture

```
Code-analysis/
├── backend/                  # FastAPI (Python)
│   ├── app/
│   │   ├── api/              # Routes & Pydantic schemas
│   │   ├── db/               # SQLAlchemy models, CRUD, migrations
│   │   ├── llm/              # LLM adapters (Gemini, OpenAI, Ollama)
│   │   ├── parsers/          # AST parsers (Python, JS/TS)
│   │   ├── providers/        # Source providers (GitHub, Local)
│   │   ├── services/         # Orchestrator (ties everything together)
│   │   ├── config.py         # Centralised settings via pydantic-settings
│   │   └── main.py           # App entry point
│   ├── requirements.txt
│   └── .env.example
└── frontend/                 # React + Vite
    └── src/
        ├── components/
        │   ├── FileDetail.jsx    # Detailed file metadata view
        │   ├── FolderPicker.jsx  # Local directory browser
        │   └── Sidebar.jsx       # Analysis/file navigation
        ├── App.jsx
        └── App.css
```

---

## 🚀 Getting Started

### Prerequisites

- **Python 3.11+**
- **Node.js 18+** & npm

### 1. Clone the Repository

```bash
git clone https://github.com/<your-org>/Code-analysis.git
cd Code-analysis
```

### 2. Backend Setup

```bash
cd backend

# Create & activate a virtual environment
python -m venv venv
# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment variables
cp .env.example .env
# Edit .env and add your API keys (see Configuration below)
```

### 3. Frontend Setup

```bash
cd frontend
npm install
```

### 4. Run the Application

Start both servers (in separate terminals):

```bash
# Terminal 1 — Backend (http://localhost:8000)
cd backend
uvicorn app.main:app --reload

# Terminal 2 — Frontend (http://localhost:5173)
cd frontend
npm run dev
```

Open **http://localhost:5173** in your browser.

---

## ⚙️ Configuration

All configuration is managed through environment variables in `backend/.env`.

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `sqlite+aiosqlite:///./code_intel.db` | Database connection string |
| `GITHUB_TOKEN` | — | GitHub personal access token (raises rate limit to 5 000 req/hr) |
| `LLM_PROVIDER` | — | `"gemini"` · `"openai"` · `"ollama"` · *empty to disable* |
| `GEMINI_API_KEY` | — | API key from [AI Studio](https://aistudio.google.com/app/apikey) |
| `OPENAI_API_KEY` | — | API key from [OpenAI](https://platform.openai.com/api-keys) |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `OLLAMA_MODEL` | `mistral` | Model name for Ollama |
| `MAX_FILE_SIZE_KB` | `500` | Skip files larger than this |
| `SKIP_DIRS` | `.git, node_modules, __pycache__, …` | Directories to exclude from analysis |
| `SUPPORTED_EXTENSIONS` | `[".py"]` | File extensions to parse |

---

## 📡 API Reference

The backend exposes a REST API under `/api`. Full interactive docs are available at **http://localhost:8000/docs** (Swagger UI).

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/analyze` | Trigger a new analysis (accepts GitHub URL or local path) |
| `GET` | `/api/analyses` | List all previous analyses |
| `GET` | `/api/files?analysis_id=` | List files for an analysis |
| `GET` | `/api/files/{id}` | Full file detail (imports, functions, classes, etc.) |
| `GET` | `/api/files/{id}/functions` | Functions extracted from a file |
| `GET` | `/api/files/{id}/classes` | Classes extracted from a file |
| `GET` | `/api/browse?path=` | Browse local directories |

### Example — Analyse a GitHub Repo

```bash
curl -X POST http://localhost:8000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{"source": "https://github.com/user/repo", "use_llm": true, "llm_provider": "gemini"}'
```

---

## 🛠️ Tech Stack

### Backend

- **[FastAPI](https://fastapi.tiangolo.com/)** — async web framework
- **[SQLAlchemy 2.0](https://docs.sqlalchemy.org/)** — async ORM with aiosqlite
- **[Pydantic v2](https://docs.pydantic.dev/)** — data validation & settings
- **[httpx](https://www.python-httpx.org/)** — async HTTP client (GitHub API)
- **[google-generativeai](https://ai.google.dev/)** / **[openai](https://platform.openai.com/docs)** — LLM SDKs

### Frontend

- **[React 18](https://react.dev/)** — component-based UI
- **[Vite 6](https://vitejs.dev/)** — lightning-fast dev server & bundler

---

## 📊 Data Model

```mermaid
erDiagram
    Analysis ||--o{ File : contains
    File ||--o{ Import : has
    File ||--o{ Function : has
    File ||--o{ Class : has
    File ||--o{ Instance : has
    File ||--o{ FunctionCall : has

    Analysis {
        int id PK
        string source_type
        string source_url
        datetime created_at
    }
    File {
        int id PK
        string file_name
        string file_path
        string language
        text summary
        string architectural_role
    }
    Function {
        int id PK
        string name
        int line_number
        json arguments
        text description
        bool is_method
    }
    Class {
        int id PK
        string name
        int line_number
        json methods
    }
```

---

## 🤝 Contributing

1. **Fork** the repo
2. Create a feature branch — `git checkout -b feat/my-feature`
3. Commit your changes — `git commit -m "feat: add amazing feature"`
4. Push — `git push origin feat/my-feature`
5. Open a **Pull Request**

---

## 📄 License

This project is distributed under the **MIT License**. See `LICENSE` for details.
