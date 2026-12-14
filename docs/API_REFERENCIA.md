# Referencia de API · SUTERM 142

La API está construida con **FastAPI** (`backend/main.py`) y expone documentación interactiva automática en `/docs` (Swagger UI) y `/redoc` cuando el servidor está activo en `http://localhost:8000`.

---

## Convenciones generales

- **Prefijo base:** `/api`
- **Autenticación:** Encabezado `Authorization: Bearer <access_token>` para rutas protegidas.
- **Formato:** `application/json` (excepto subida de archivos con `multipart/form-data`).
- **CORS permitido en desarrollo:** `http://localhost:5173`.

---

## 1. Salud del servicio

| Método | Ruta | Auth | Descripción |
|--------|------|------|-------------|
| `GET` | `/api/salud` | No | Verifica que la API responde (`{"estado": "ok"}`) |

---

## 2. Autenticación y usuarios (`/api/auth`)

Implementado en `backend/routers/auth.py` y `backend/schemas.py`.

| Método | Ruta | Auth | Cuerpo / Parámetros | Respuesta |
|--------|------|------|---------------------|-----------|
| `POST` | `/api/auth/login` | No | `LoginRequest` (`username`, `password`) | `200 TokenOut` (`access_token`, `token_type`, `role`, `area_id`) |
| `POST` | `/api/auth/registro` | No | `UserCreate` (`username`, `password`, `role`, `area_id?`) | `201 UserOut` (`id`, `username`, `role`, `area_id`, `activo`) |

**Reglas de `/api/auth/registro`:**
- Roles permitidos en registro público: `secretaria`, `comite`, `honor`.
- El rol `admin` devuelve `403 Forbidden` (debe crearse vía `seed.py` o base de datos).
- Si `area_id` no existe en `areas`, devuelve `404 Not Found`.

---

## 3. Solicitudes y folios (`/api/solicitudes`)

Implementado en `backend/routers/solicitudes.py`.

| Método | Ruta | Auth | Parámetros / Cuerpo | Respuesta |
|--------|------|------|---------------------|-----------|
| `POST` | `/api/solicitudes` | No | `SolicitudCreate` (`tipo`, `area_id`, `descripcion`, `contacto?`, `anonima`) | `201 SolicitudOut` (incluye `folio` generado) |
| `GET` | `/api/solicitudes` | No | Query opcionales: `area_id`, `status`, `tipo` | `200 list[SolicitudOut]` ordenadas por `created_at DESC` |
| `GET` | `/api/solicitudes/folio/{folio}` | No | Path: `folio` (ej. `S142-2026-00001`) | `200 SolicitudDetalleOut` (incluye `historial`) |
| `GET` | `/api/solicitudes/{solicitud_id}` | No | Path: `solicitud_id` | `200 SolicitudDetalleOut` |
| `PUT` | `/api/solicitudes/{solicitud_id}` | Bearer JWT | `SolicitudUpdate` (campos opcionales) | `200 SolicitudOut` |
| `PATCH` | `/api/solicitudes/{solicitud_id}/estado` | Bearer JWT | `CambioEstado` (`estado`, `responsable?`, `comentario?`) | `200 SolicitudDetalleOut` (agrega fila a `estados_historial`) |
| `DELETE` | `/api/solicitudes/{solicitud_id}` | Bearer JWT | Path: `solicitud_id` | `204 No Content` |

---

## 4. Archivos y biblioteca (`/api/archivos`)

Implementado en `backend/routers/archivos.py`.

| Método | Ruta | Auth | Parámetros / Cuerpo | Respuesta |
|--------|------|------|---------------------|-----------|
| `POST` | `/api/archivos/subir` | No | Form `archivo` (`UploadFile`); Query `solicitud_id?`, `tipo="adjunto"` | `201` (`ok`, `archivo_id`, `nombre`, `tipo`) |
| `GET` | `/api/archivos` | No | Query opcionales: `tipo` (ej. `manual`), `solicitud_id` | `200 list[ArchivoOut]` |
| `GET` | `/api/archivos/{archivo_id}/descargar` | No | Path: `archivo_id` | `200 FileResponse` con nombre original |

---

## 5. Chatbot (`/api/chat`)

Implementado en `backend/routers/chat.py`, `backend/manual_chat.py`, `backend/manual_loader.py` y `backend/ollama_client.py`.

| Método | Ruta | Auth | Cuerpo | Respuesta |
|--------|------|------|--------|-----------|
| `POST` | `/api/chat` | Opcional (obligatoria si se envía `folio`) | `Mensaje` (`texto`, `folio?`) | `200` (`{"respuesta": "..."}`) |

**Comportamiento de Fase 7 (`feat/fase-7-chatbot-rag`):**
- **Consultas generales (sin `folio`):** carga y fragmenta únicamente registros en `archivos` con `tipo="manual"` (`backend/manual_loader.py`). Genera embeddings con Ollama (`OLLAMA_EMBED_MODEL`, por defecto `qwen3-embedding`) y redacta la respuesta en español con `OLLAMA_CHAT_MODEL` (por defecto `qwen3:0.6b`), citando `Fuente: <nombre>`. Si el pasaje recuperado no contiene la respuesta, responde `"No encontré esa información en los manuales consultados."` sin inventar requisitos.
- **Consultas sobre expediente (con `folio`):** exige `Authorization: Bearer <access_token>` válido (`401` si falta) y valida permisos por rol, `area_id` y `confidencial` (`403` si no tiene acceso; `404` si el folio no existe). Nunca indexa expedientes junto con los manuales.
- **Respaldo resiliente:** si Ollama no responde (`ConnectionError` / `TimeoutError`), conserva el motor de reglas FAQ para consultas generales o devuelve el estado verificado del expediente cuando la consulta por `folio` ya fue autorizada.
- **Pruebas automatizadas:** desde `backend/`, ejecutar `python -B -m unittest discover -s tests -v`. Las pruebas verifican carga de manuales, cliente Ollama simulado, flujo completo de `/api/chat` y permisos por folio sin requerir Docker, PostgreSQL ni Ollama activo. La integración también fue validada localmente contra Ollama `0.40.21` (`qwen3-embedding` y `qwen3:0.6b`) calibrando el umbral en `0.50`; queda pendiente validar contra los manuales oficiales finales en la biblioteca.

---

## 6. Firma electrónica cifrada (`/api/firma`)

Implementado en `backend/routers/firma.py` y `backend/signature_crypto.py` (Fase 8).

| Método | Ruta | Auth | Cuerpo / Parámetros | Respuesta |
|--------|------|------|---------------------|-----------|
| `GET` | `/api/firma/estado` | No | — | `200` (`{"modulo": "firma", "estado": "activo", "cifrado": "fernet-sha256"}`) |
| `POST` | `/api/firma` | No | `FirmaCreate` (`solicitud_id`, `imagen_base64` PNG) | `201 FirmaOut` (`id`, `solicitud_id`, `hash_sha256`, `firmado_en`, `ip`) |
| `GET` | `/api/firma/solicitud/{solicitud_id}` | Bearer JWT | Path: `solicitud_id` | `200 list[FirmaOut]` (respeta permisos por rol, área y confidencialidad) |
| `GET` | `/api/firma/{firma_id}/verificar` | Bearer JWT | Path: `firma_id` | `200 FirmaVerificacionOut` (`integra`, `hash_esperado`, `hash_actual`, `detalle`) |
| `GET` | `/api/firma/{firma_id}/imagen` | Bearer JWT | Path: `firma_id` | `200 image/png` descifrada con `Cache-Control: no-store` (`409` si falla integridad) |

**Seguridad e integridad:**
- Valida formato PNG (cabecera mágica `\x89PNG\r\n\x1a\n` y límite de 2 MB).
- Calcula `hash_sha256` sobre el PNG original antes de cifrarlo en reposo con Fernet (`SIGNATURE_ENCRYPTION_KEY`) en `STORAGE_DIR/firmas/*.png.enc`.
- Toda lectura, verificación o descarga exige Bearer JWT y aplica las mismas reglas de aislamiento por rol, `area_id` y `confidencial`.

---

## 7. Calendario y citas por folio (`/api/calendario`)

Implementado en `backend/routers/calendario.py` (Fase 9).

| Método | Ruta | Auth | Cuerpo / Parámetros | Respuesta |
|--------|------|------|---------------------|-----------|
| `GET` | `/api/calendario/estado` | No | — | `200` (`{"modulo": "calendario", "estado": "activo"}`) |
| `GET` | `/api/calendario` | Opcional | Query opcionales: `tipo`, `solicitud_id`, `desde`, `hasta`, `solo_publicos` | `200 list[EventoOut]` (solo públicos sin JWT; públicos + privados autorizados con JWT) |
| `GET` | `/api/calendario/{evento_id}` | Opcional (obligatoria si es privado) | Path: `evento_id` | `200 EventoOut` (`401` si privado sin JWT, `403` si folio sin permiso) |
| `POST` | `/api/calendario` | Bearer JWT | `EventoCreate` (`titulo`, `tipo`, `fecha_inicio`, `fecha_fin?`, `solicitud_id?`, `folio?`, `publico`) | `201 EventoOut` |
| `PUT` | `/api/calendario/{evento_id}` | Bearer JWT | `EventoUpdate` (campos opcionales) | `200 EventoOut` |
| `DELETE` | `/api/calendario/{evento_id}` | Bearer JWT | Path: `evento_id` | `204 No Content` |

---

## 8. Contratos pendientes

### Endpoints que el frontend ya consulta con fallback

El cliente React realiza llamadas preparatorias a rutas que se completarán en fases posteriores; mientras devuelvan `404`, el frontend aplica su respaldo configurado:

| Llamada desde frontend | Componente | Comportamiento actual de respaldo | Fase objetivo |
|------------------------|------------|-----------------------------------|---------------|
| `GET /api/solicitudes/estadisticas` | `Inicio.jsx` | Recalcula totales desde `GET /api/solicitudes` | Fase 10 |
| `GET /api/areas` | `Secretarias.jsx` | Muestra `AREAS_DEFAULT` (`frontend/src/constants.js`) | Fase 10 |
