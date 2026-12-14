from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload

from database import get_db
from models import Evento, Solicitud, User
from routers.auth import get_optional_current_user
from routers.chat import usuario_puede_consultar_folio
from schemas import NotificacionOut

router = APIRouter()

ESTADOS_ACTIVOS = ("Recibido", "En revisión", "Requiere información")


@router.get("", response_model=list[NotificacionOut])
def listar_notificaciones(
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    """Devuelve notificaciones reales según sesión: avisos públicos y pendientes autorizados."""
    items: list[NotificacionOut] = []
    ahora = datetime.now(timezone.utc)
    limite = ahora + timedelta(days=30)

    if current_user is not None:
        pendientes = (
            db.query(Solicitud)
            .filter(Solicitud.status.in_(ESTADOS_ACTIVOS))
            .order_by(Solicitud.updated_at.desc(), Solicitud.id.desc())
            .limit(30)
            .all()
        )
        for sol in pendientes:
            if not usuario_puede_consultar_folio(current_user, sol):
                continue
            items.append(
                NotificacionOut(
                    id=f"sol-{sol.id}",
                    tipo="solicitud",
                    titulo=f"Folio {sol.folio} ({sol.status})",
                    detalle=f"{sol.tipo} en seguimiento"
                    + (" · Confidencial" if sol.confidencial else ""),
                    fecha=sol.updated_at,
                    folio=sol.folio,
                )
            )
            if len(items) >= 10:
                break

    eventos_query = (
        db.query(Evento)
        .options(joinedload(Evento.solicitud))
        .filter(Evento.fecha_inicio >= ahora, Evento.fecha_inicio <= limite)
        .order_by(Evento.fecha_inicio.asc(), Evento.id.asc())
    )
    if current_user is None:
        eventos_query = eventos_query.filter(Evento.publico.is_(True))

    for ev in eventos_query.limit(15).all():
        if not ev.publico:
            if current_user is None:
                continue
            if ev.solicitud is not None and not usuario_puede_consultar_folio(current_user, ev.solicitud):
                continue
        items.append(
            NotificacionOut(
                id=f"ev-{ev.id}",
                tipo="evento",
                titulo=ev.titulo,
                detalle=f"Actividad programada ({ev.tipo})"
                + ("" if ev.publico else " · Privado"),
                fecha=ev.fecha_inicio,
                folio=ev.solicitud.folio if ev.solicitud else None,
            )
        )

    return items
