from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import services
from app.db import get_db
from app.models import HCP
from app.schemas import HCPOut

router = APIRouter(prefix="/hcps", tags=["hcps"])


@router.get("", response_model=list[HCPOut])
def list_hcps(q: str | None = None, db: Session = Depends(get_db)):
    if q:
        return services.search_hcp(db, q, limit=50)
    return db.query(HCP).order_by(HCP.name).all()


@router.get("/{hcp_id}", response_model=HCPOut)
def get_hcp(hcp_id: str, db: Session = Depends(get_db)):
    try:
        return services.get_hcp(db, hcp_id)
    except services.NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
