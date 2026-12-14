from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session, joinedload

from database import get_db
from models import Area, EstadoHistorial, FolioSecuencia, Solicitud, User
from routers.auth import get_current_user, get_optional_current_user
from routers.chat import usuario_puede_consultar_folio
from schemas import (
    CambioEstado,
    EstadisticasOut,
    SolicitudCreate,
    SolicitudDetalleOut,
    SolicitudFolioPublicoOut,
    SolicitudOut,
    SolicitudUpdate,
)

router = APIRouter()

ESTADOS_RESUELTOS = {"Resuelto", "Archivado"}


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


def _verificar_acceso_solicitud(current_user: User, solicitud: Solicitud) -> None:
    if not usuario_puede_consultar_folio(current_user, solicitud):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permiso para acceder a esta solicitud.",
        )


@router.post("", response_model=SolicitudOut, status_code=status.HTTP_201_CREATED)
def crear_solicitud(
    payload: SolicitudCreate,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    """Crea una solicitud con folio transaccional y registro inicial en estados_historial."""
    area = db.query(Area).filter(Area.id == payload.area_id).first()
    if not area:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Área {payload.area_id} no encontrada",
        )

    es_honor = "honor" in (area.nombre or "").lower()
    es_confidencial = bool(payload.confidencial or es_honor)
    contacto_seguro = None if payload.anonima else payload.contacto

    folio = _siguiente_folio(db)
    solicitud = Solicitud(
        folio=folio,
        tipo=payload.tipo,
        area_id=payload.area_id,
        descripcion=payload.descripcion,
        contacto=contacto_seguro,
        status="Recibido",
        anonima=payload.anonima,
        confidencial=es_confidencial,
        user_id=None if payload.anonima else (current_user.id if current_user else None),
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


@router.get("/estadisticas", response_model=EstadisticasOut)
def obtener_estadisticas(db: Session = Depends(get_db)):
    """Devuelve métricas agregadas de solicitudes sin exponer datos personales ni sensibles."""
    filas = (
        db.query(Solicitud.status, func.count(Solicitud.id))
        .group_by(Solicitud.status)
        .all()
    )
    por_estado = {estado: int(conteo) for estado, conteo in filas}
    total = sum(por_estado.values())
    resueltas = sum(conteo for estado, conteo in por_estado.items() if estado in ESTADOS_RESUELTOS)
    areas_activas = int(db.query(func.count(Area.id)).scalar() or 0)
    return EstadisticasOut(
        total=total,
        pendientes=total - resueltas,
        resueltas=resueltas,
        areas_activas=areas_activas,
        por_estado=por_estado,
    )


@router.get("", response_model=list[SolicitudOut])
def listar_solicitudes(
    area_id: Optional[int] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    tipo: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Lista solicitudes filtradas obligatoriamente por permisos de rol, área y confidencialidad."""
    query = db.query(Solicitud)
    if area_id is not None:
        query = query.filter(Solicitud.area_id == area_id)
    if status_filter is not None:
        query = query.filter(Solicitud.status == status_filter)
    if tipo is not None:
        query = query.filter(Solicitud.tipo == tipo)

    registros = query.order_by(Solicitud.created_at.desc(), Solicitud.id.desc()).all()
    return [sol for sol in registros if usuario_puede_consultar_folio(current_user, sol)]


@router.get("/folio/{folio}", response_model=SolicitudFolioPublicoOut)
def consultar_por_folio(
    folio: str,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    """Consulta acotada por folio sin exponer datos personales sensibles."""
    solicitud = (
        db.query(Solicitud)
        .options(joinedload(Solicitud.historial))
        .filter(func.upper(Solicitud.folio) == folio.strip().upper())
        .first()
    )
    if not solicitud:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Folio no encontrado",
        )

    puede_ver_detalle = current_user is not None and usuario_puede_consultar_folio(
        current_user, solicitud
    )
    descripcion_visible = (
        solicitud.descripcion
        if (not solicitud.confidencial or puede_ver_detalle)
        else "Expediente confidencial — contenido restringido al Comité de Honor y Justicia."
    )
    return SolicitudFolioPublicoOut(
        id=solicitud.id,
        folio=solicitud.folio,
        tipo=solicitud.tipo,
        area_id=solicitud.area_id,
        descripcion=descripcion_visible,
        status=solicitud.status,
        anonima=solicitud.anonima,
        confidencial=solicitud.confidencial,
        created_at=solicitud.created_at,
        updated_at=solicitud.updated_at,
        historial=solicitud.historial,
    )


@router.get("/{solicitud_id}", response_model=SolicitudDetalleOut)
def obtener_solicitud(
    solicitud_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Obtiene el detalle de una solicitud por ID (requiere JWT y permisos por área/rol)."""
    solicitud = _obtener_solicitud_o_404(db, solicitud_id, con_historial=True)
    _verificar_acceso_solicitud(current_user, solicitud)
    return solicitud


@router.put("/{solicitud_id}", response_model=SolicitudOut)
def actualizar_solicitud(
    solicitud_id: int,
    payload: SolicitudUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Actualiza los datos editables de una solicitud (ruta protegida por rol/área)."""
    solicitud = _obtener_solicitud_o_404(db, solicitud_id)
    _verificar_acceso_solicitud(current_user, solicitud)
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

    if solicitud.anonima:
        solicitud.contacto = None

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
    _verificar_acceso_solicitud(current_user, solicitud)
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
    """Elimina una solicitud por ID (ruta protegida por rol/área)."""
    solicitud = _obtener_solicitud_o_404(db, solicitud_id)
    _verificar_acceso_solicitud(current_user, solicitud)
    db.delete(solicitud)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
