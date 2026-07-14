# AI-First HCP CRM — Log Interaction Screen

An AI-first Customer Relationship Management module for pharmaceutical field
representatives, built around a **Log Interaction Screen** that supports two
ways of capturing an HCP (Healthcare Professional) interaction:

1. **Structured Form** — traditional dropdowns/fields, optionally AI-assisted.
2. **Conversational Agent** — a chat interface backed by a **LangGraph** agent
   that understands free-text descriptions of a visit/call/email and turns
   them into structured CRM records.

Built as a technical assignment. Stack: **React + Redux** (frontend),
**FastAPI** (backend), **LangGraph** (agent orchestration), **Groq**
(`gemma2-9b-it`, with `llama-3.3-70b-versatile` as a fallback) for the LLM,
and **SQLAlchemy** over SQLite/Postgres/MySQL for storage.

---

## 1. Why an AI-first CRM, and the role of the LangGraph agent

A field rep's real bottleneck isn't *deciding what happened* on a visit — it's
the **data-entry tax** of turning a 5-minute conversation with a doctor into
seven dropdown fields, again and again, for every HCP, every day. That tax is
exactly what pushes CRM adoption down and data quality with it.

The LangGraph agent sits between the rep and the CRM database as an
**interaction manager**: it takes unstructured input (typed or, in a full
production build, transcribed speech) and is responsible for:

- **Understanding intent** — is the rep logging something new, correcting
  something old, asking a question, or asking for help preparing for a visit?
- **Extracting structured entities** from free text — products discussed,
  samples given, materials shared, sentiment, next steps — using the LLM.
- **Calling the right tool** for that intent and executing it against the DB.
- **Maintaining short conversational memory** per session, so a rep can say
  "log a visit with Dr. Rao" and then, two messages later, "actually change
  the sentiment to positive" without re-stating which interaction they mean.
- **Keeping the human in the loop** — every AI-extracted record is still
  visible and editable in the structured form, so the rep stays the source of
  truth, not the model.

In short: the LangGraph agent is the **routing + extraction brain** that lets
the "chat" and "form" entry points converge on the same structured schema,
so downstream CRM analytics (call frequency, sentiment trends, product
share-of-voice per HCP) work the same regardless of how the data was entered.

### Why LangGraph specifically
LangGraph models this as an explicit, inspectable **state graph** rather than
a single black-box prompt: `classify_intent → (tool node) → END`. Each tool
node is a discrete, testable unit with its own DB access and (where needed)
its own LLM call. This makes the five tools independently demoable, keeps
the routing decision auditable (you can log exactly which node fired), and
leaves room to grow the graph — e.g. adding a human-approval node before a
write, or a compliance-check node — without restructuring the whole agent.

---

## 2. The five LangGraph tools

All five live in [`backend/agent/tools.py`](backend/agent/tools.py) and are
wired into the graph in [`backend/agent/graph.py`](backend/agent/graph.py).
The agent's `classify_intent` node (an LLM call) picks which one to invoke
based on the rep's message; each tool is also independently callable from the
REST API so the structured form can reuse the same logic.

### Tool 1 — `log_interaction` *(required)*
**Purpose:** Captures a brand-new HCP interaction from free text.
**How it works:**
1. Rep's raw notes (chat message or the form's optional "quick notes" field)
   are sent to Groq (`gemma2-9b-it`) with a prompt instructing it to return
   strict JSON.
2. The LLM performs **entity extraction** (products discussed, samples,
   materials), **classification** (interaction type, HCP sentiment), and
   **summarization** (a 2–3 sentence `ai_summary`).
3. The tool writes a new `Interaction` row (linked to the selected HCP) with
   both the raw text and the structured/extracted fields, tagged with
   `source="chat"` or `"form"`.
4. Returns a natural-language confirmation the agent can speak back to the
   rep, plus the created record for the UI to render immediately.

### Tool 2 — `edit_interaction` *(required)*
**Purpose:** Lets the rep correct a previously logged interaction using
natural language, without hunting through a form.
**How it works:**
1. Takes the `interaction_id` of the most recently discussed record in the
   session (tracked in agent state) or one the rep names explicitly.
2. Re-runs the same LLM extraction function on the *correction* text (e.g.
   "actually she wants samples of CardioX XR too, and mark it positive").
3. Only the fields the model confidently populated are merged into the
   existing row (`update_interaction` in `crud.py`) — untouched fields are
   left as-is, so a partial correction doesn't wipe unrelated data.
4. Also exposed as `PUT /api/interactions/{id}` for direct structured edits
   from the form UI.

### Tool 3 — `get_hcp_history`
**Purpose:** Answers "what have we discussed with Dr. X before?" so a rep can
quickly recall context before or during a visit.
**How it works:** Queries the most recent N interactions for the given HCP
(ordered by date), formats each as a one-line summary using its stored
`ai_summary`, and returns the digest.

### Tool 4 — `schedule_followup`
**Purpose:** Turns a next-step mentioned in conversation into an actual
tracked task, e.g. "remind me to send the trial data in 2 weeks."
**How it works:** Uses `dateparser` to resolve natural-language dates
("next Monday", "in 2 weeks") into a real `due_date`, then creates a
`FollowUp` row linked to the current interaction — the seed of a task/
reminder system a real CRM would surface on the rep's dashboard.

### Tool 5 — `suggest_talking_points`
**Purpose:** Proactive sales-prep — turns historical CRM data into forward-
looking guidance instead of just archiving the past.
**How it works:** Pulls the HCP's last 5 interaction summaries, feeds them to
Groq with a prompt asking for 3–5 concise, compliant talking points for the
*next* visit, and returns them. This is the clearest example of the CRM
being "AI-first" rather than "AI-bolted-on": the data the rep logs earlier
directly powers what the agent recommends later.

*(A sixth implicit path, `general_chat`, handles greetings/off-topic
messages so the agent degrades gracefully instead of forcing every message
into one of the five tools.)*

---

## 3. Project structure

```
hcp-crm-ai/
├── backend/
│   ├── main.py              # FastAPI app, CORS, router registration
│   ├── database.py          # SQLAlchemy engine/session (SQLite/Postgres/MySQL)
│   ├── models.py            # HCP, Interaction, FollowUp, ChatSession tables
│   ├── schemas.py           # Pydantic request/response models
│   ├── crud.py               # DB access helpers
│   ├── groq_client.py       # Groq SDK wrapper: extraction + talking points
│   ├── seed.py               # Seeds 3 demo HCPs
│   ├── agent/
│   │   ├── state.py         # LangGraph AgentState (TypedDict)
│   │   ├── tools.py         # The 5 tools (business logic + DB writes)
│   │   └── graph.py         # StateGraph: classify_intent -> tool node -> END
│   └── routers/
│       ├── hcps.py          # HCP CRUD
│       ├── interactions.py  # Structured form path (reuses tools 1,2,4,5)
│       └── chat.py          # Drives the LangGraph agent for the chat UI
└── frontend/
    ├── src/
    │   ├── App.js
    │   ├── store/            # Redux slices: hcps, interactions, chat
    │   ├── api/api.js        # Axios client
    │   └── components/
    │       ├── LogInteractionScreen.jsx   # form/chat toggle
    │       ├── StructuredForm.jsx
    │       ├── ChatInterface.jsx
    │       ├── HCPSelector.jsx
    │       └── InteractionHistory.jsx
    └── public/index.html     # loads Google Inter font
```

---

## 4. Setup & run

### Prerequisites
- Python 3.10+
- Node.js 18+
- A free Groq API key: https://console.groq.com/keys

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env            # then paste your GROQ_API_KEY into .env

# Optional: switch DATABASE_URL in .env to Postgres/MySQL. Defaults to SQLite.

uvicorn main:app --reload       # http://localhost:8000

# In a second terminal, seed a few demo HCPs:
python seed.py
```

API docs (Swagger UI) are auto-available at `http://localhost:8000/docs`.

### Frontend

```bash
cd frontend
npm install
cp .env.example .env            # defaults to http://localhost:8000, edit if needed
npm start                       # http://localhost:3000
```

### Using it
1. Pick an HCP from the dropdown at the top.
2. **Structured Form tab:** fill fields directly, or tick "Let AI auto-fill
   fields from free-text notes" and just describe the visit — the same
   `log_interaction` tool used by chat extracts the fields for you.
3. **Chat with Agent tab:** type things like:
   - *"Met Dr. Rao today, discussed CardioX 10mg, she was positive and wants samples next time"* → `log_interaction`
   - *"Actually change the sentiment to neutral"* → `edit_interaction`
   - *"What's Dr. Rao's history?"* → `get_hcp_history`
   - *"Remind me to follow up in 2 weeks with the trial data"* → `schedule_followup`
   - *"Suggest talking points for my next visit with Dr. Rao"* → `suggest_talking_points`
4. Logged interactions appear immediately in the **Interaction History** card
   below, regardless of which tab created them.

---

## 5. Pushing to GitHub

```bash
cd hcp-crm-ai
git init
git add .
git commit -m "AI-first HCP CRM: Log Interaction screen (LangGraph + Groq + React/Redux)"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```

`.env` files are already git-ignored — double check your Groq key isn't
committed before pushing.

## 6. Notes on the tech choices

- **Why an intent-classification node instead of native LLM tool-calling?**
  `gemma2-9b-it` on Groq is fast and cheap but not reliable at native
  function-calling. Routing through an explicit LangGraph `classify_intent`
  node keeps tool selection reliable and easy to demo/debug, while still
  requiring an LLM judgment call every turn. `llama-3.3-70b-versatile` is
  wired in as an automatic fallback in `groq_client.py` if the primary model
  errors (e.g. rate limits), and could be swapped in for the classification
  step itself if higher accuracy is needed.
- **Why keep raw notes + structured fields together?** So the AI extraction
  is always auditable — a rep (or compliance reviewer) can see exactly what
  was typed versus what the model inferred.
- **Database:** SQLAlchemy models work unchanged across SQLite (default, zero
  setup), Postgres, and MySQL — just change `DATABASE_URL`.

---

## 7. What this demo does not cover (out of scope for this assignment)
- Authentication/authorization and multi-tenant rep accounts.
- Speech-to-text for voice logging (chat currently accepts typed text).
- A full task/reminder dashboard UI for `FollowUp` records (stored via the
  API, not yet surfaced as its own screen).
- Production-grade compliance guardrails on LLM output (e.g. off-label
  content filtering) — flagged conceptually in the talking-points prompt but
  not enforced by a separate validation layer.
