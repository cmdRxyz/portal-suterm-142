"""Piloto de recuperación sobre pasajes de manuales; sin acceso a expedientes."""

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from math import hypot
from typing import Protocol


@dataclass(frozen=True)
class Passage:
    kind: str
    source: str
    text: str


class LocalModel(Protocol):
    def embed(self, text: str) -> Sequence[float]: ...

    def answer(self, question: str, passage: str) -> str | None:
        """Responder en español a partir del pasaje, o None si no hay respaldo."""
        ...


def _unit(vector: Sequence[float]) -> tuple[float, ...]:
    norm = hypot(*vector)
    return tuple(value / norm for value in vector) if norm else ()


class ManualChat:
    def __init__(self, passages: Iterable[Passage], model: LocalModel,
                 rules: Callable[[str], str], min_score: float = 0.50):
        self.manuals = tuple(p for p in passages if p.kind == "manual" and p.text.strip())
        self.model = model
        self.rules = rules
        self.min_score = min_score
        self._index = None

    def reply_with_status(self, question: str) -> tuple[str, dict[str, str]]:
        """Responde usando los manuales y reporta si hubo coincidencia, ausencia o respaldo."""
        missing = {"respuesta": "No encontré esa información en los manuales consultados."}
        if not question.strip() or not self.manuals:
            return ("no_match", missing)
        try:
            if self._index is None:
                embed_many = getattr(self.model, "embed_many", None)
                if callable(embed_many):
                    vectors = embed_many([p.text for p in self.manuals])
                    self._index = [(p, _unit(vec)) for p, vec in zip(self.manuals, vectors, strict=True)]
                else:
                    self._index = [(p, _unit(self.model.embed(p.text))) for p in self.manuals]
            query = _unit(self.model.embed(question))
            if not query:
                return ("no_match", missing)
            candidates = (
                (sum(a * b for a, b in zip(query, vector, strict=True)), passage)
                for passage, vector in self._index if vector
            )
            score, passage = max(candidates, key=lambda item: item[0], default=(0, None))
            # Calibrado con qwen3-embedding (pertinente ~0.62, no relacionado ~0.33).
            if passage is None or score < self.min_score:
                return ("no_match", missing)
            answer = self.model.answer(question, passage.text)
        except (ConnectionError, TimeoutError):
            return ("offline", {"respuesta": "Orientación básica (sin consulta documental): " + self.rules(question)})
        if not answer or not answer.strip():
            return ("unanswered", missing)
        return ("grounded", {"respuesta": f"{answer.strip()}\nFuente: {passage.source}"})

    def reply(self, question: str) -> dict[str, str]:
        return self.reply_with_status(question)[1]
