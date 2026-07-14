# AI-First CRM — HCP Module: Log Interaction Screen

A conceptual/technical prototype of the "Log Interaction" screen for a life-sciences
CRM, built for field representatives who log their interactions with Healthcare
Professionals (HCPs). The screen supports two ways of logging an interaction:

1. **Structured Form** — a traditional form with explicit fields.
2. **Chat with AI** — a conversational interface backed by a **LangGraph** agent
   running on **Groq** (`llama-3.3-70b-versatile`), which extracts structured data
   from the rep's free-text description and calls tools to log/edit/search/schedule.

> **Note on model choice:** the assignment spec calls for Groq's `gemma2-9b-it`.
> By the time this was built, Groq had fully decommissioned and removed all Gemma
> models from its platform (confirmed against the live Groq models docs) — the app
> defaults to `llama-3.3-70b-versatile` instead, which the spec explicitly allows
> as an alternative and which reliably supports tool calling. The model is a single
> env var (`GROQ_MODEL`) — swap it back if Gemma support ever returns.

Both paths write to the same database through the same service layer, so data stays
consistent regardless of how it was entered.

## Tech stack

| Layer      | Choice                                             |
|------------|-----------------------------------------------------|
| Frontend   | React (Vite) + Redux Toolkit                        |
| Backend    | Python + FastAPI                                     |
| AI agent   | LangGraph (ReAct-style tool-calling loop)            |
| LLM        | Groq — `llama-3.3-70b-versatile` (default; `gemma2-9b-it` was specified but has since been decommissioned by Groq) |
| Database   | PostgreSQL (SQLAlchemy ORM)                          |
| Font       | Google Inter                                         |

## Architecture

```
frontend (React/Redux) ──HTTP──▶ backend (FastAPI)
                                     │
                    ┌────────────────┼─────────────────┐
                    ▼                ▼                  ▼
            /hcps, /interactions   /chat            services.py
            (structured CRUD)   (LangGraph agent)   (shared business logic)
                                     │                    │
                                     ▼                    ▼
                              5 LangGraph tools ──────▶ PostgreSQL
                              (call the same
                               services.py functions)
```

The structured form calls `POST /interactions` / `PUT /interactions/{id}` directly.
The chat interface calls `POST /chat`, which runs a LangGraph agent; the agent's
tools call the *exact same* `app/services.py` functions used by the REST endpoints.
This means the AI never has a "special path" into the database — it uses the same
business logic as the form, just driven by natural language instead of form fields.

## The LangGraph agent

The agent (`backend/app/agent/graph.py`) is a small `StateGraph` with two nodes:
`agent` (Groq LLM bound to 5 tools) and `tools` (a `ToolNode` executor), looping
until the LLM stops requesting tool calls (standard ReAct pattern). Conversation
history is kept per `thread_id` (in-memory for this assignment — see Limitations).

Its role: translate a rep's free-text messages ("Just saw Dr. Chen, she liked the new
data, dropped 2 samples") into the right sequence of tool calls — resolving the HCP,
extracting structured interaction data, persisting it, and answering follow-up
requests like edits or follow-up scheduling — while staying compliance-aware (e.g.
never recommending an excessive sample drop).

### The 5 tools (`backend/app/agent/tools.py`)

1. **`log_interaction`** *(required)* — Takes a resolved `hcp_id` and the rep's raw
   free-text notes. Calls the Groq LLM (`app/llm.py::extract_interaction_fields`) with
   a structured-extraction prompt to pull out `channel`, `topics_discussed`,
   `products_discussed`, `samples_dropped`, `materials_shared`, `sentiment`, and a
   short `summary`, then writes an `interactions` row. Returns the new
   `interaction_id` so later turns can reference it.
2. **`edit_interaction`** *(required)* — Takes an `interaction_id` plus only the
   fields that changed (e.g. "actually the sentiment was neutral, not positive").
   Applies a partial update via `services.update_interaction` and returns the new
   state of the record.
3. **`search_hcp`** — Fuzzy-matches an HCP by name/specialty/institution so the agent
   can resolve "Dr. Chen" to a real `hcp_id` before logging or looking anything up.
4. **`get_hcp_interaction_history`** — Returns recent past interactions for an HCP so
   the agent can answer "what did we discuss last time" and avoid recommending
   duplicate sample drops.
5. **`schedule_followup`** — Sets a `follow_up_date` on an interaction and asks the
   LLM for a compliance-aware suggested next-best-action, taking recent interaction
   history into account (e.g. won't suggest another sample drop if one was already
   given recently).

The chat panel in the UI renders a visible trace of every tool call (name, args,
result) so it's easy to see the agent working during a demo.

## Running it

### 1. Get a Groq API key

Create a free key at https://console.groq.com/keys.

### 2. Configure environment

```bash
cp .env.example .env
# then edit .env and set GROQ_API_KEY=...
```

### 3. Start everything with Docker Compose

```bash
docker-compose up --build
```

- Frontend: http://localhost:5173
- Backend API docs: http://localhost:8000/docs

The backend creates tables and seeds 6 sample HCPs automatically on first startup.

### Running without Docker (optional)

**Backend:**
```bash
cd backend
python -m venv .venv && . .venv/Scripts/activate   # or source .venv/bin/activate
pip install -r requirements.txt
# requires a local/reachable Postgres; set DATABASE_URL and GROQ_API_KEY in your env
uvicorn app.main:app --reload
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

## Project structure

```
backend/
  app/
    agent/
      graph.py        LangGraph StateGraph (agent + tools nodes)
      tools.py         The 5 tools, each wrapping services.py
    routers/
      hcps.py          GET /hcps, GET /hcps/{id}
      interactions.py  CRUD for interactions (structured form path)
      chat.py           POST /chat (drives the LangGraph agent)
    services.py        Shared business logic used by both routers and tools
    llm.py              Direct Groq calls for extraction + next-best-action
    models.py, schemas.py, db.py, seed.py, config.py
frontend/
  src/
    pages/LogInteractionScreen.jsx   Top-level screen, form/chat toggle
    components/
      HcpSelector.jsx
      InteractionForm.jsx            Structured form
      ChatPanel.jsx                  Chat UI + tool-call trace
      InteractionHistory.jsx         Past interactions, inline edit
    store/                            Redux Toolkit slices (hcps, interactions, chat)
    api/client.js                     Thin fetch wrapper
```

## Known limitations (assignment scope)

- No authentication — a single hardcoded rep name (`DEFAULT_REP_NAME`) is used.
- Chat conversation history is kept in an in-memory dict keyed by `thread_id`; it
  resets if the backend restarts. A production build would use LangGraph's
  persistent checkpointers (e.g. Postgres-backed) instead.
- No migrations tool (Alembic) — tables are created via `Base.metadata.create_all`
  on startup, which is fine for a prototype but not for evolving a production schema.
