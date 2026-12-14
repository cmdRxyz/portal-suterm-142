# Fase 7: integración de RAG sobre manuales y folios

**Estado: completada y validada en `main` (`feat/fase-7-chatbot-rag`), probada con 12 pruebas unitarias offline y validada contra PostgreSQL 16 (`suterm_db`) + Ollama (`qwen3-embedding` + `qwen3:0.6b`) usando `ManualCTM.pdf`.**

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

Las pruebas unitarias usan SQLite en memoria y sustitutos deterministas de Ollama (`12` pruebas aprobadas sin requerir red, Docker ni PostgreSQL).

## Evaluación observada con PostgreSQL 16 y Ollama local

Con PostgreSQL 16 (`suterm_db`), Ollama (`qwen3-embedding:latest` + `qwen3:0.6b`) y el manual sintético `ManualCTM.pdf` (6 páginas, 10,824 caracteres, 18 pasajes registrados con `tipo="manual"`):
- **Pregunta cubierta** (`¿Cuándo se fundó la CTM y quién fue su primer Secretario General?`): respondió `24 de febrero de 1936` y `Vicente Lombardo Toledano` citando `Fuente: ManualCTM.pdf` (indexación inicial en frío de 18 pasajes: `161.74s`; consultas subsecuentes en caché: `0.71s–1.95s`).
- **Pregunta relacionada sin dato** (`¿Cuánto cuesta la cuota sindical mensual de la CTM en pesos?`): respondió `"No encontré esa información en los manuales consultados."` (`1.32s`).
- **Pregunta ajena** (`¿Cuál es la receta para preparar chilaquiles verdes?`): rechazada sin alucinar (`0.89s`).
- **Regla FAQ del portal** (`¿Cómo puedo registrar un trámite en el portal?`): respondió con la guía de registro (`0.71s`).
- **Consulta de folio en PostgreSQL**: sin JWT devolvió `HTTP 401`; con usuario `admin` autenticado devolvió `HTTP 200` en `1.69s` citando `Expediente: S142-2026-99999` con estado y revisor verificados.
- **Hallazgo corregido durante la validación:** `_split_long` en `backend/manual_loader.py` cortaba bloques PDF en espacios a mitad de línea; se ajustó para priorizar saltos de línea (`\n`) con prueba de regresión.

## Siguientes pasos operativos

- Sustituir el manual sintético (`ManualCTM.pdf`) por los manuales sindicales oficiales definitivos en la biblioteca (`tipo="manual"`).
