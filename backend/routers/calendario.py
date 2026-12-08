from fastapi import APIRouter

router = APIRouter()


@router.get("/estado")
def estado_calendario():
    """Endpoint base del módulo de calendario (se implementa en Fase 9)."""
    return {"modulo": "calendario", "estado": "pendiente_fase_9"}
