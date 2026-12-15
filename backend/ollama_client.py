"""Cliente HTTP local para Ollama (embeddings y generación en español)."""

from dataclasses import dataclass
import json
import os
import re
from typing import Callable, Sequence
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

_THINK_BLOCK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)

_MANUAL_SYSTEM_PROMPT = (
    "Eres el asistente documental del Portal SUTERM Sección 142. "
    "Responde en español de forma clara y breve usando ÚNICAMENTE la información "
    "del fragmento del manual proporcionado. Si el fragmento no contiene la respuesta "
    "exacta a la pregunta, responde únicamente: NO_DISPONIBLE. "
    "No inventes requisitos, costos, fechas ni pasos."
)

_FOLIO_SYSTEM_PROMPT = (
    "Eres el asistente de seguimiento del Portal SUTERM Sección 142. "
    "Responde en español de forma clara y breve usando ÚNICAMENTE los datos verificados "
    "del expediente proporcionado. Si algún dato solicitado no consta en el expediente, "
    "indícalo con claridad sin inventar información."
)


@dataclass(frozen=True)
class OllamaConfig:
    """Configuración de conexión y modelos locales de Ollama."""

    base_url: str = "http://127.0.0.1:11434"
    chat_model: str = "qwen3:0.6b"
    embed_model: str = "qwen3-embedding"
    timeout: float = 45.0

    @classmethod
    def from_env(cls) -> "OllamaConfig":
        """Carga la configuración desde variables de entorno."""
        raw_timeout = os.getenv("OLLAMA_TIMEOUT", "45.0")
        try:
            timeout = max(1.0, float(raw_timeout))
        except ValueError:
            timeout = 45.0
        return cls(
            base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/"),
            chat_model=os.getenv("OLLAMA_CHAT_MODEL", "qwen3:0.6b"),
            embed_model=os.getenv("OLLAMA_EMBED_MODEL", "qwen3-embedding"),
            timeout=timeout,
        )


Transport = Callable[[str, dict, float], dict]


def _default_transport(url: str, payload: dict, timeout: float) -> dict:
    body = json.dumps(payload).encode("utf-8")
    req = Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _clean_model_text(text: str) -> str:
    cleaned = _THINK_BLOCK_RE.sub("", text or "")
    return cleaned.strip()


def _is_unavailable_marker(text: str) -> bool:
    normalized = re.sub(r"[^A-Z_]", "", text.upper())
    return normalized == "NO_DISPONIBLE" or text.strip().upper().startswith("NO_DISPONIBLE")


class OllamaLocalModel:
    """Adaptador LocalModel conectado a una instancia local de Ollama."""

    def __init__(
        self,
        config: OllamaConfig | None = None,
        transport: Transport | None = None,
    ) -> None:
        self.config = config or OllamaConfig.from_env()
        self._transport = transport or _default_transport

    def _post(self, path: str, payload: dict) -> dict:
        url = f"{self.config.base_url}{path}"
        try:
            return self._transport(url, payload, self.config.timeout)
        except TimeoutError as exc:
            raise TimeoutError(f"Tiempo agotado al consultar Ollama en {path}") from exc
        except HTTPError as exc:
            if exc.code == 404:
                raise
            exc.close()
            raise ConnectionError(f"Ollama respondió HTTP {exc.code} en {path}") from exc
        except (URLError, OSError, json.JSONDecodeError) as exc:
            raise ConnectionError(f"No se pudo conectar con Ollama en {url}") from exc

    def embed(self, text: str) -> Sequence[float]:
        """Genera el vector de búsqueda para un texto usando el modelo de embeddings."""
        try:
            data = self._post(
                "/api/embed",
                {"model": self.config.embed_model, "input": text},
            )
            embeddings = data.get("embeddings") or []
            if embeddings and isinstance(embeddings[0], list):
                return [float(x) for x in embeddings[0]]
            if isinstance(data.get("embedding"), list):
                return [float(x) for x in data["embedding"]]
            return []
        except HTTPError as exc:
            exc.close()
            if exc.code != 404:
                raise ConnectionError(f"Ollama respondió HTTP {exc.code} en /api/embed") from exc

        # Compatibilidad con versiones anteriores de Ollama que solo exponen /api/embeddings
        try:
            data = self._post(
                "/api/embeddings",
                {"model": self.config.embed_model, "prompt": text},
            )
        except HTTPError as exc:
            exc.close()
            raise ConnectionError(f"Ollama respondió HTTP {exc.code} en /api/embeddings") from exc
        embedding = data.get("embedding") or []
        return [float(x) for x in embedding]

    def embed_many(self, texts: Sequence[str], batch_size: int = 2) -> list[Sequence[float]]:
        """Genera embeddings en lotes pequeños vía /api/embed para evitar timeouts en VRAM limitada."""
        if not texts:
            return []
        results: list[Sequence[float]] = []
        step = max(1, batch_size)
        for start in range(0, len(texts), step):
            batch = list(texts[start : start + step])
            try:
                data = self._post(
                    "/api/embed",
                    {"model": self.config.embed_model, "input": batch},
                )
                embeddings = data.get("embeddings") or []
                if len(embeddings) == len(batch) and all(isinstance(v, list) for v in embeddings):
                    results.extend([[float(x) for x in vec] for vec in embeddings])
                    continue
            except HTTPError as exc:
                exc.close()
                if exc.code != 404:
                    raise ConnectionError(f"Ollama respondió HTTP {exc.code} en /api/embed") from exc
            results.extend(self.embed(text) for text in batch)
        return results

    def _chat(self, system_prompt: str, user_prompt: str) -> str:
        try:
            data = self._post(
                "/api/chat",
                {
                    "model": self.config.chat_model,
                    "stream": False,
                    "think": False,
                    "options": {"temperature": 0.1},
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                },
            )
        except HTTPError as exc:
            exc.close()
            raise ConnectionError(f"Ollama respondió HTTP {exc.code} en /api/chat") from exc
        message = data.get("message") or {}
        content = message.get("content") or data.get("response") or ""
        return _clean_model_text(content)

    def answer(self, question: str, passage: str) -> str | None:
        """Redacta una respuesta en español basada solo en el pasaje, o None si no aplica."""
        content = self._chat(
            _MANUAL_SYSTEM_PROMPT,
            f"Fragmento del manual:\n{passage}\n\nPregunta:\n{question}",
        )
        if not content or _is_unavailable_marker(content):
            return None
        return content

    def answer_folio(self, question: str, folio_context: str) -> str | None:
        """Redacta una respuesta en español usando solo los datos verificados de un expediente."""
        content = self._chat(
            _FOLIO_SYSTEM_PROMPT,
            f"Datos del expediente:\n{folio_context}\n\nPregunta:\n{question}",
        )
        return content or None
