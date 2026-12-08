from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import relationship

from database import Base


class Area(Base):
    """Secretaría o área sindical (las 8 secretarías)."""

    __tablename__ = "areas"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(120), unique=True, nullable=False)
    descripcion = Column(Text, nullable=True)

    usuarios = relationship("User", back_populates="area")
    solicitudes = relationship("Solicitud", back_populates="area")


class User(Base):
    """Usuario interno autorizado para operar el portal sindical."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(80), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    # Roles previstos: admin, secretaria, comite, honor
    role = Column(String(30), nullable=False, default="secretaria")
    area_id = Column(Integer, ForeignKey("areas.id", ondelete="SET NULL"), nullable=True)
    activo = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    area = relationship("Area", back_populates="usuarios")
    solicitudes = relationship("Solicitud", back_populates="usuario")


class FolioSecuencia(Base):
    """Contador transaccional por año para generar folios S142-YYYY-NNNNN sin recuento de filas."""

    __tablename__ = "folio_secuencias"

    anio = Column(Integer, primary_key=True)
    ultimo_numero = Column(Integer, nullable=False, default=0)


class Solicitud(Base):
    """Trámites sindicales y mensajes de buzón."""

    __tablename__ = "solicitudes"

    id = Column(Integer, primary_key=True, index=True)
    folio = Column(String(30), unique=True, nullable=False, index=True)
    tipo = Column(String(50), nullable=False)
    area_id = Column(Integer, ForeignKey("areas.id", ondelete="RESTRICT"), nullable=False, index=True)
    descripcion = Column(Text, nullable=False)
    contacto = Column(String(255), nullable=True)
    status = Column(String(40), nullable=False, default="Recibido", index=True)
    anonima = Column(Boolean, nullable=False, default=False)
    confidencial = Column(Boolean, nullable=False, default=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    area = relationship("Area", back_populates="solicitudes")
    usuario = relationship("User", back_populates="solicitudes")
    historial = relationship(
        "EstadoHistorial",
        back_populates="solicitud",
        cascade="all, delete-orphan",
        order_by="EstadoHistorial.fecha",
    )
    archivos = relationship("Archivo", back_populates="solicitud")
    firmas = relationship(
        "Firma",
        back_populates="solicitud",
        cascade="all, delete-orphan",
    )
    eventos = relationship("Evento", back_populates="solicitud")


class EstadoHistorial(Base):
    """Bitácora de cada cambio de estado en una solicitud."""

    __tablename__ = "estados_historial"

    id = Column(Integer, primary_key=True, index=True)
    solicitud_id = Column(
        Integer,
        ForeignKey("solicitudes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    estado = Column(String(40), nullable=False)
    responsable = Column(String(120), nullable=True)
    fecha = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    comentario = Column(Text, nullable=True)

    solicitud = relationship("Solicitud", back_populates="historial")


class Archivo(Base):
    """Archivos adjuntos a solicitudes y manuales de la biblioteca digital."""

    __tablename__ = "archivos"

    id = Column(Integer, primary_key=True, index=True)
    solicitud_id = Column(
        Integer,
        ForeignKey("solicitudes.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    nombre = Column(String(255), nullable=False)
    ruta = Column(String(500), nullable=False)
    tipo = Column(String(50), nullable=False, default="adjunto")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    solicitud = relationship("Solicitud", back_populates="archivos")


class Firma(Base):
    """Firmas electrónicas simples asociadas a solicitudes."""

    __tablename__ = "firmas"

    id = Column(Integer, primary_key=True, index=True)
    solicitud_id = Column(
        Integer,
        ForeignKey("solicitudes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    imagen_path = Column(String(500), nullable=False)
    hash_sha256 = Column(String(64), nullable=False)
    firmado_en = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    ip = Column(String(45), nullable=True)

    solicitud = relationship("Solicitud", back_populates="firmas")


class Evento(Base):
    """Eventos del calendario sindical y citas ligadas a folios."""

    __tablename__ = "eventos"

    id = Column(Integer, primary_key=True, index=True)
    titulo = Column(String(200), nullable=False)
    tipo = Column(String(50), nullable=False)
    fecha_inicio = Column(DateTime(timezone=True), nullable=False)
    fecha_fin = Column(DateTime(timezone=True), nullable=True)
    solicitud_id = Column(
        Integer,
        ForeignKey("solicitudes.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    publico = Column(Boolean, nullable=False, default=True)

    solicitud = relationship("Solicitud", back_populates="eventos")
