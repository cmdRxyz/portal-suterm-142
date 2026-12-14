from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from database import get_db
from models import Evento, Solicitud, User
from routers.auth import get_current_user, get_optional_current_user
from routers.chat import usuario_puede_consultar_folio
from schemas import EventoCreate, EventoOut, EventoUpdate

router = APIRouter()


def _serialize_evento(evento: Evento) -> EventoOut:
    return EventoOut(
        id=evento.id,
        titulo=evento.titulo,
        tipo=evento.tipo,
        fecha_inicio=evento.fecha_inicio,
        fecha_fin=evento.fecha_fin,
        solicitud_id=evento.solicitud_id,
        folio=evento.solicitud.folio if evento.solicitud else None,
        publico=evento.publico,
    )


def _validate_date_range(fecha_inicio: datetime, fecha_fin: Optional[datetime]) -> None:
    if fecha_fin is not None and fecha_fin < fecha_inicio:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La fecha de fin no puede ser anterior a la fecha de inicio.",
        )


def _resolve_linked_solicitud(
    solicitud_id: Optional[int],
    folio: Optional[str],
    current_user: User,
    db: Session,
) -> Optional[Solicitud]:
    clean_folio = (folio or "").strip()
    if solicitud_id is None and not clean_folio:
        return None

    solicitud = None
    if solicitud_id is not None:
        solicitud = db.query(Solicitud).filter(Solicitud.id == solicitud_id).first()
        if not solicitud:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Solicitud {solicitud_id} no encontrada.",
            )
        if clean_folio and solicitud.folio.upper() != clean_folio.upper():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El folio indicado no coincide con solicitud_id.",
            )
    else:
        solicitud = (
            db.query(Solicitud)
            .filter(func.upper(Solicitud.folio) == clean_folio.upper())
            .first()
        )
        if not solicitud:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No se encontró el folio {clean_folio}.",
            )

    if not usuario_puede_consultar_folio(current_user, solicitud):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permiso para vincular eventos a este folio.",
        )
    return solicitud


def _can_view_evento(evento: Evento, current_user: Optional[User]) -> bool:
    if evento.publico:
        return True
    if current_user is None:
        return False
    if evento.solicitud is not None:
        return usuario_puede_consultar_folio(current_user, evento.solicitud)
    return True


@router.get("/estado")
def estado_calendario():
    """Verifica disponibilidad del módulo de calendario y citas por folio (Fase 9)."""
    return {"modulo": "calendario", "estado": "activo"}


@router.get("", response_model=list[EventoOut])
def listar_eventos(
    tipo: Optional[str] = Query(default=None),
    solicitud_id: Optional[int] = Query(default=None, gt=0),
    desde: Optional[datetime] = Query(default=None),
    hasta: Optional[datetime] = Query(default=None),
    solo_publicos: bool = Query(default=False),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    """Lista eventos públicos y, si hay sesión JWT, citas/eventos privados autorizados."""
    query = db.query(Evento).options(joinedload(Evento.solicitud))
    if solo_publicos or current_user is None:
        query = query.filter(Evento.publico.is_(True))
    if tipo is not None:
        query = query.filter(Evento.tipo == tipo)
    if solicitud_id is not None:
        query = query.filter(Evento.solicitud_id == solicitud_id)
    if desde is not None:
        query = query.filter(Evento.fecha_inicio >= desde)
    if hasta is not None:
        query = query.filter(Evento.fecha_inicio <= hasta)

    eventos = query.order_by(Evento.fecha_inicio.asc(), Evento.id.asc()).all()
    return [_serialize_evento(ev) for ev in eventos if _can_view_evento(ev, current_user)]


@router.get("/{evento_id}", response_model=EventoOut)
def obtener_evento(
    evento_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    """Devuelve el detalle de un evento validando visibilidad pública o permisos JWT."""
    evento = (
        db.query(Evento)
        .options(joinedload(Evento.solicitud))
        .filter(Evento.id == evento_id)
        .first()
    )
    if not evento:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Evento {evento_id} no encontrado.",
        )
    if not evento.publico and current_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Debes iniciar sesión para consultar eventos privados.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not _can_view_evento(evento, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permiso para consultar este evento.",
        )
    return _serialize_evento(evento)


@router.post("", response_model=EventoOut, status_code=status.HTTP_201_CREATED)
def crear_evento(
    payload: EventoCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Crea un evento en el calendario o una cita vinculada a un folio (requiere JWT)."""
    _validate_date_range(payload.fecha_inicio, payload.fecha_fin)
    solicitud = _resolve_linked_solicitud(
        solicitud_id=payload.solicitud_id,
        folio=payload.folio,
        current_user=current_user,
        db=db,
    )

    evento = Evento(
        titulo=payload.titulo.strip(),
        tipo=payload.tipo.strip(),
        fecha_inicio=payload.fecha_inicio,
        fecha_fin=payload.fecha_fin,
        solicitud_id=solicitud.id if solicitud else None,
        publico=payload.publico,
    )
    db.add(evento)
    db.commit()
    db.refresh(evento)
    evento = (
        db.query(Evento)
        .options(joinedload(Evento.solicitud))
        .filter(Evento.id == evento.id)
        .first()
    )
    return _serialize_evento(evento)


@router.put("/{evento_id}", response_model=EventoOut)
def actualizar_evento(
    evento_id: int,
    payload: EventoUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Actualiza un evento o cita existente (requiere JWT y permisos sobre el folio)."""
    evento = (
        db.query(Evento)
        .options(joinedload(Evento.solicitud))
        .filter(Evento.id == evento_id)
        .first()
    )
    if not evento:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Evento {evento_id} no encontrado.",
        )
    if evento.solicitud is not None and not usuario_puede_consultar_folio(current_user, evento.solicitud):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permiso para modificar este evento.",
        )

    updates = payload.model_dump(exclude_unset=True)
    nueva_inicio = updates.get("fecha_inicio", evento.fecha_inicio)
    nueva_fin = updates.get("fecha_fin", evento.fecha_fin)
    _validate_date_range(nueva_inicio, nueva_fin)

    if "solicitud_id" in updates or "folio" in updates:
        solicitud = _resolve_linked_solicitud(
            solicitud_id=updates.get("solicitud_id"),
            folio=updates.get("folio"),
            current_user=current_user,
            db=db,
        )
        evento.solicitud_id = solicitud.id if solicitud else None

    if "titulo" in updates and updates["titulo"] is not None:
        evento.titulo = updates["titulo"].strip()
    if "tipo" in updates and updates["tipo"] is not None:
        evento.tipo = updates["tipo"].strip()
    if "fecha_inicio" in updates and updates["fecha_inicio"] is not None:
        evento.fecha_inicio = updates["fecha_inicio"]
    if "fecha_fin" in updates:
        evento.fecha_fin = updates["fecha_fin"]
    if "publico" in updates and updates["publico"] is not None:
        evento.publico = updates["publico"]

    db.commit()
    db.refresh(evento)
    evento = (
        db.query(Evento)
        .options(joinedload(Evento.solicitud))
        .filter(Evento.id == evento.id)
        .first()
    )
    return _serialize_evento(evento)


@router.delete("/{evento_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_evento(
    evento_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Elimina un evento del calendario (requiere JWT y permisos sobre el folio vinculado)."""
    evento = (
        db.query(Evento)
        .options(joinedload(Evento.solicitud))
        .filter(Evento.id == evento_id)
        .first()
    )
    if not evento:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Evento {evento_id} no encontrado.",
        )
    if evento.solicitud is not None and not usuario_puede_consultar_folio(current_user, evento.solicitud):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permiso para eliminar este evento.",
        )

    db.delete(evento)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
