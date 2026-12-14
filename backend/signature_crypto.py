"""Cifrado en reposo, validación PNG e integridad SHA-256 para firmas electrónicas."""

import base64
import hashlib
import hmac
import os
import uuid

from cryptography.fernet import Fernet, InvalidToken

PNG_MAGIC_BYTES = b"\x89PNG\r\n\x1a\n"
MAX_SIGNATURE_BYTES = 2 * 1024 * 1024  # 2 MiB


def get_signatures_dir() -> str:
    """Devuelve y crea el directorio donde se guardan las firmas cifradas."""
    default_dir = os.path.join(os.getenv("STORAGE_DIR", "./almacen"), "firmas")
    target = os.getenv("SIGNATURES_DIR", default_dir)
    os.makedirs(target, exist_ok=True)
    return target


def _build_fernet() -> Fernet:
    """Deriva una clave Fernet válida a partir de SIGNATURE_ENCRYPTION_KEY o JWT_SECRET."""
    secret = (
        os.getenv("SIGNATURE_ENCRYPTION_KEY")
        or os.getenv("JWT_SECRET")
        or "clave-desarrollo-cambiar-en-produccion"
    )
    digest = hashlib.sha256(secret.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def decode_png_base64(imagen_base64: str) -> bytes:
    """Decodifica un data URL o cadena base64 y valida que sea una imagen PNG legítima."""
    raw = (imagen_base64 or "").strip()
    if not raw:
        raise ValueError("La imagen de la firma está vacía.")

    if raw.startswith("data:"):
        header, sep, payload = raw.partition(",")
        if not sep or "image/png" not in header.lower() or ";base64" not in header.lower():
            raise ValueError("La firma debe enviarse como imagen PNG en formato base64.")
        raw = payload.strip()

    try:
        png_bytes = base64.b64decode(raw, validate=True)
    except Exception as exc:
        raise ValueError("El contenido base64 de la firma no es válido.") from exc

    if len(png_bytes) < len(PNG_MAGIC_BYTES) or not png_bytes.startswith(PNG_MAGIC_BYTES):
        raise ValueError("El archivo decodificado no corresponde a una imagen PNG válida.")
    if len(png_bytes) > MAX_SIGNATURE_BYTES:
        raise ValueError("La imagen de la firma excede el tamaño máximo permitido (2 MB).")
    return png_bytes


def compute_sha256(data: bytes) -> str:
    """Calcula el resumen SHA-256 hexadecimal de los bytes originales."""
    return hashlib.sha256(data).hexdigest()


def save_encrypted_signature(png_bytes: bytes) -> tuple[str, str]:
    """Calcula SHA-256, cifra el PNG con Fernet y lo persiste en disco.

    Devuelve ``(ruta_archivo, hash_sha256)``.
    """
    digest = compute_sha256(png_bytes)
    encrypted = _build_fernet().encrypt(png_bytes)
    filename = f"{uuid.uuid4()}.png.enc"
    path = os.path.join(get_signatures_dir(), filename)
    with open(path, "wb") as handle:
        handle.write(encrypted)
    return path, digest


def load_decrypted_signature(path: str) -> bytes:
    """Lee y descifra una firma electrónica almacenada en disco."""
    if not path or not os.path.isfile(path):
        raise FileNotFoundError("El archivo cifrado de la firma no existe en disco.")
    with open(path, "rb") as handle:
        ciphertext = handle.read()
    try:
        return _build_fernet().decrypt(ciphertext)
    except InvalidToken as exc:
        raise ValueError("No se pudo descifrar la firma (clave inválida o archivo alterado).") from exc


def verify_signature_integrity(path: str, expected_hash: str) -> tuple[bool, str | None, str]:
    """Verifica existencia, descifrado y coincidencia SHA-256 de una firma."""
    try:
        png_bytes = load_decrypted_signature(path)
    except FileNotFoundError:
        return False, None, "Archivo cifrado no encontrado en almacenamiento."
    except ValueError as exc:
        return False, None, str(exc)

    actual_hash = compute_sha256(png_bytes)
    if hmac.compare_digest(actual_hash, expected_hash):
        return True, actual_hash, "Firma íntegra: el hash SHA-256 coincide con el registro."
    return False, actual_hash, "Integridad comprometida: el hash SHA-256 no coincide."
