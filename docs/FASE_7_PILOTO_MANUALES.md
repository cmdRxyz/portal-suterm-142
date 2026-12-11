# Fase 7: integración de RAG sobre manuales y folios

**Estado en `feat/fase-7-chatbot-rag`: integración implementada en backend y frontend, probada con pruebas unitarias offline y evaluada localmente contra Ollama (`qwen3-embedding` + `qwen3:0.6b`).**

## Qué está implementado

- [ollama_client.py](../backend/ollama_client.py): cliente HTTP local para Ollama (`OLLAMA_BASE_URL`, `OLLAMA_CHAT_MODEL=qwen3:0.6b`, `OLLAMA_EMBED_MODEL=qwen3-embedding`, `OLLAMA_TIMEOUT=45.0`) con compatibilidad `/api/embed` y `/api/embeddings`, limpieza de bloques `<think>` y detección de `NO_DISPONIBLE`.
- [manual_loader.py](../backend/manual_loader.py): lectura y fragmentación únicamente de registros `archivos` con `tipo="manual"` (excluyendo adjuntos) y caché en memoria invalidada automáticamente ante cambios.
- [manual_chat.py](../backend/manual_chat.py): umbral de similitud calibrado en `0.50` tras pruebas reales con `qwen3-embedding` (consulta pertinente `0.6220`, relacionada sin respuesta `0.5680`, ajena `0.3275`).
- [routers/chat.py](../backend/routers/chat.py): integración de `POST /api/chat` con recuperación sobre manuales, respaldo al motor de reglas FAQ cuando Ollama no responde y consulta contextual de `folio` protegida por autenticación JWT y permisos por rol, área y confidencialidad.
- [ChatWidget.jsx](../frontend/src/components/ChatWidget.jsx): soporte para campo opcional de `folio` (con sesión JWT), manejo explícito de respuestas `401`/`403`/`404` y respaldo local resiliente.

## Reproducir las pruebas automatizadas

Desde `backend/`, con Python 3.12, ejecutar:

```sh
python -B -m unittest discover -s tests -v
```

Las pruebas unitarias usan SQLite en memoria y sustitutos deterministas de Ollama (`11` pruebas aprobadas sin requerir red, Docker ni PostgreSQL).

## Evaluación observada con Ollama local

Con Ollama `0.40.21`, `qwen3-embedding:latest` (4096 dimensiones) y `qwen3:0.6b` sobre pasajes sintéticos en SQLite en memoria:
- Pregunta cubierta (`¿Qué documentos necesito para la reposición de credencial?`, score `0.6220`): respondió fielmente al pasaje citando `Fuente: manual_credencial.txt`.
- Pregunta relacionada sin dato en el manual (`¿Cuánto cuesta la reposición de credencial?`, score `0.5680`): respondió `"No encontré esa información en los manuales consultados."` sin inventar costo.
- Pregunta ajena (`¿Cuál es el presupuesto anual del sindicato?`, score `0.3275`): filtrada por umbral sin invocar generación.
- Consulta autenticada de folio (`S142-2026-00001`): respondió con estado y revisor verificados en `0.82s`.

## Pendiente antes de cerrar la fase en `main`

1. Cargar los manuales oficiales reales en la biblioteca (`tipo="manual"`) y validar las respuestas con el servidor PostgreSQL del portal.
2. Actualizar la tabla de estado en [FASES_DESARROLLO.md](FASES_DESARROLLO.md) y [README.md](../README.md) al aprobar el Pull Request hacia `main`.
