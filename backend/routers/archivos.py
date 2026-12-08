import os
import shutil
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from database import get_db
from models import Archivo, Solicitud
from schemas import ArchivoOut

CARPETA = os.getenv("STORAGE_DIR", "./almacen")
os.makedirs(CARPETA, exist_ok=True)

router = APIRouter()


@router.post("/subir", status_code=status.HTTP_201_CREATED)
async def subir(
    archivo: UploadFile,
    solicitud_id: Optional[int] = Query(default=None),
    tipo: str = Query(default="adjunto"),
    db: Session = Depends(get_db),
):
    """Guarda el archivo en almacenamiento local y registra su ruta en la tabla archivos."""
    if solicitud_id is not None:
        solicitud = db.query(Solicitud).filter(Solicitud.id == solicitud_id).first()
        if not solicitud:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Solicitud {solicitud_id} no encontrada",
            )

    nombre_original = os.path.basename(archivo.filename or "archivo")
    nombre_seguro = f"{uuid.uuid4()}_{nombre_original}"
    ruta = os.path.join(CARPETA, nombre_seguro)

    with open(ruta, "wb") as f:
        shutil.copyfileobj(archivo.file, f)

    registro = Archivo(
        solicitud_id=solicitud_id,
        nombre=nombre_original,
        ruta=ruta,
        tipo=tipo,
    )
    db.add(registro)
    db.commit()
    db.refresh(registro)

    return {
        "ok": True,
        "archivo_id": registro.id,
        "nombre": registro.nombre,
        "tipo": registro.tipo,
    }


@router.get("", response_model=list[ArchivoOut])
def listar_archivos(
    tipo: Optional[str] = Query(default=None),
    solicitud_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
):
    """Lista archivos filtrando opcionalmente por tipo (ej. manual) o solicitud_id."""
    query = db.query(Archivo)
    if tipo is not None:
        query = query.filter(Archivo.tipo == tipo)
    if solicitud_id is not None:
        query = query.filter(Archivo.solicitud_id == solicitud_id)
    return query.order_by(Archivo.created_at.desc(), Archivo.id.desc()).all()


@router.get("/{archivo_id}/descargar")
def descargar_archivo(archivo_id: int, db: Session = Depends(get_db)):
    """Descarga un archivo almacenado por su ID."""
    registro = db.query(Archivo).filter(Archivo.id == archivo_id).first()
    if not registro or not os.path.isfile(registro.ruta):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Archivo no encontrado",
        )
    return FileResponse(path=registro.ruta, filename=registro.nombre)
