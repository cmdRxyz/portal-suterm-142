from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from database import get_db
from manual_loader import ManualIndexManager
from models import Solicitud, User
from ollama_client import OllamaConfig, OllamaLocalModel
from routers.auth import get_optional_current_user

router = APIRouter()

_manual_index = ManualIndexManager()
_local_model: OllamaLocalModel | None = None


class Mensaje(BaseModel):
    texto: str
    folio: str | None = None


REGLAS: list[tuple[tuple[str, ...], str]] = [
    (
        ("folio",),
        f"Cada solicitud genera un folio como S142-{datetime.now(timezone.utc).year}-00001. Consúltalo en Inicio → Consulta tu folio.",
    ),
    (
        (
            "registrarme",
            "registrarse",
            "crear cuenta",
            "nueva cuenta",
            "mi cuenta",
            "registro en el portal",
            "registrar en el portal",
            "iniciar sesión",
            "iniciar sesion",
            "contraseña",
            "contrasena",
            "usuario",
        ),
        "Para registrarte en el portal, presiona el botón “📝 Registrarse” en la esquina superior derecha, elige tu usuario, contraseña, rol (Secretaría, Comité u Honor y Justicia) y área. Después podrás entrar desde “👤 Iniciar sesión”.",
    ),
    (
        ("trámite", "tramite", "solicitud", "generar folio"),
        "Entra a Trámites → llena el formulario con tipo, secretaría destino y descripción → presiona “Registrar y generar folio”. Recibirás un folio para dar seguimiento.",
    ),
    (
        ("firma", "firmar", "firmo"),
        "Al registrar un trámite activa la casilla de firma electrónica y dibuja tu firma en el recuadro.",
    ),
    (
        ("calendario", "asamblea", "cita", "evento"),
        "La sección Calendario muestra asambleas, citas y eventos del mes.",
    ),
    (
        ("buzón", "buzon", "queja", "sugerencia", "reporte", "reconocimiento"),
        "En “Sugerencias y quejas” puedes enviar mensajes de forma identificada o anónima. Todo mensaje genera folio para seguimiento.",
    ),
    (
        ("biblioteca", "manual", "contrato", "formato", "guía", "guia"),
        "En la sección Biblioteca puedes buscar y descargar los manuales, formatos y documentos disponibles.",
    ),
    (
        ("secretaría", "secretaria", "área", "area", "directorio", "honor"),
        "El portal cuenta con 8 áreas sindicales (las 7 Secretarías y el Comité de Honor y Justicia). Puedes ver su descripción en la sección Secretarías.",
    ),
    (
        ("archivo", "adjunto", "pdf", "subir", "documento"),
        "Al registrar un trámite en la sección Trámites puedes adjuntar un archivo de apoyo desde el selector de archivos.",
    ),
    (
        ("anónimo", "anonimo", "anónima", "anonima", "privacidad", "confidencial"),
        "En el Buzón puedes marcar la casilla “Enviar de forma anónima” para omitir tus datos de contacto.",
    ),
    (
        ("hola", "buenas", "buenos", "ayuda"),
        "¡Hola! ¿En qué puedo ayudarte hoy? Puedo orientarte sobre trámites, folios, firma digital, calendario, biblioteca y buzón.",
    ),
]

RESPUESTA_DEFAULT = (
    "Puedo orientarte sobre trámites, folios, firma digital, calendario, biblioteca y buzón."
)


def responder_con_reglas_coincidentes(texto: str) -> str | None:
    """Devuelve la respuesta de la primera regla coincidente o None si ninguna aplica."""
    t = texto.lower()
    for palabras, respuesta in REGLAS:
        if any(p in t for p in palabras):
            return respuesta
    return None


def responder_con_reglas(texto: str) -> str:
    """Chatbot Nivel 1 basado en reglas para preguntas frecuentes del portal."""
    return responder_con_reglas_coincidentes(texto) or RESPUESTA_DEFAULT


def get_local_model() -> OllamaLocalModel:
    """Proveedor singleton del cliente local de Ollama para conservar la caché de embeddings."""
    global _local_model
    config = OllamaConfig.from_env()
    if _local_model is None or _local_model.config != config:
        _local_model = OllamaLocalModel(config=config)
    return _local_model


def get_manual_index() -> ManualIndexManager:
    """Proveedor del gestor en memoria de pasajes de manuales."""
    return _manual_index


def usuario_puede_consultar_folio(user: User, solicitud: Solicitud) -> bool:
    """Verifica permisos por rol, área y confidencialidad sobre un expediente."""
    if solicitud.user_id is not None and solicitud.user_id == user.id:
        return True
    if user.role == "admin":
        return True
    if solicitud.confidencial:
        return user.role == "honor" and (user.area_id is None or user.area_id == solicitud.area_id)
    if user.role == "comite":
        return user.area_id is None or user.area_id == solicitud.area_id
    if user.role in {"secretaria", "honor"}:
        return user.area_id is not None and user.area_id == solicitud.area_id
    return False


def _formatear_contexto_folio(solicitud: Solicitud) -> str:
    area_nombre = solicitud.area.nombre if solicitud.area else f"Área {solicitud.area_id}"
    lineas = [
        f"Folio: {solicitud.folio}",
        f"Tipo: {solicitud.tipo}",
        f"Área: {area_nombre}",
        f"Estado actual: {solicitud.status}",
        f"Fecha de registro: {solicitud.created_at.isoformat() if solicitud.created_at else 'N/D'}",
        f"Descripción: {solicitud.descripcion}",
    ]
    if solicitud.anonima:
        lineas.append("Contacto: Oculto (solicitud anónima)")
    if solicitud.historial:
        lineas.append("Historial de estados:")
        for entry in solicitud.historial:
            fecha = entry.fecha.isoformat() if entry.fecha else "N/D"
            responsable = entry.responsable or "Sin responsable"
            comentario = f" — {entry.comentario}" if entry.comentario else ""
            lineas.append(f"- {fecha} | {entry.estado} | {responsable}{comentario}")
    return "\n".join(lineas)


def _responder_sobre_folio(
    texto: str,
    folio: str,
    db: Session,
    current_user: User | None,
    model: OllamaLocalModel,
) -> dict[str, str]:
    if current_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Debes iniciar sesión para consultar expedientes por folio.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    solicitud = (
        db.query(Solicitud)
        .options(joinedload(Solicitud.historial), joinedload(Solicitud.area))
        .filter(func.upper(Solicitud.folio) == folio.upper())
        .first()
    )
    if not solicitud:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No se encontró el folio {folio}.",
        )

    if not usuario_puede_consultar_folio(current_user, solicitud):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permiso para consultar este folio.",
        )

    area_nombre = solicitud.area.nombre if solicitud.area else f"Área {solicitud.area_id}"
    contexto = _formatear_contexto_folio(solicitud)
    pregunta = texto.strip() or f"Resume el estado actual del folio {solicitud.folio}."

    try:
        respuesta = model.answer_folio(pregunta, contexto)
    except (ConnectionError, TimeoutError):
        return {
            "respuesta": (
                f"Orientación básica (sin modelo local): el folio {solicitud.folio} "
                f"({solicitud.tipo}) se encuentra en estado {solicitud.status} en {area_nombre}."
            )
        }

    if not respuesta or not respuesta.strip():
        return {
            "respuesta": (
                f"Expediente {solicitud.folio} ({solicitud.tipo}): estado actual {solicitud.status} "
                f"en {area_nombre}."
            )
        }
    return {"respuesta": f"{respuesta.strip()}\nExpediente: {solicitud.folio}"}


@router.post("")
def conversar(
    m: Mensaje,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
    model: OllamaLocalModel = Depends(get_local_model),
    index_manager: ManualIndexManager = Depends(get_manual_index),
):
    """Chatbot Nivel 2 (RAG sobre manuales oficiales y consulta autorizada de folios con fallback)."""
    folio = (m.folio or "").strip()
    if folio:
        return _responder_sobre_folio(m.texto, folio, db, current_user, model)

    if not m.texto.strip():
        return {"respuesta": RESPUESTA_DEFAULT}

    manual_chat = index_manager.get_chat(
        db=db,
        model=model,
        embed_model=model.config.embed_model,
        rules=responder_con_reglas,
    )
    if not manual_chat.manuals:
        return {"respuesta": responder_con_reglas(m.texto)}

    estado, resultado = manual_chat.reply_with_status(m.texto)
    if estado == "no_match":
        regla = responder_con_reglas_coincidentes(m.texto)
        if regla is not None:
            return {"respuesta": regla}
        answer_general = getattr(model, "answer_general", None)
        if callable(answer_general):
            try:
                respuesta_general = answer_general(m.texto)
                if respuesta_general and respuesta_general.strip():
                    return {"respuesta": respuesta_general.strip()}
            except (ConnectionError, TimeoutError):
                pass
    return resultado
