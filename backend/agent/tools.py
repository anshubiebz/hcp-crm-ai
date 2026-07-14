"""
The five LangGraph tools available to the HCP interaction agent.

Each tool is a plain Python function operating on (state, db_session) so it can
be wired into LangGraph nodes and also unit-tested / called directly from the
FastAPI routers if needed. Two of them (log_interaction, edit_interaction) are
required by the task brief; the other three round out a realistic field-rep
sales workflow.
"""
import datetime as dt
import dateparser
from sqlalchemy.orm import Session

import crud
from groq_client import extract_structured_interaction, generate_talking_points


# ---------------------------------------------------------------------------
# Tool 1: log_interaction
# ---------------------------------------------------------------------------
def log_interaction_tool(db: Session, hcp_id: int, raw_text: str) -> dict:
    """
    Captures a new HCP interaction from free text (chat) or a structured form.
    Uses the LLM to:
      - classify interaction type
      - extract entities: products discussed, samples, materials
      - gauge HCP sentiment/receptiveness
      - propose next steps
      - write a short professional summary (ai_summary)
    Then persists the structured record to the DB.
    """
    hcp = crud.get_hcp(db, hcp_id)
    hcp_name = hcp.name if hcp else "the HCP"

    extracted = extract_structured_interaction(raw_text, hcp_name=hcp_name)

    interaction = crud.create_interaction(
        db,
        {
            "hcp_id": hcp_id,
            "interaction_type": extracted.get("interaction_type", "Visit"),
            "products_discussed": extracted.get("products_discussed", ""),
            "topics": extracted.get("topics", ""),
            "sentiment": extracted.get("sentiment", "Neutral"),
            "samples_distributed": extracted.get("samples_distributed", ""),
            "materials_shared": extracted.get("materials_shared", ""),
            "next_steps": extracted.get("next_steps", ""),
            "raw_notes": raw_text,
            "ai_summary": extracted.get("ai_summary", ""),
            "source": "chat",
        },
    )

    reply = (
        f"Logged a {interaction.interaction_type.lower()} with {hcp_name}. "
        f"Summary: {interaction.ai_summary}"
    )
    return {"reply": reply, "interaction": interaction}


# ---------------------------------------------------------------------------
# Tool 2: edit_interaction
# ---------------------------------------------------------------------------
def edit_interaction_tool(db: Session, interaction_id: int, raw_text: str) -> dict:
    """
    Modifies a previously logged interaction. Re-runs the same LLM extraction
    on the correction text so the rep can just say what changed in natural
    language (e.g. "actually change the sentiment to positive and add that
    they want a 1:1 lunch meeting next month"), and only the fields the model
    is confident about get overwritten.
    """
    interaction = crud.get_interaction(db, interaction_id)
    if not interaction:
        return {"reply": f"I couldn't find interaction #{interaction_id} to edit.", "interaction": None}

    hcp = crud.get_hcp(db, interaction.hcp_id)
    hcp_name = hcp.name if hcp else "the HCP"

    extracted = extract_structured_interaction(raw_text, hcp_name=hcp_name)
    # Only apply fields that look meaningfully filled in (non-empty)
    update_data = {k: v for k, v in extracted.items() if v not in (None, "", []) and k != "interaction_type"}

    updated = crud.update_interaction(db, interaction_id, update_data)
    reply = f"Updated interaction #{interaction_id} for {hcp_name}. Changes applied: {list(update_data.keys())}"
    return {"reply": reply, "interaction": updated}


# ---------------------------------------------------------------------------
# Tool 3: get_hcp_history
# ---------------------------------------------------------------------------
def get_hcp_history_tool(db: Session, hcp_id: int, limit: int = 5) -> dict:
    """Retrieves recent interaction history for an HCP, e.g. 'What did we last discuss with Dr. Rao?'"""
    hcp = crud.get_hcp(db, hcp_id)
    if not hcp:
        return {"reply": f"I couldn't find an HCP with id {hcp_id}.", "interaction": None}

    interactions = crud.get_interactions_for_hcp(db, hcp_id, limit=limit)
    if not interactions:
        return {"reply": f"No interactions logged yet with {hcp.name}.", "interaction": None}

    lines = [
        f"- {i.interaction_date.strftime('%Y-%m-%d')} ({i.interaction_type}): "
        f"{i.ai_summary or i.topics or 'no summary'}"
        for i in interactions
    ]
    reply = f"Recent history with {hcp.name}:\n" + "\n".join(lines)
    return {"reply": reply, "interaction": interactions[0]}


# ---------------------------------------------------------------------------
# Tool 4: schedule_followup
# ---------------------------------------------------------------------------
def schedule_followup_tool(db: Session, interaction_id: int, task_text: str, when_text: str = "in 2 weeks") -> dict:
    """
    Creates a follow-up task tied to an interaction. Parses natural-language
    dates ("next Monday", "in 2 weeks") into an actual due_date.
    """
    interaction = crud.get_interaction(db, interaction_id)
    if not interaction:
        return {"reply": f"I couldn't find interaction #{interaction_id} to attach a follow-up to.", "interaction": None}

    due_date = dateparser.parse(when_text) or (dt.datetime.utcnow() + dt.timedelta(days=14))
    followup = crud.create_followup(db, interaction_id, due_date, task_text)

    reply = f"Follow-up scheduled for {due_date.strftime('%Y-%m-%d')}: {task_text}"
    return {"reply": reply, "interaction": interaction, "followup": followup}


# ---------------------------------------------------------------------------
# Tool 5: suggest_talking_points
# ---------------------------------------------------------------------------
def suggest_talking_points_tool(db: Session, hcp_id: int) -> dict:
    """
    Uses the LLM plus the HCP's interaction history to generate suggested
    talking points for the rep's next visit — turns raw CRM history into a
    proactive sales prep briefing.
    """
    hcp = crud.get_hcp(db, hcp_id)
    if not hcp:
        return {"reply": f"I couldn't find an HCP with id {hcp_id}.", "interaction": None}

    interactions = crud.get_interactions_for_hcp(db, hcp_id, limit=5)
    if not interactions:
        history_summary = "No prior interactions on record."
    else:
        history_summary = "\n".join(
            f"{i.interaction_date.strftime('%Y-%m-%d')}: {i.ai_summary or i.topics}" for i in interactions
        )

    points = generate_talking_points(hcp.name, hcp.specialty, history_summary)
    reply = f"Suggested talking points for your next visit with {hcp.name}:\n{points}"
    return {"reply": reply, "interaction": None}
