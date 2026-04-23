# AI-First HCP Interaction CRM

Split-screen CRM module for logging Healthcare Professional interactions through an AI assistant. The form is read-only; all field extraction, edits, follow-ups, materials, and summaries are driven by a Groq-backed LangGraph agent.

## Stack

- Frontend: React, Redux Toolkit, Vite, Inter
- Backend: FastAPI, LangGraph, LangChain Groq
- LLM: Groq `gemma2-9b-it` by default
- Database: PostgreSQL via SQLAlchemy

## Run

1. Copy `.env.example` to `.env` and set `GROQ_API_KEY`.
2. Start PostgreSQL:

```bash
docker compose up -d postgres
```

3. Start the backend:

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

4. Start the frontend:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Agent Flow

`POST /chat` loads the current interaction state from PostgreSQL and sends the user message into a LangGraph flow:

`user input -> LLM reasoning node -> tool execution node -> state update -> database persistence -> frontend Redux update`

The LLM must call exactly one tool. Tool code only applies the structured arguments produced by the LLM; it does not parse user text.

