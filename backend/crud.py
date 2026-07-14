import datetime as dt
from sqlalchemy.orm import Session
import models


# ---------- HCP ----------

def create_hcp(db: Session, data: dict) -> models.HCP:
    hcp = models.HCP(**data)
    db.add(hcp)
    db.commit()
    db.refresh(hcp)
    return hcp


def get_hcps(db: Session):
    return db.query(models.HCP).order_by(models.HCP.name).all()


def get_hcp(db: Session, hcp_id: int):
    return db.query(models.HCP).filter(models.HCP.id == hcp_id).first()


# ---------- Interaction ----------

def create_interaction(db: Session, data: dict) -> models.Interaction:
    if not data.get("interaction_date"):
        data["interaction_date"] = dt.datetime.utcnow()
    interaction = models.Interaction(**data)
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction


def get_interaction(db: Session, interaction_id: int):
    return db.query(models.Interaction).filter(models.Interaction.id == interaction_id).first()


def get_interactions_for_hcp(db: Session, hcp_id: int, limit: int = 20):
    return (
        db.query(models.Interaction)
        .filter(models.Interaction.hcp_id == hcp_id)
        .order_by(models.Interaction.interaction_date.desc())
        .limit(limit)
        .all()
    )


def get_all_interactions(db: Session, limit: int = 50):
    return (
        db.query(models.Interaction)
        .order_by(models.Interaction.interaction_date.desc())
        .limit(limit)
        .all()
    )


def update_interaction(db: Session, interaction_id: int, data: dict):
    interaction = get_interaction(db, interaction_id)
    if not interaction:
        return None
    for key, value in data.items():
        if value is not None:
            setattr(interaction, key, value)
    interaction.updated_at = dt.datetime.utcnow()
    db.commit()
    db.refresh(interaction)
    return interaction


def delete_interaction(db: Session, interaction_id: int):
    interaction = get_interaction(db, interaction_id)
    if not interaction:
        return False
    db.delete(interaction)
    db.commit()
    return True


# ---------- FollowUp ----------

def create_followup(db: Session, interaction_id: int, due_date: dt.datetime, task: str):
    followup = models.FollowUp(interaction_id=interaction_id, due_date=due_date, task=task)
    db.add(followup)
    db.commit()
    db.refresh(followup)
    return followup


def get_followups_for_interaction(db: Session, interaction_id: int):
    return (
        db.query(models.FollowUp)
        .filter(models.FollowUp.interaction_id == interaction_id)
        .all()
    )


# ---------- Chat session (agent short-term memory) ----------

def get_or_create_chat_session(db: Session, session_id: str) -> models.ChatSession:
    session = db.query(models.ChatSession).filter(models.ChatSession.session_id == session_id).first()
    if not session:
        session = models.ChatSession(session_id=session_id, messages_json="[]")
        db.add(session)
        db.commit()
        db.refresh(session)
    return session


def update_chat_session(db: Session, session_id: str, messages_json: str, last_interaction_id: int = None):
    session = get_or_create_chat_session(db, session_id)
    session.messages_json = messages_json
    if last_interaction_id is not None:
        session.last_interaction_id = last_interaction_id
    session.updated_at = dt.datetime.utcnow()
    db.commit()
    db.refresh(session)
    return session