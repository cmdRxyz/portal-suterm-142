# Fase 7: piloto de consulta de manuales

**Estado en `feat/fase-7-chatbot-rag`: tres pruebas unitarias aprobadas; integración con el portal pendiente.** El [piloto](../backend/manual_chat.py) recibe pasajes en memoria y conserva únicamente los de tipo `manual` con texto. Selecciona un pasaje por similitud y, si recibe una respuesta del modelo, añade el nombre de la fuente. No modifica `POST /api/chat` ni el widget, no lee archivos subidos y no consulta expedientes.

## Reproducir el resultado

Desde la raíz de la rama, con Python 3.12, ejecutar:

```sh
cd backend
python -B -m unittest discover -s tests -p test_manual_chat.py -v
```

**Resultado observado con Python 3.12.10:** `Ran 3 tests`, `OK`. La [suite](../backend/tests/test_manual_chat.py) usa dos pasajes de manual ficticios, un adjunto ficticio que debe excluirse y un sustituto determinista de Ollama. No requiere red, Docker, PostgreSQL ni descargar modelos.

| Caso | Qué comprueba la prueba |
|---|---|
| Respuesta con fuente | Para la reposición de credencial, solo el pasaje pertinente llega a la generación. La respuesta incluye «Fuente: Guía ficticia». El adjunto no llega al modelo. |
| Información ausente | Una consulta ajena al manual no llega a generación. Una pregunta relacionada sobre el costo sí recupera el pasaje, pero el modelo simulado no encuentra una respuesta. En ambos casos, el piloto indica que no encontró la información. |
| Modelo no disponible | Una desconexión simulada durante la generación activa la función de respaldo. Su salida se identifica como «Orientación básica (sin consulta documental)», no como respuesta del manual. |

## Qué falta antes de conectarlo al portal

Las pruebas verifican cómo se selecciona el contexto y cómo se trata la respuesta del modelo. **No demuestran que Qwen responda con fidelidad**, ni miden latencia o memoria. La función de respaldo también es un sustituto: no se ha ejercitado aquí el motor de reglas del portal.

El siguiente paso es repetir las preguntas con Ollama local, sin expedientes: usar `qwen3-embedding:0.6b` para la búsqueda y evaluar `qwen3:8b` (o `qwen3:4b` según el servidor) para responder. Contrastar cada respuesta con el pasaje original, especialmente la pregunta sobre el costo, cuya respuesta **no** figura en el manual. Solo después corresponde conectar los manuales oficiales verificados y el endpoint. La consulta de un folio queda fuera del piloto hasta poder verificar en el backend el permiso sobre ese expediente.
