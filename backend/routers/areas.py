from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_db
from models import Area
from schemas import AreaOut

router = APIRouter()


@router.get("", response_model=list[AreaOut])
def listar_areas(db: Session = Depends(get_db)):
    """Devuelve el catálogo oficial de áreas sindicales ordenadas por ID."""
    return db.query(Area).order_by(Area.id.asc()).all()
