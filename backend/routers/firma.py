from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from database import get_db
from models import Firma, Solicitud, User
from routers.auth import get_current_user
from routers.chat import usuario_puede_consultar_folio
from schemas import FirmaCreate, FirmaOut, FirmaVerificacionOut
from signature_crypto import (
    compute_sha256,
    decode_png_base64,
    load_decrypted_signature,
    save_encrypted_signature,
    verify_signature_integrity,
)

router = APIRouter()


def _extract_client_ip(request: Request) -> str | None:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        ip = forwarded.split(",")[0].strip()
        if ip:
            return ip[:45]
    if request.client and request.client.host:
        return request.client.host[:45]
    return None


def _get_authorized_solicitud(solicitud_id: int, current_user: User, db: Session) -> Solicitud:
    solicitud = db.query(Solicitud).filter(Solicitud.id == solicitud_id).first()
    if not solicitud:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Solicitud {solicitud_id} no encontrada",
        )
    if not usuario_puede_consultar_folio(current_user, solicitud):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permiso para consultar las firmas de esta solicitud.",
        )
    return solicitud


def _get_authorized_firma(firma_id: int, current_user: User, db: Session) -> Firma:
    firma = db.query(Firma).filter(Firma.id == firma_id).first()
    if not firma:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Firma {firma_id} no encontrada",
        )
    _get_authorized_solicitud(firma.solicitud_id, current_user, db)
    return firma


@router.get("/estado")
def estado_firma():
    """Verifica disponibilidad del módulo de firma electrónica cifrada (Fase 8)."""
    return {"modulo": "firma", "estado": "activo", "cifrado": "fernet-sha256"}


@router.post("", response_model=FirmaOut, status_code=status.HTTP_201_CREATED)
def registrar_firma(
    payload: FirmaCreate,
    request: Request,
    db: Session = Depends(get_db),
):
    """Valida, cifra y persiste una firma electrónica PNG vinculada a una solicitud."""
    solicitud = db.query(Solicitud).filter(Solicitud.id == payload.solicitud_id).first()
    if not solicitud:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Solicitud {payload.solicitud_id} no encontrada",
        )

    try:
        png_bytes = decode_png_base64(payload.imagen_base64)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    imagen_path, hash_sha256 = save_encrypted_signature(png_bytes)
    registro = Firma(
        solicitud_id=solicitud.id,
        imagen_path=imagen_path,
        hash_sha256=hash_sha256,
        ip=_extract_client_ip(request),
    )
    db.add(registro)
    db.commit()
    db.refresh(registro)
    return registro


@router.get("/solicitud/{solicitud_id}", response_model=list[FirmaOut])
def listar_firmas_solicitud(
    solicitud_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Lista las firmas electrónicas asociadas a una solicitud (requiere JWT y permisos)."""
    _get_authorized_solicitud(solicitud_id, current_user, db)
    return (
        db.query(Firma)
        .filter(Firma.solicitud_id == solicitud_id)
        .order_by(Firma.firmado_en.desc(), Firma.id.desc())
        .all()
    )


@router.get("/{firma_id}/verificar", response_model=FirmaVerificacionOut)
def verificar_firma(
    firma_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Verifica el descifrado y la integridad SHA-256 de una firma almacenada."""
    firma = _get_authorized_firma(firma_id, current_user, db)
    integra, hash_actual, detalle = verify_signature_integrity(firma.imagen_path, firma.hash_sha256)
    return FirmaVerificacionOut(
        firma_id=firma.id,
        solicitud_id=firma.solicitud_id,
        hash_esperado=firma.hash_sha256,
        hash_actual=hash_actual,
        integra=integra,
        detalle=detalle,
    )


@router.get("/{firma_id}/imagen")
def obtener_imagen_firma(
    firma_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Descifra, valida integridad y devuelve la imagen PNG de una firma autorizada."""
    firma = _get_authorized_firma(firma_id, current_user, db)
    try:
        png_bytes = load_decrypted_signature(firma.imagen_path)
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Archivo cifrado de firma no encontrado.",
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    if compute_sha256(png_bytes) != firma.hash_sha256:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Integridad de la firma comprometida: el hash SHA-256 no coincide.",
        )

    return Response(
        content=png_bytes,
        media_type="image/png",
        headers={
            "Cache-Control": "no-store",
            "Content-Disposition": f'inline; filename="firma-{firma.id}.png"',
        },
    )
