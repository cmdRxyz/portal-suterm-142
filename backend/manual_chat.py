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
                 rules: Callable[[str], str]):
        self.manuals = tuple(p for p in passages if p.kind == "manual" and p.text.strip())
        self.model = model
        self.rules = rules
        self._index = None

    def reply(self, question: str) -> dict[str, str]:
        missing = {"respuesta": "No encontré esa información en los manuales consultados."}
        if not question.strip() or not self.manuals:
            return missing
        try:
            if self._index is None:
                self._index = [(p, _unit(self.model.embed(p.text))) for p in self.manuals]
            query = _unit(self.model.embed(question))
            if not query:
                return missing
            candidates = (
                (sum(a * b for a, b in zip(query, vector, strict=True)), passage)
                for passage, vector in self._index if vector
            )
            score, passage = max(candidates, key=lambda item: item[0], default=(0, None))
            # Umbral del piloto: calibrar con consultas reales antes de integrar.
            if passage is None or score < 0.65:
                return missing
            answer = self.model.answer(question, passage.text)
        except (ConnectionError, TimeoutError):
            return {"respuesta": "Orientación básica (sin consulta documental): " + self.rules(question)}
        if not answer or not answer.strip():
            return missing
        return {"respuesta": f"{answer.strip()}\nFuente: {passage.source}"}
