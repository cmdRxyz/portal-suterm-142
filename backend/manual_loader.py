"""Carga, extracción y fragmentación de manuales oficiales (tipo='manual')."""

from dataclasses import dataclass
import os
import re
import threading
from typing import Callable, Iterable

from sqlalchemy.orm import Session

from manual_chat import LocalModel, ManualChat, Passage
from models import Archivo

_TEXT_EXTENSIONS = {".txt", ".md", ".csv", ".json", ".log", ".rst"}


def _read_text_file(path: str) -> str:
    for encoding in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            with open(path, "r", encoding=encoding) as handle:
                return handle.read()
        except UnicodeDecodeError:
            continue
    return ""


def _read_pdf_file(path: str) -> str:
    try:
        from pypdf import PdfReader
    except ImportError:
        return ""
    try:
        reader = PdfReader(path)
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n\n".join(p.strip() for p in pages if p and p.strip())
    except Exception:
        return ""


def extract_manual_text(path: str) -> str:
    """Extrae texto legible de un manual oficial almacenado en disco."""
    if not path or not os.path.isfile(path):
        return ""
    ext = os.path.splitext(path)[1].lower()
    if ext in _TEXT_EXTENSIONS:
        return _read_text_file(path)
    if ext == ".pdf":
        return _read_pdf_file(path)
    return _read_text_file(path)


def chunk_text(text: str, max_chars: int = 800, overlap: int = 120) -> list[str]:
    """Divide texto extenso en pasajes manejables conservando contexto."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    if not normalized:
        return []

    paragraphs = [p.strip() for p in re.split(r"\n\s*\n+", normalized) if p.strip()]
    chunks: list[str] = []
    current = ""

    def _split_long(block: str) -> list[str]:
        parts: list[str] = []
        start = 0
        length = len(block)
        step = max(1, max_chars - overlap)
        while start < length:
            end = min(length, start + max_chars)
            if end < length:
                newline = block.rfind("\n", start + max_chars // 2, end)
                if newline > start:
                    end = newline
                else:
                    space = block.rfind(" ", start + max_chars // 2, end)
                    if space > start:
                        end = space
            piece = block[start:end].strip()
            if piece:
                parts.append(piece)
            if end >= length:
                break
            start = max(start + 1, end - overlap) if end - overlap > start else end
            if start < length and step > 0 and end == length:
                break
        return parts

    for paragraph in paragraphs:
        if len(paragraph) > max_chars:
            if current:
                chunks.append(current)
                current = ""
            chunks.extend(_split_long(paragraph))
            continue

        candidate = f"{current}\n\n{paragraph}" if current else paragraph
        if len(candidate) <= max_chars:
            current = candidate
        else:
            chunks.append(current)
            current = paragraph

    if current:
        chunks.append(current)
    return chunks


def load_manual_passages(
    archivos: Iterable[Archivo],
    max_chars: int = 800,
    overlap: int = 120,
) -> list[Passage]:
    """Convierte únicamente registros tipo='manual' con archivo legible en Passage."""
    passages: list[Passage] = []
    for registro in archivos:
        if registro.tipo != "manual":
            continue
        text = extract_manual_text(registro.ruta)
        for chunk in chunk_text(text, max_chars=max_chars, overlap=overlap):
            passages.append(Passage(kind="manual", source=registro.nombre, text=chunk))
    return passages


@dataclass(frozen=True)
class _CachedManualChat:
    fingerprint: tuple
    embed_model: str
    chat: ManualChat


class ManualIndexManager:
    """Mantiene en memoria el índice de manuales y lo invalida si cambian en BD o disco."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._cached: _CachedManualChat | None = None

    def invalidate(self) -> None:
        with self._lock:
            self._cached = None

    def get_chat(
        self,
        db: Session,
        model: LocalModel,
        embed_model: str,
        rules: Callable[[str], str],
    ) -> ManualChat:
        manuals = (
            db.query(Archivo)
            .filter(Archivo.tipo == "manual")
            .order_by(Archivo.id.asc())
            .all()
        )
        fingerprint = tuple(
            (
                item.id,
                item.nombre,
                item.ruta,
                os.stat(item.ruta).st_mtime_ns if item.ruta and os.path.isfile(item.ruta) else -1,
            )
            for item in manuals
        )
        with self._lock:
            if (
                self._cached is not None
                and self._cached.fingerprint == fingerprint
                and self._cached.embed_model == embed_model
                and self._cached.chat.model is model
            ):
                return self._cached.chat

            passages = load_manual_passages(manuals)
            chat = ManualChat(passages, model, rules)
            self._cached = _CachedManualChat(
                fingerprint=fingerprint,
                embed_model=embed_model,
                chat=chat,
            )
            return chat
