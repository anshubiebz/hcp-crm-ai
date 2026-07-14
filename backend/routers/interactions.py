from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

import crud
import schemas
from database import get_db
from agent.tools import (
    log_interaction_tool,
    edit_interaction_tool,
    schedule_followup_tool,
    suggest_talking_points_tool,
)

router = APIRouter(prefix="/api/interactions", tags=["interactions"])


@router.get("/", response_model=List[schemas.InteractionOut])
def list_interactions(db: Session = Depends(get_db)):
    return crud.get_all_interactions(db)


@router.post("/", response_model=schemas.InteractionOut)
def create_interaction(payload: schemas.InteractionCreate, db: Session = Depends(get_db)):
    """
    Structured-form submission path. If `raw_notes` is provided alongside the
    form fields, we still run it through the log_interaction tool so the AI
    summary/entity-extraction stays consistent whether the rep used the form
    or the chat interface.
    """
    if payload.raw_notes:
        result = log_interaction_tool(db, payload.hcp_id, payload.raw_notes)
        interaction = result["interaction"]
        # Let explicit form fields override AI-extracted ones where provided
        overrides = payload.model_dump(exclude_unset=True, exclude={"raw_notes", "hcp_id", "source"})
        if overrides:
            interaction = crud.update_interaction(db, interaction.id, overrides)
        return interaction

    data = payload.model_dump()
    return crud.create_interaction(db, data)


@router.get("/{interaction_id}", response_model=schemas.InteractionOut)
def get_interaction(interaction_id: int, db: Session = Depends(get_db)):
    interaction = crud.get_interaction(db, interaction_id)
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return interaction


@router.put("/{interaction_id}", response_model=schemas.InteractionOut)
def edit_interaction(interaction_id: int, payload: schemas.InteractionUpdate, db: Session = Depends(get_db)):
    """
    Structured edit. If the rep supplies `raw_notes` describing the change in
    natural language, we route it through the edit_interaction tool for AI
    extraction; otherwise we apply the given fields directly.
    """
    data = payload.model_dump(exclude_unset=True)
    if data.get("raw_notes"):
        result = edit_interaction_tool(db, interaction_id, data["raw_notes"])
        if result["interaction"] is None:
            raise HTTPException(status_code=404, detail="Interaction not found")
        return result["interaction"]

    updated = crud.update_interaction(db, interaction_id, data)
    if not updated:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return updated


@router.delete("/{interaction_id}")
def delete_interaction(interaction_id: int, db: Session = Depends(get_db)):
    ok = crud.delete_interaction(db, interaction_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return {"deleted": True}


@router.post("/{interaction_id}/followup", response_model=schemas.FollowUpOut)
def create_followup(interaction_id: int, task: str, when_text: str = "in 2 weeks", db: Session = Depends(get_db)):
    result = schedule_followup_tool(db, interaction_id, task_text=task, when_text=when_text)
    if result.get("followup") is None:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return result["followup"]


@router.get("/hcp/{hcp_id}/talking-points")
def talking_points(hcp_id: int, db: Session = Depends(get_db)):
    result = suggest_talking_points_tool(db, hcp_id)
    return {"talking_points": result["reply"]}
