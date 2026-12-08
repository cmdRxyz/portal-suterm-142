from fastapi import APIRouter

router = APIRouter()


@router.get("/estado")
def estado_firma():
    """Endpoint base del módulo de firma electrónica (se implementa en Fase 8)."""
    return {"modulo": "firma", "estado": "pendiente_fase_8"}
