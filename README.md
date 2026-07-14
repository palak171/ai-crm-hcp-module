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

| Layer        | Choice                                             |
|--------------|-----------------------------------------------------|
| Frontend     | React (Vite) + Redux Toolkit                        |
| Backend      | Python + FastAPI                                     |
| AI agents    | LangGraph — a Supervisor agent routing to 2 specialist agents |
| LLM          | Groq — `llama-3.3-70b-versatile` (default; `gemma2-9b-it` was specified but has since been decommissioned by Groq) |
| Database     | PostgreSQL (SQLAlchemy ORM)                          |
| Font         | Google Inter                                         |

## Architecture

```
frontend (React/Redux) ──HTTP──▶ backend (FastAPI)
                                     │
                    ┌────────────────┼─────────────────┐
                    ▼                ▼                  ▼
            /hcps, /interactions   /chat            services.py
            (structured CRUD)   (multi-agent graph) (shared business logic)
                                     │                    │
                                     ▼                    ▼
                              5 LangGraph tools ──────▶ PostgreSQL
                              (call the same
                               services.py functions)
```

The structured form calls `POST /interactions` / `PUT /interactions/{id}` directly.
The chat interface calls `POST /chat`, which runs the LangGraph multi-agent graph;
every tool call the agents make goes through the *exact same* `app/services.py`
functions used by the REST endpoints. This means the AI never has a "special path"
into the database — it uses the same business logic as the form, just driven by
natural language instead of form fields.

## The LangGraph multi-agent system

This is a genuine multi-agent system (`backend/app/agent/graph.py`), not one flat
tool-calling loop — three named agents, each with a distinct role, coordinated in a
supervisor/specialist pattern:

- **Supervisor Agent** — reads the conversation and the rep's latest message, and
  decides which specialist should act next (or that it's time to answer). It never
  calls a tool itself; its only job is routing and writing the final reply to the
  rep once the specialists have done their work.
- **HCP Retrieval Agent** — owns `search_hcp` and `get_hcp_interaction_history`.
  Resolves an HCP mentioned by name to a real record, and answers "what did we
  discuss last time" style questions. Read-only — it never writes data.
- **Interaction Action Agent** — owns `log_interaction`, `edit_interaction`, and
  `schedule_followup`. The only agent allowed to create or change a record.

Each specialist is its own self-contained ReAct loop (`langgraph.prebuilt.create_react_agent`,
LLM + its own tools), invoked as one step of the parent graph. The Supervisor runs
first, routes to a specialist, gets control back, and repeats until it decides
`FINISH` — at which point it writes the natural-language reply shown to the rep, using
the specialists' tool results as its source of facts. Conversation history is kept
per `thread_id` (in-memory for this assignment — see Limitations).

Example flow for *"Just met with Dr. Chen, discussed CardioMax, she was positive,
dropped 2 samples"*: Supervisor → HCP Retrieval Agent (`search_hcp` resolves "Dr.
Chen" to a real `hcp_id`) → back to Supervisor → Interaction Action Agent
(`log_interaction` extracts channel/products/sentiment via the LLM and saves the
record) → back to Supervisor → `FINISH` with a summary reply.

### The 5 tools (`backend/app/agent/tools.py`)

Owned by the **HCP Retrieval Agent**:

1. **`search_hcp`** — Fuzzy-matches an HCP by name/specialty/institution so the
   agent can resolve "Dr. Chen" to a real `hcp_id` before logging or looking
   anything up.
2. **`get_hcp_interaction_history`** — Returns recent past interactions for an HCP
   so the agent can answer "what did we discuss last time" and avoid recommending
   duplicate sample drops.

Owned by the **Interaction Action Agent**:

3. **`log_interaction`** *(required)* — Takes a resolved `hcp_id` and the rep's raw
   free-text notes. Calls the Groq LLM (`app/llm.py::extract_interaction_fields`) with
   a structured-extraction prompt to pull out `channel`, `topics_discussed`,
   `products_discussed`, `samples_dropped`, `materials_shared`, `sentiment`, and a
   short `summary`, then writes an `interactions` row. Returns the new
   `interaction_id` so later turns can reference it.
4. **`edit_interaction`** *(required)* — Takes an `interaction_id` plus only the
   fields that changed (e.g. "actually the sentiment was neutral, not positive").
   Applies a partial update via `services.update_interaction` and returns the new
   state of the record.
5. **`schedule_followup`** — Sets a `follow_up_date` on an interaction and asks the
   LLM for a compliance-aware suggested next-best-action, taking recent interaction
   history into account (e.g. won't suggest another sample drop if one was already
   given recently).

The chat panel in the UI renders a visible trace of every tool call (name, args,
result) so it's easy to see which agent did what during a demo.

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
      graph.py        Supervisor + 2 specialist agents (LangGraph StateGraph)
      tools.py         The 5 tools, grouped by which specialist owns them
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
