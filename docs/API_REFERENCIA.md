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

Implementado en `backend/routers/chat.py`.

| Método | Ruta | Auth | Cuerpo | Respuesta |
|--------|------|------|--------|-----------|
| `POST` | `/api/chat` | No | `Mensaje` (`texto`, `folio?`) | `200` (`{"respuesta": "..."}`) |

**Piloto de fase 7 (aislado del endpoint).** Desde `backend/`, ejecutar
`python -B -m unittest discover -s tests -p test_manual_chat.py -v`.
La prueba usa pasajes ficticios y un sustituto determinista del modelo:
verifica la selección de un pasaje con su fuente, la respuesta sin respaldo
documental y la orientación por reglas cuando el modelo no responde. El
sustituto de reglas solo confirma que se delega a esa función. No requiere
Docker, PostgreSQL ni Ollama; no consulta folios ni cambia el chat en producción.
Quedan pendientes la conexión a manuales oficiales verificados, la integración
con el endpoint y la evaluación de recuperación y respuestas con el modelo real.

---

## 6. Módulos base y contratos pendientes

| Módulo | Endpoint existente | Respuesta actual | Fase de implementación |
|--------|-------------------|------------------|------------------------|
| **Firma electrónica** | `GET /api/firma/estado` | `{"modulo": "firma", "estado": "pendiente_fase_8"}` | Fase 8 (`feat/fase-8-firma-electronica`) |
| **Calendario** | `GET /api/calendario/estado` | `{"modulo": "calendario", "estado": "pendiente_fase_9"}` | Fase 9 (`feat/fase-9-calendario-citas`) |

### Endpoints que el frontend ya consulta con fallback

El cliente React realiza llamadas preparatorias a rutas que se completarán en fases posteriores; mientras devuelvan `404`, el frontend aplica su respaldo configurado:

| Llamada desde frontend | Componente | Comportamiento actual de respaldo | Fase objetivo |
|------------------------|------------|-----------------------------------|---------------|
| `GET /api/solicitudes/estadisticas` | `Inicio.jsx` | Recalcula totales desde `GET /api/solicitudes` | Fase 10 |
| `GET /api/areas` | `Secretarias.jsx` | Muestra `AREAS_DEFAULT` (`frontend/src/constants.js`) | Fase 10 |
| `GET /api/calendario` | `Calendario.jsx` | Muestra eventos de ejemplo del mes en curso | Fase 9 |
