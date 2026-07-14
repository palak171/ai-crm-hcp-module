from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import services
from app.db import get_db
from app.schemas import InteractionCreate, InteractionOut, InteractionUpdate

router = APIRouter(prefix="/interactions", tags=["interactions"])


@router.get("", response_model=list[InteractionOut])
def list_interactions(hcp_id: str | None = None, db: Session = Depends(get_db)):
    return services.list_interactions(db, hcp_id=hcp_id)


@router.get("/{interaction_id}", response_model=InteractionOut)
def get_interaction(interaction_id: str, db: Session = Depends(get_db)):
    try:
        return services.get_interaction(db, interaction_id)
    except services.NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("", response_model=InteractionOut)
def create_interaction(payload: InteractionCreate, db: Session = Depends(get_db)):
    try:
        return services.create_interaction_structured(db, payload.model_dump())
    except services.NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.put("/{interaction_id}", response_model=InteractionOut)
def update_interaction(
    interaction_id: str, payload: InteractionUpdate, db: Session = Depends(get_db)
):
    changes = payload.model_dump(exclude_unset=True)
    try:
        return services.update_interaction(db, interaction_id, changes)
    except services.NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
