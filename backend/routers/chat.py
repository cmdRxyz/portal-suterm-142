from datetime import datetime, timezone
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class Mensaje(BaseModel):
    texto: str
    folio: str | None = None


REGLAS: list[tuple[tuple[str, ...], str]] = [
    (
        ("folio",),
        f"Cada solicitud genera un folio como S142-{datetime.now(timezone.utc).year}-00001. Consúltalo en Inicio → Consulta tu folio.",
    ),
    (
        ("trámite", "tramite", "solicitud", "registro", "registrar"),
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


@router.post("")
def conversar(m: Mensaje):
    """Chatbot Nivel 1 basado en reglas para preguntas frecuentes del portal."""
    t = m.texto.lower()
    for palabras, respuesta in REGLAS:
        if any(p in t for p in palabras):
            return {"respuesta": respuesta}
    return {"respuesta": RESPUESTA_DEFAULT}
