# Fases de Desarrollo · Portal SUTERM Sección 142

El proyecto **Portal SUTERM Sección 142** sigue una arquitectura evolutiva por fases. Las **Fases 1 a 6** constituyen el núcleo funcional implementado en la rama principal (`main`), mientras que las **Fases 7 a 11** representan las integraciones futuras preparadas en ramas independientes para su desarrollo progresivo sin comprometer la estabilidad actual.

---

## Hoja de ruta visual

```mermaid
flowchart LR
    F1["Fase 1: Infraestructura y BD (Completada)"] --> F2["Fase 2: Auth JWT y Roles (Completada)"]
    F2 --> F3["Fase 3: Solicitudes y Folios (Completada)"]
    F3 --> F4["Fase 4: Archivos y Biblioteca (Completada)"]
    F4 --> F5["Fase 5: Frontend React SPA (Completada)"]
    F5 --> F6["Fase 6: Chatbot Nivel 1 (Completada)"]
    F6 --> F7["Fase 7: Chatbot Inteligente RAG (Branch)"]
    F6 --> F8["Fase 8: Firma Electronica (Completada)"]
    F6 --> F9["Fase 9: Calendario y Citas (Branch)"]
    F7 --> F10["Fase 10: Seguridad y Privacidad (Branch)"]
    F8 --> F10
    F9 --> F10
    F10 --> F11["Fase 11: Despliegue Produccion (Branch)"]
```

---

## Resumen ejecutivo por fase

| Fase | Nombre | Estado | Rama Git | Evidencia principal en código |
|------|--------|--------|----------|-------------------------------|
| **Fase 1** | Infraestructura, PostgreSQL y Esquema Base | ✅ Completada | `main` | `docker-compose.yml`, `backend/models.py`, `backend/migrations/`, `backend/seed.py` |
| **Fase 2** | API Base, Autenticación JWT y Roles | ✅ Completada | `main` | `backend/main.py`, `backend/routers/auth.py`, `backend/schemas.py` |
| **Fase 3** | Solicitudes, Folios Transaccionales y Bitácora | ✅ Completada | `main` | `backend/routers/solicitudes.py` |
| **Fase 4** | Almacenamiento de Archivos y Biblioteca Digital | ✅ Completada | `main` | `backend/routers/archivos.py` |
| **Fase 5** | Frontend React + Vite y Vistas Modulares | ✅ Completada | `main` | `frontend/src/App.jsx`, `frontend/src/components/*` |
| **Fase 6** | Chatbot Nivel 1 (Motor de Reglas FAQ) | ✅ Completada | `main` | `backend/routers/chat.py`, `frontend/src/components/ChatWidget.jsx` |
| **Fase 7** | Asistente Virtual Inteligente (LLM + RAG) | 🟡 En progreso | `feat/fase-7-chatbot-rag` | `backend/routers/chat.py`, `backend/manual_chat.py`, `backend/manual_loader.py`, `backend/ollama_client.py`, `ChatWidget.jsx` |
| **Fase 8** | Firma Electrónica Persistente y Cifrada | ✅ Completada | `feat/fase-8-firma-electronica` | `backend/routers/firma.py`, `backend/signature_crypto.py`, `backend/tests/test_firma.py`, `SignatureModal.jsx`, `Tramites.jsx`, `Admin.jsx` |
| **Fase 9** | Calendario Compartido y Citas por Folio | 🟡 Planificada | `feat/fase-9-calendario-citas` | Stub `backend/routers/calendario.py`, tabla `eventos`, `Calendario.jsx` |
| **Fase 10** | Privacidad, Permisos por Área, Métricas y Alertas | 🟡 Planificada | `feat/fase-10-seguridad-privacidad-roles` | Endpoints faltantes en `Inicio.jsx`, `Secretarias.jsx`, `Admin.jsx`, `Buzon.jsx`, `Header.jsx` |
| **Fase 11** | Contenerización Completa y Despliegue en Producción | 🟡 Planificada | `feat/fase-11-despliegue-produccion` | Nota en `docker-compose.yml` y orígenes CORS en `backend/main.py` |

---

## Detalle de fases completadas (`main`)

### Fase 1 — Infraestructura, PostgreSQL y Esquema Base
- **Objetivo:** Establecer la base de datos relacional, migraciones versionadas y datos semilla sindicales.
- **Implementación actual:**
  - Servicio PostgreSQL 16 en `docker-compose.yml` (`container_name: suterm_db`, base `suterm142`, puerto `5432`, volumen `pgdata`).
  - Configuración de SQLAlchemy en `backend/database.py` con sesión `SessionLocal` y dependencia `get_db()`.
  - Modelado relacional de 8 tablas en `backend/models.py`: `areas`, `users`, `folio_secuencias`, `solicitudes`, `estados_historial`, `archivos`, `firmas`, `eventos`.
  - Migración inicial Alembic (`backend/migrations/versions/d110871029d2_tablas_iniciales.py`).
  - Script idempotente `backend/seed.py` que registra las **8 áreas sindicales** (7 secretarías + Comité de Honor y Justicia) y el usuario administrador inicial.

### Fase 2 — API Base, Autenticación JWT y Roles
- **Objetivo:** Exponer la aplicación FastAPI con CORS configurado para desarrollo y control de acceso basado en tokens JWT.
- **Implementación actual:**
  - Punto de entrada `backend/main.py` (`title="SUTERM 142 API"`), CORS para `http://localhost:5173` y endpoint de monitoreo `GET /api/salud`.
  - Módulo `backend/routers/auth.py` con hashing `bcrypt` (`passlib`) y tokens JWT `HS256` (`python-jose`, expiración configurable mediante `ACCESS_TOKEN_EXPIRE_MINUTES`, por defecto `480` minutos).
  - Endpoints `POST /api/auth/login` y `POST /api/auth/registro` (restringido a roles públicos `secretaria`, `comite`, `honor`; bloquea la creación pública de `admin`).
  - Dependencia `get_current_user` para proteger rutas privadas mediante encabezado `Authorization: Bearer <token>`.

### Fase 3 — Solicitudes, Folios Transaccionales y Bitácora
- **Objetivo:** Permitir el registro de trámites y mensajes de buzón con generación atómica de folios y trazabilidad de estados.
- **Implementación actual:**
  - Generación atómica de folios `S142-YYYY-NNNNN` mediante `pg_insert(FolioSecuencia).on_conflict_do_update(...).returning(...)` en `backend/routers/solicitudes.py`, evitando condiciones de carrera y conteos completos de tabla.
  - Creación automática del primer registro en `estados_historial` (`estado="Recibido"`, `responsable="Sistema"`).
  - Endpoints CRUD completos: `POST /api/solicitudes`, `GET /api/solicitudes` (filtros `area_id`, `status`, `tipo`), `GET /api/solicitudes/folio/{folio}`, `GET /api/solicitudes/{solicitud_id}`, `PUT /api/solicitudes/{solicitud_id}`, `PATCH /api/solicitudes/{solicitud_id}/estado` y `DELETE /api/solicitudes/{solicitud_id}`.

### Fase 4 — Almacenamiento de Archivos y Biblioteca Digital
- **Objetivo:** Soportar adjuntos en trámites y descarga de manuales oficiales en la biblioteca digital.
- **Implementación actual:**
  - Módulo `backend/routers/archivos.py` con almacenamiento en carpeta local configurable (`STORAGE_DIR`, por defecto `./almacen`) y prefijo `uuid.uuid4()` para evitar colisiones de nombres.
  - Endpoints `POST /api/archivos/subir`, `GET /api/archivos` (filtros por `tipo` y `solicitud_id`) y `GET /api/archivos/{archivo_id}/descargar` vía `FileResponse`.

### Fase 5 — Frontend React + Vite y Vistas Modulares
- **Objetivo:** Evolucionar el prototipo visual HTML (`frontend/portal_suterm_seccion142_v2_visual.html`) hacia una SPA modular conectada al backend.
- **Implementación actual:**
  - Aplicación React 19 + Vite 8 + React Router 7 (`frontend/src/App.jsx`) con cliente Axios centralizado e interceptor Bearer JWT (`frontend/src/api.js`).
  - Vistas operativas: `Inicio` (con `ConsultaFolio` y tarjetas de métricas), `Tramites` (con adjunto de archivo y captura visual de firma), `Buzon` (con opción anónima), `Biblioteca` (búsqueda y descarga), `Secretarias` (8 áreas), `Calendario` (FullCalendar mensual en español) y `Admin` (protegido por `RutaPrivada` y con vista demostrativa).
  - Modales de inicio de sesión y registro público en `Header.jsx`.

### Fase 6 — Chatbot Nivel 1 (Motor de Reglas FAQ)
- **Objetivo:** Ofrecer asistencia inmediata al usuario sobre el uso del portal.
- **Implementación actual:**
  - Endpoint `POST /api/chat` en `backend/routers/chat.py` con 10 reglas de coincidencia por palabras clave sobre folios, trámites, firma, calendario, buzón, biblioteca, secretarías, archivos y anonimato.
  - Componente flotante `ChatWidget.jsx` con chips de acceso rápido y respaldo automático mediante motor de reglas local (`localBotReply`) si el backend no responde.

---

## Detalle de fases futuras (Ramas de integración)

### Fase 7 — Asistente Virtual Inteligente (LLM + RAG)
- **Rama:** `feat/fase-7-chatbot-rag`
- **Alcance técnico:**
  - Conectar `POST /api/chat` con un motor de recuperación aumentada (RAG) indexando los documentos oficiales cargados en la tabla `archivos` (`tipo="manual"`).
  - Permitir consultas contextuales sobre un `folio` específico respetando autenticación y permisos (el campo `folio` ya existe en el esquema `Mensaje` de `backend/routers/chat.py`).
  - Reemplazar las respuestas demostrativas en `ChatWidget.jsx` y mantener el motor de reglas como fallback resiliente.

### Fase 8 — Firma Electrónica Persistente y Cifrada
- **Rama:** `feat/fase-8-firma-electronica`
- **Alcance técnico:**
  - Implementar los endpoints reales en `backend/routers/firma.py` (actualmente solo expone `GET /api/firma/estado` con `pendiente_fase_8`).
  - Recibir la firma capturada desde `SignatureModal.jsx` / `Tramites.jsx` (imagen PNG en base64 o multipart), almacenarla de forma segura, calcular y guardar `hash_sha256`, `firmado_en` e `ip` en la tabla `firmas` (ya migrada en `models.py`).
  - Permitir verificación de integridad y descarga/visualización controlada desde el panel administrativo.

### Fase 9 — Calendario Compartido y Citas Ligadas a Folios
- **Rama:** `feat/fase-9-calendario-citas`
- **Alcance técnico:**
  - Implementar endpoints CRUD en `backend/routers/calendario.py` (actualmente solo expone `GET /api/calendario/estado` con `pendiente_fase_9`), incluyendo `GET /api/calendario` que ya intenta consumir `Calendario.jsx`.
  - Conectar con la tabla `eventos` (`titulo`, `tipo`, `fecha_inicio`, `fecha_fin`, `solicitud_id`, `publico`) para mostrar eventos públicos a todos los usuarios y citas/sesiones privadas a usuarios autenticados.
  - Habilitar creación de citas vinculadas a un folio desde `Calendario.jsx` o `Admin.jsx`.

### Fase 10 — Seguridad Avanzada, Privacidad, Métricas y Notificaciones
- **Rama:** `feat/fase-10-seguridad-privacidad-roles`
- **Alcance técnico:**
  - Implementar `GET /api/solicitudes/estadisticas` (ya consultado por `Inicio.jsx`) y `GET /api/areas` (ya consultado por `Secretarias.jsx`).
  - Aplicar aislamiento por `area_id` y manejo estricto del campo `confidencial` en `Solicitud` para el rol `honor` (Comité de Honor y Justicia) y cada secretaría.
  - Restringir `GET /api/solicitudes` y `GET /api/solicitudes/{solicitud_id}` con autenticación obligatoria según rol, manteniendo la consulta pública acotada solo por folio y sin exponer datos personales sensibles.
  - Reemplazar las notificaciones demostrativas de `Header.jsx` por notificaciones reales desde backend, añadir avisos de privacidad en `Buzon.jsx` y evaluar integración con Keycloak o renovación/revocación de JWT.

### Fase 11 — Contenerización Completa y Despliegue en Producción
- **Rama:** `feat/fase-11-despliegue-produccion`
- **Alcance técnico:**
  - Ampliar `docker-compose.yml` con servicios de backend (FastAPI + Uvicorn/Gunicorn), frontend (Nginx sirviendo el build de Vite y proxy inverso `/api`) y almacenamiento de objetos (S3/MinIO) o respaldo de volúmenes.
  - Parametrizar `allow_origins` en `backend/main.py` mediante variables de entorno, añadir suite de pruebas automatizadas (`pytest` + pruebas frontend) y configurar pipelines CI/CD en GitHub Actions.

---

## Criterios de calidad para avanzar de fase

- [ ] Toda nueva fase parte desde `main` mediante su rama `feat/fase-*` dedicada.
- [ ] Cualquier cambio de esquema de base de datos incluye su migración Alembic reversible (`upgrade` y `downgrade`).
- [ ] Los nuevos endpoints quedan documentados en [API_REFERENCIA.md](API_REFERENCIA.md) y validados con pruebas automatizadas.
- [ ] Al cerrar una fase, se actualiza la tabla de estado en este documento y en el `README.md` principal.
