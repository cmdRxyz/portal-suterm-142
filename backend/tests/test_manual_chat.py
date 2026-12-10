import unittest

from manual_chat import ManualChat, Passage


class FakeOllama:
    """Deterministic stand-in. Never reads files or calls a network service."""

    def __init__(self):
        self.seen = []
        self.generations = []
        self.offline = False

    def embed(self, text):
        self.seen.append(text)
        return [float(term in text.lower()) for term in ("credencial", "reposición", "horario")]

    def answer(self, question, passage):
        if self.offline:
            raise ConnectionError("Ollama unavailable")
        self.generations.append((question, passage))
        return "Presenta una identificación." if "documento" in question else None


class ManualChatTest(unittest.TestCase):
    def setUp(self):
        self.model = FakeOllama()
        self.body = "Reposición de credencial: presenta una identificación."
        self.other = "Horario: de 9 a 12."
        self.private = "Dato ficticio de expediente: no enviar al modelo."
        self.chat = ManualChat([
            Passage("manual", "Guía ficticia", self.body),
            Passage("manual", "Horario ficticio", self.other),
            Passage("adjunto", "Privado", self.private),
        ], self.model, lambda q: "Consulta la sección Trámites.")

    def test_grounded_answer_uses_only_the_retrieved_manual_passage(self):
        question = "¿Qué documento necesito para la reposición de credencial?"
        reply = self.chat.reply(question)
        self.assertEqual(reply, {"respuesta": "Presenta una identificación.\nFuente: Guía ficticia"})
        self.assertEqual(self.model.generations, [(question, self.body)])
        self.assertNotIn(self.private, self.model.seen)
        self.assertEqual(self.model.seen.count(self.body), 1)

    def test_no_evidence_including_a_related_but_unanswered_question(self):
        for question in ("¿Cuál es el presupuesto?", "¿Cuánto cuesta la reposición de credencial?"):
            with self.subTest(question=question):
                self.assertEqual(self.chat.reply(question), {
                    "respuesta": "No encontré esa información en los manuales consultados."
                })
        self.assertEqual(len(self.model.generations), 1)

    def test_offline_uses_basic_guidance_without_claiming_a_source(self):
        self.model.offline = True
        self.assertEqual(self.chat.reply("¿Cómo solicito la reposición de credencial?"), {
            "respuesta": "Orientación básica (sin consulta documental): Consulta la sección Trámites."
        })
