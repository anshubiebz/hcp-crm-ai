from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

import crud
import schemas
from database import get_db

router = APIRouter(prefix="/api/hcps", tags=["hcps"])


@router.get("/", response_model=List[schemas.HCPOut])
def list_hcps(db: Session = Depends(get_db)):
    return crud.get_hcps(db)


@router.post("/", response_model=schemas.HCPOut)
def create_hcp(hcp: schemas.HCPCreate, db: Session = Depends(get_db)):
    return crud.create_hcp(db, hcp.model_dump())


@router.get("/{hcp_id}", response_model=schemas.HCPOut)
def get_hcp(hcp_id: int, db: Session = Depends(get_db)):
    hcp = crud.get_hcp(db, hcp_id)
    if not hcp:
        raise HTTPException(status_code=404, detail="HCP not found")
    return hcp


@router.get("/{hcp_id}/interactions", response_model=List[schemas.InteractionOut])
def get_hcp_interactions(hcp_id: int, db: Session = Depends(get_db)):
    return crud.get_interactions_for_hcp(db, hcp_id)
