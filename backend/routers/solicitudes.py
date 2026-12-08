from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session, joinedload

from database import get_db
from models import Area, EstadoHistorial, FolioSecuencia, Solicitud, User
from routers.auth import get_current_user
from schemas import (
    CambioEstado,
    SolicitudCreate,
    SolicitudDetalleOut,
    SolicitudOut,
    SolicitudUpdate,
)

router = APIRouter()


def _siguiente_folio(db: Session) -> str:
    """Incrementa de forma atómica el contador anual y construye el folio S142-YYYY-NNNNN."""
    anio = datetime.now(timezone.utc).year
    stmt = (
        pg_insert(FolioSecuencia)
        .values(anio=anio, ultimo_numero=1)
        .on_conflict_do_update(
            index_elements=[FolioSecuencia.anio],
            set_={"ultimo_numero": FolioSecuencia.ultimo_numero + 1},
        )
        .returning(FolioSecuencia.ultimo_numero)
    )
    secuencia = db.execute(stmt).scalar_one()
    return f"S142-{anio}-{secuencia:05d}"


def _obtener_solicitud_o_404(
    db: Session,
    solicitud_id: int,
    con_historial: bool = False,
) -> Solicitud:
    query = db.query(Solicitud)
    if con_historial:
        query = query.options(joinedload(Solicitud.historial))
    solicitud = query.filter(Solicitud.id == solicitud_id).first()
    if not solicitud:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Solicitud no encontrada",
        )
    return solicitud


@router.post("", response_model=SolicitudOut, status_code=status.HTTP_201_CREATED)
def crear_solicitud(payload: SolicitudCreate, db: Session = Depends(get_db)):
    """Crea una solicitud con folio transaccional y registro inicial en estados_historial."""
    area = db.query(Area).filter(Area.id == payload.area_id).first()
    if not area:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Área {payload.area_id} no encontrada",
        )

    folio = _siguiente_folio(db)
    solicitud = Solicitud(
        folio=folio,
        tipo=payload.tipo,
        area_id=payload.area_id,
        descripcion=payload.descripcion,
        contacto=payload.contacto,
        status="Recibido",
        anonima=payload.anonima,
    )
    db.add(solicitud)
    db.flush()

    historial_inicial = EstadoHistorial(
        solicitud_id=solicitud.id,
        estado="Recibido",
        responsable="Sistema",
        comentario="Solicitud registrada",
    )
    db.add(historial_inicial)
    db.commit()
    db.refresh(solicitud)
    return solicitud


@router.get("", response_model=list[SolicitudOut])
def listar_solicitudes(
    area_id: Optional[int] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    tipo: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """Lista las solicitudes registradas con filtros opcionales por área, estado o tipo."""
    query = db.query(Solicitud)
    if area_id is not None:
        query = query.filter(Solicitud.area_id == area_id)
    if status_filter is not None:
        query = query.filter(Solicitud.status == status_filter)
    if tipo is not None:
        query = query.filter(Solicitud.tipo == tipo)
    return query.order_by(Solicitud.created_at.desc(), Solicitud.id.desc()).all()


@router.get("/folio/{folio}", response_model=SolicitudDetalleOut)
def consultar_por_folio(folio: str, db: Session = Depends(get_db)):
    """Consulta una solicitud y su historial de estados a partir de su folio."""
    solicitud = (
        db.query(Solicitud)
        .options(joinedload(Solicitud.historial))
        .filter(Solicitud.folio == folio)
        .first()
    )
    if not solicitud:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Folio no encontrado",
        )
    return solicitud


@router.get("/{solicitud_id}", response_model=SolicitudDetalleOut)
def obtener_solicitud(solicitud_id: int, db: Session = Depends(get_db)):
    """Obtiene el detalle de una solicitud y su bitácora de estados por ID."""
    return _obtener_solicitud_o_404(db, solicitud_id, con_historial=True)


@router.put("/{solicitud_id}", response_model=SolicitudOut)
def actualizar_solicitud(
    solicitud_id: int,
    payload: SolicitudUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Actualiza los datos editables de una solicitud (ruta protegida)."""
    solicitud = _obtener_solicitud_o_404(db, solicitud_id)
    datos = payload.model_dump(exclude_unset=True)

    if "area_id" in datos:
        area = db.query(Area).filter(Area.id == datos["area_id"]).first()
        if not area:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Área {datos['area_id']} no encontrada",
            )

    for campo, valor in datos.items():
        setattr(solicitud, campo, valor)

    db.commit()
    db.refresh(solicitud)
    return solicitud


@router.patch("/{solicitud_id}/estado", response_model=SolicitudDetalleOut)
def cambiar_estado(
    solicitud_id: int,
    payload: CambioEstado,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Cambia el estado de la solicitud y registra el movimiento en estados_historial."""
    solicitud = _obtener_solicitud_o_404(db, solicitud_id)
    solicitud.status = payload.estado

    entrada_historial = EstadoHistorial(
        solicitud_id=solicitud.id,
        estado=payload.estado,
        responsable=payload.responsable or current_user.username,
        comentario=payload.comentario,
    )
    db.add(entrada_historial)
    db.commit()

    return _obtener_solicitud_o_404(db, solicitud_id, con_historial=True)


@router.delete("/{solicitud_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_solicitud(
    solicitud_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Elimina una solicitud por ID (ruta protegida)."""
    solicitud = _obtener_solicitud_o_404(db, solicitud_id)
    db.delete(solicitud)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
