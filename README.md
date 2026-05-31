<div align="center">

# LearnTube

**Turn any YouTube video into a full study session — automatically.**

Transcript extraction → AI-generated flashcards, quizzes & summary → spaced repetition → semantic search.

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-async-009688?style=flat-square&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?style=flat-square&logo=react&logoColor=black)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL+pgvector-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![Ollama](https://img.shields.io/badge/Ollama-llama3.1:8b-black?style=flat-square)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=flat-square&logo=docker&logoColor=white)

</div>

---

## Overview

LearnTube takes a YouTube URL and runs a full AI pipeline in the background:

1. Extracts the video transcript (Turkish / English / any language fallback)
2. Runs **summary + flashcards + quiz generation in parallel** via `asyncio.gather`
3. Stores 768-dimensional text embeddings for semantic search
4. Schedules each flashcard for spaced-repetition review

Everything behind a Google OIDC login with short-lived JWTs and revocable HTTP-only refresh tokens.

---

## Architecture

```
                        ┌─────────────────────────────┐
                        │         React 19             │
                        │  React Router · Axios        │
                        │  AuthContext (JWT in memory) │
                        └──────────────┬──────────────┘
                                       │  REST + Bearer token
                        ┌──────────────▼──────────────┐
                        │         FastAPI              │
                        │                             │
                        │   /auth   /videos  /search  │
                        │                             │
                        │  asyncio.gather             │
                        │  ┌──────┬────────┬────────┐ │
                        │  │summ. │cards   │quiz    │ │
                        │  └──────┴────────┴────────┘ │
                        └──────────────┬──────────────┘
                                       │
                    ┌──────────────────▼──────────────────┐
                    │       PostgreSQL + pgvector          │
                    │                                     │
                    │  users · refresh_tokens             │
                    │  videos · flashcards · progress     │
                    │  quiz_questions · quiz_results      │
                    │  video_embeddings [Vector(768)]     │
                    └──────────────────┬──────────────────┘
                                       │
                        ┌──────────────▼──────────────┐
                        │  Ollama  (runs locally)      │
                        │  llama3.1:8b  — generation  │
                        │  nomic-embed-text — vectors  │
                        └─────────────────────────────┘
```

---

## Features

| | Feature | Detail |
|---|---|---|
| AI | Flashcard generation | Front/back cards with easy · medium · hard difficulty |
| AI | Quiz generation | 4-option MCQ, A/B/C/D answer format, validated by Pydantic |
| AI | Video summary | Per-chunk summaries merged into a final summary |
| AI | Semantic search | pgvector cosine distance across all saved videos |
| Study | Spaced repetition | SM2-like: streaks extend review intervals (3→7→14→30 days) |
| Auth | Google OIDC | Full OpenID Connect code flow, not just OAuth |
| Auth | Token security | 15-min JWT in memory · 7-day opaque token in HTTP-only cookie |

---

## Engineering Highlights

### Parallel AI processing

Summary, flashcard generation, quiz generation, and embedding creation all run concurrently. A single `asyncio.gather` call handles all four — the total processing time is bounded by the slowest task rather than their sum.

### `@staticmethod` service layer

`VideoService` contains every database helper as a static method — no instance, no `__init__`, no hidden state. The `AsyncSession` is passed in explicitly on every call, which makes each function independently testable and eliminates the need to manage object lifetime.

### `@dataclass(slots=True)` — no `__dict__`

Internal transfer objects (`TranscriptResult`, `AiResult`, `Flashcards`, `Quizquestion`) declare `__slots__`, so Python skips the per-instance `__dict__` entirely. The result is lighter memory usage and a hard `AttributeError` instead of a silent bug if an attribute is mistyped.

### Pydantic validation on LLM output

The AI responses are parsed and validated before anything touches the database. `@field_validator` checks enforce allowed difficulty values, exactly 4 options per question, and A/B/C/D answer format — so a hallucinated or malformed JSON response is rejected at the boundary rather than corrupting stored data.

### Google OpenID Connect (not just OAuth)

The `openid` scope is included in the authorization request, making Google a full identity provider. The backend calls `/oauth2/v3/userinfo` after the token exchange to extract the stable `sub` (Google user ID), email, name, and picture. Users are upserted by `google_id` so the same person is never duplicated.

### Token architecture

| Token | Storage | Lifetime | Notes |
|---|---|---|---|
| Access (JWT) | JS memory only | 15 min | Never in localStorage — XSS-safe |
| Refresh (opaque) | HTTP-only cookie | 7 days | Stored in DB with `is_revoked` flag |

Refresh tokens are never hard-deleted — revocation flips `is_revoked = True`, preserving an audit trail. CSRF is covered by the OIDC `state` parameter and `SameSite=Lax` on the cookie.

### pgvector semantic search

Transcript chunks are embedded at ingest time (768 dimensions, nomic-embed-text) and stored in a `Vector(768)` column. Search runs a cosine-distance query with a configurable threshold — no keyword index or full-text search required.

---

## Getting Started

### Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/)
- [Ollama](https://ollama.com/) running locally
- Python 3.11+, Node.js 18+
- Google Cloud project with an OAuth 2.0 Client ID

### Setup

```bash
git clone https://github.com/talha324860/learntube.git
cd learntube

# pull Ollama models
ollama pull llama3.1:8b
ollama pull nomic-embed-text

# start the database
docker compose up -d

# configure environment
cp .env.example .env      # fill in your values (see below)

# backend
pip install -r requirements.txt
cd backend
uvicorn app:app --reload --port 8000

# frontend (new terminal)
cd frontend
npm install
npm start
```

Open [http://localhost:3000](http://localhost:3000) and sign in with Google.

---

## Environment Variables

```env
# Database
DB_HOST=127.0.0.1
DB_PORT=5432
DB_NAME=learntube
DB_USER=postgres
DB_PASSWORD=

# Ollama
OLLAMA_MODEL=llama3.1:8b
OLLAMA_BASE_URL=http://localhost:11434

# JWT
JWT_SECRET=                          # any long random hex string
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7

# Google OAuth — create at console.cloud.google.com
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
GOOGLE_REDIRECT_URI=http://localhost:8000/auth/google/callback

# Groq (optional cloud LLM fallback)
GROQ_API_KEY=
```

**Google Cloud:** create an OAuth 2.0 Client ID, set the authorized redirect URI to `http://localhost:8000/auth/google/callback`, and add `http://localhost:3000` as an authorized JavaScript origin.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React 19, React Router 7, Axios |
| Backend | FastAPI, SQLAlchemy 2 (AsyncSession) |
| Database | PostgreSQL 15 + pgvector |
| AI / LLM | Ollama (`llama3.1:8b`) + Groq (fallback) |
| Embeddings | `nomic-embed-text` — 768 dimensions |
| Auth | Google OIDC + JWT (HS256) |
| Container | Docker Compose |

---

## License

MIT
