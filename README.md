# Study Buddy — Backend API

FastAPI-powered backend for the **Study Buddy** homework assistant app — an AI tutoring platform designed for Indian school students (Classes 1–12).

## What It Does

Provides a REST API for:
- JWT-based authentication (student & parent roles)
- Homework management with photo uploads
- AI-powered homework analysis using computer vision
- Bilingual AI tutoring chat (English + Hindi)
- Study statistics and achievement badges
- RAG (Retrieval-Augmented Generation) for cost-optimised AI responses
- Multi-LLM provider support with runtime switching

## Tech Stack

| Layer | Technology |
|---|---|
| Framework | FastAPI 0.115 |
| ORM | SQLAlchemy 2.0 |
| Database | MySQL (via PyMySQL) |
| Auth | JWT (python-jose) + bcrypt |
| AI — LLM | Google Gemini / OpenAI GPT-4o-mini / Anthropic Claude |
| AI — Vision | Gemini Vision / GPT-4V / Claude Vision |
| Vector Store | ChromaDB 0.4 (RAG knowledge base) |
| Server | Uvicorn |
| Migrations | Alembic |
| Containerisation | Docker |

## Project Structure

```
study-buddy-backend/
├── app/
│   ├── main.py              # FastAPI app, router registration, CORS
│   ├── core/
│   │   ├── config.py        # Pydantic settings (reads .env)
│   │   ├── database.py      # SQLAlchemy engine & session
│   │   └── security.py      # JWT create/decode, bcrypt hash/verify
│   ├── models/              # SQLAlchemy ORM models
│   │   ├── user.py          # User (student / parent roles)
│   │   ├── homework.py      # Homework with photo storage
│   │   ├── note.py          # Study notes
│   │   ├── flashcard.py     # Flashcard Q&A pairs
│   │   ├── quiz.py          # Quiz, QuizQuestion, QuizAttempt
│   │   ├── badge.py         # Badge & StudentBadge
│   │   └── chat.py          # ChatMessage & HomeworkAnalysis
│   ├── schemas/             # Pydantic request/response schemas
│   │   ├── user.py
│   │   ├── homework.py
│   │   └── chat.py
│   ├── routers/             # API route handlers
│   │   ├── auth.py          # POST /auth/login, /auth/register, GET /auth/me
│   │   ├── homework.py      # CRUD /homework + photo upload/delete
│   │   ├── chat.py          # AI chat & homework photo analysis
│   │   ├── stats.py         # GET /stats, /stats/badges
│   │   └── admin.py         # LLM provider management
│   └── services/
│       ├── ai_service.py    # analyze_homework_photos, chat_with_tutor
│       ├── llm_provider.py  # Unified Gemini/OpenAI/Claude abstraction
│       └── rag_service.py   # ChromaDB vector search & indexing
├── tests/                   # Pytest test suite (105 tests, SQLite in-memory)
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_homework.py
│   ├── test_chat.py
│   ├── test_stats.py
│   ├── test_missing_endpoints.py
│   ├── test_admin.py
│   └── test_health.py
├── init_db.py               # Seed script — demo users, homework, badges
├── seed_rag.py              # Populate ChromaDB with NCERT content
├── Dockerfile
└── requirements.txt
```

## API Endpoints

### Authentication
| Method | Path | Description |
|---|---|---|
| POST | `/auth/register` | Register new user (student or parent) |
| POST | `/auth/login` | Login — returns JWT token |
| GET | `/auth/me` | Get current user profile |

### Homework
| Method | Path | Description |
|---|---|---|
| GET | `/homework` | List homework (filter by `?status=`) |
| GET | `/homework/{id}` | Get single homework item |
| POST | `/homework` | Create homework (multipart — supports photo upload) |
| PUT | `/homework/{id}` | Update homework (status, title, priority, etc.) |
| DELETE | `/homework/{id}` | Delete homework + associated photos |
| POST | `/homework/{id}/photos` | Upload additional photos |
| DELETE | `/homework/{id}/photos/{filename}` | Remove a specific photo |

### AI Chat & Analysis
| Method | Path | Description |
|---|---|---|
| POST | `/api/homework/{id}/analyze` | Analyse homework photos with AI vision |
| POST | `/api/homework/{id}/chat` | Send message to AI tutor |
| GET | `/api/homework/{id}/chat` | Fetch chat history |
| GET | `/api/homework/{id}/analysis` | Fetch saved analysis result |

### Statistics
| Method | Path | Description |
|---|---|---|
| GET | `/stats` | Study stats (completion rate, streak, subject breakdown) |
| GET | `/stats/badges` | Earned achievement badges |

### Admin
| Method | Path | Description |
|---|---|---|
| GET | `/admin/llm/providers` | List available LLM providers |
| POST | `/admin/llm/switch` | Switch active LLM provider at runtime |
| GET | `/admin/llm/status` | Detailed provider status + model config |

Interactive docs at `http://localhost:8000/docs`

## Setup

### Prerequisites
- Python 3.10+
- MySQL running (or Docker)

### 1. Clone and install dependencies

```bash
cd study-buddy-backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Start MySQL

```bash
docker run -d \
  --name studybuddy-mysql \
  -e MYSQL_ROOT_PASSWORD=root \
  -e MYSQL_DATABASE=studybuddy \
  -e MYSQL_USER=studybuddy \
  -e MYSQL_PASSWORD=studybuddy123 \
  -p 3307:3306 \
  mysql:8
```

### 3. Configure environment

```bash
cp .env.example .env
# Edit .env with your API keys
```

`.env` variables:

```env
DATABASE_URL=mysql+pymysql://studybuddy:studybuddy123@localhost:3307/studybuddy
SECRET_KEY=your-secret-key-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=10080

# Choose one: gemini | openai | claude
LLM_PROVIDER=openai

# Embedding for RAG: openai | gemini | sentence-transformers
EMBEDDING_PROVIDER=openai

GEMINI_API_KEY=
GEMINI_MODEL=gemini-2.5-flash

OPENAI_API_KEY=
OPENAI_MODEL=gpt-4o-mini

ANTHROPIC_API_KEY=
CLAUDE_MODEL=claude-3-5-haiku-20241022
```

### 4. Seed the database

```bash
python init_db.py
```

Creates demo accounts:
- Student: `john` / `student123`
- Parent: `parent1` / `parent123`

### 5. Start the server

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 6. (Optional) Seed RAG knowledge base

```bash
python seed_rag.py
```

Populates ChromaDB with NCERT concepts for cost-optimised AI responses.

## Running Tests

```bash
# From the backend directory
PYTHONPATH=. python -m pytest tests/ -v
```

Tests use SQLite in-memory — no MySQL required.

```
105 tests | auth · homework · chat · stats · missing endpoints · admin · health
```

## Docker

```bash
docker build -t study-buddy-backend .
docker run -p 8000:8000 --env-file .env study-buddy-backend
```

## Key Design Decisions

**Multi-LLM abstraction** — `LLMProvider` in `services/llm_provider.py` wraps Gemini, OpenAI, and Claude behind a single interface. Switch providers at runtime via `POST /admin/llm/switch` without restarting.

**RAG for cost reduction** — Before every AI chat response, ChromaDB is searched for relevant NCERT content and past Q&A pairs. If a good match is found, it's injected into the prompt, reducing token usage.

**Bilingual support** — All AI tutor responses support English and Hindi based on `language` field in chat requests.

**Photo analysis** — Homework photos are analysed using vision models to extract text, detect subject/language, and identify questions. Results are cached in `homework_analysis` table.

## Environment Variables Reference

| Variable | Required | Default | Description |
|---|---|---|---|
| `DATABASE_URL` | Yes | — | SQLAlchemy connection string |
| `SECRET_KEY` | Yes | — | JWT signing key |
| `LLM_PROVIDER` | No | `gemini` | Active AI provider |
| `EMBEDDING_PROVIDER` | No | `openai` | Embedding model for RAG |
| `GEMINI_API_KEY` | If using Gemini | — | Google AI Studio key |
| `OPENAI_API_KEY` | If using OpenAI | — | OpenAI platform key |
| `ANTHROPIC_API_KEY` | If using Claude | — | Anthropic console key |
