import json
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

import crud
import schemas
from database import get_db, DATABASE_URL
from agent.graph import agent_graph

router = APIRouter(prefix="/api/chat", tags=["chat"])


def _to_plain_message(m) -> dict:
    """
    LangGraph's `add_messages` reducer silently upgrades plain {"role","content"}
    dicts into LangChain BaseMessage objects (HumanMessage/AIMessage) once they
    pass through the graph. Those aren't JSON-serializable, so we normalize
    everything back to plain dicts before persisting or returning them.
    """
    if isinstance(m, dict):
        return {"role": m.get("role", "assistant"), "content": m.get("content", "")}
    role_map = {"human": "user", "ai": "assistant", "system": "system"}
    return {"role": role_map.get(getattr(m, "type", "assistant"), "assistant"), "content": m.content}


@router.post("/", response_model=schemas.ChatResponse)
def chat(payload: schemas.ChatRequest, db: Session = Depends(get_db)):
    session = crud.get_or_create_chat_session(db, payload.session_id)
    history = json.loads(session.messages_json or "[]")

    history.append({"role": "user", "content": payload.message})

    initial_state = {
        "messages": history,
        "session_id": payload.session_id,
        "hcp_id": payload.hcp_id,
        "db_url": DATABASE_URL,
        "tool_calls_made": [],
        # carry the last interaction ID forward from previous turns so
        # "edit that" / "schedule a follow-up" work across separate messages
        "last_interaction_id": session.last_interaction_id,
    }

    final_state = agent_graph.invoke(initial_state)

    plain_messages = [_to_plain_message(m) for m in final_state["messages"]]

    new_last_id = final_state.get("last_interaction_id") or session.last_interaction_id
    crud.update_chat_session(db, payload.session_id, json.dumps(plain_messages), last_interaction_id=new_last_id)

    reply = plain_messages[-1]["content"]

    interaction_out = None
    last_id = final_state.get("last_interaction_id")
    if last_id:
        interaction = crud.get_interaction(db, last_id)
        if interaction:
            interaction_out = schemas.InteractionOut.model_validate(interaction)

    return schemas.ChatResponse(
        session_id=payload.session_id,
        reply=reply,
        tool_calls=final_state.get("tool_calls_made", []),
        interaction=interaction_out,
    )