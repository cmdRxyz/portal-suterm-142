from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class LoginRequest(BaseModel):
    """Credenciales para iniciar sesión."""

    username: str = Field(..., min_length=1, max_length=80)
    password: str = Field(..., min_length=1)


class TokenOut(BaseModel):
    """Respuesta de autenticación JWT."""

    access_token: str
    token_type: str = "bearer"
    role: str
    area_id: Optional[int] = None


class UserCreate(BaseModel):
    """Datos para registrar un usuario por secretaría (solo admin)."""

    username: str = Field(..., min_length=3, max_length=80)
    password: str = Field(..., min_length=6)
    role: str = Field(default="secretaria", max_length=30)
    area_id: Optional[int] = Field(default=None, gt=0)


class UserOut(BaseModel):
    """Salida pública de usuario sin hash de contraseña."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    role: str
    area_id: Optional[int] = None
    activo: bool


class SolicitudCreate(BaseModel):
    """Datos de entrada para registrar una nueva solicitud o mensaje de buzón."""

    tipo: str = Field(..., min_length=1, max_length=50)
    area_id: int = Field(..., gt=0)
    descripcion: str = Field(..., min_length=1)
    contacto: Optional[str] = Field(default=None, max_length=255)
    anonima: bool = False
    confidencial: bool = False


class SolicitudUpdate(BaseModel):
    """Datos editables de una solicitud existente."""

    tipo: Optional[str] = Field(default=None, min_length=1, max_length=50)
    area_id: Optional[int] = Field(default=None, gt=0)
    descripcion: Optional[str] = Field(default=None, min_length=1)
    contacto: Optional[str] = Field(default=None, max_length=255)
    anonima: Optional[bool] = None
    confidencial: Optional[bool] = None


class CambioEstado(BaseModel):
    """Datos para registrar un cambio de estado en la solicitud."""

    estado: str = Field(..., min_length=1, max_length=40)
    responsable: Optional[str] = Field(default=None, max_length=120)
    comentario: Optional[str] = None


class EstadoHistorialOut(BaseModel):
    """Salida de un registro de bitácora de estados."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    solicitud_id: int
    estado: str
    responsable: Optional[str] = None
    fecha: datetime
    comentario: Optional[str] = None


class SolicitudOut(BaseModel):
    """Salida resumida de una solicitud (incluye el folio generado)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    folio: str
    tipo: str
    area_id: int
    descripcion: str
    contacto: Optional[str] = None
    status: str
    anonima: bool
    confidencial: bool = False
    user_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime


class SolicitudDetalleOut(SolicitudOut):
    """Salida detallada de una solicitud con su historial de estados."""

    historial: list[EstadoHistorialOut] = []


class SolicitudFolioPublicoOut(BaseModel):
    """Consulta pública acotada por folio sin exponer datos de contacto ni identidad."""

    id: int
    folio: str
    tipo: str
    area_id: int
    descripcion: str
    status: str
    anonima: bool
    confidencial: bool = False
    created_at: datetime
    updated_at: datetime
    historial: list[EstadoHistorialOut] = []


class AreaOut(BaseModel):
    """Catálogo público de áreas y secretarías sindicales."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    descripcion: Optional[str] = None


class EstadisticasOut(BaseModel):
    """Métricas agregadas de solicitudes sin exponer datos personales."""

    total: int
    pendientes: int
    resueltas: int
    areas_activas: int
    por_estado: dict[str, int] = {}


class NotificacionOut(BaseModel):
    """Notificación operativa o aviso próximo del calendario."""

    id: str
    tipo: str
    titulo: str
    detalle: str
    fecha: datetime
    folio: Optional[str] = None


class ArchivoOut(BaseModel):
    """Metadatos de un archivo adjunto o manual en biblioteca."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    solicitud_id: Optional[int] = None
    nombre: str
    tipo: str
    created_at: datetime


class FirmaCreate(BaseModel):
    """Datos para registrar una firma electrónica PNG en base64 asociada a una solicitud."""

    solicitud_id: int = Field(..., gt=0)
    imagen_base64: str = Field(..., min_length=1)


class FirmaOut(BaseModel):
    """Metadatos públicos/administrativos de una firma electrónica almacenada."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    solicitud_id: int
    hash_sha256: str
    firmado_en: datetime
    ip: Optional[str] = None


class FirmaVerificacionOut(BaseModel):
    """Resultado de verificación criptográfica de integridad sobre una firma."""

    firma_id: int
    solicitud_id: int
    hash_esperado: str
    hash_actual: Optional[str] = None
    integra: bool
    detalle: str


class EventoCreate(BaseModel):
    """Datos para crear un evento sindical o cita ligada a un folio."""

    titulo: str = Field(..., min_length=1, max_length=200)
    tipo: str = Field(..., min_length=1, max_length=50)
    fecha_inicio: datetime
    fecha_fin: Optional[datetime] = None
    solicitud_id: Optional[int] = Field(default=None, gt=0)
    folio: Optional[str] = Field(default=None, max_length=30)
    publico: bool = True


class EventoUpdate(BaseModel):
    """Datos editables de un evento existente en el calendario."""

    titulo: Optional[str] = Field(default=None, min_length=1, max_length=200)
    tipo: Optional[str] = Field(default=None, min_length=1, max_length=50)
    fecha_inicio: Optional[datetime] = None
    fecha_fin: Optional[datetime] = None
    solicitud_id: Optional[int] = Field(default=None, gt=0)
    folio: Optional[str] = Field(default=None, max_length=30)
    publico: Optional[bool] = None


class EventoOut(BaseModel):
    """Salida serializada de un evento o cita del calendario."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    titulo: str
    tipo: str
    fecha_inicio: datetime
    fecha_fin: Optional[datetime] = None
    solicitud_id: Optional[int] = None
    folio: Optional[str] = None
    publico: bool
