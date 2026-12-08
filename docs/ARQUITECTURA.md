# Arquitectura del Sistema · Portal SUTERM Sección 142

El sistema utiliza una arquitectura cliente-servidor desacoplada: una **SPA en React + Vite** que se comunica vía REST/JSON y `multipart/form-data` con una **API REST en FastAPI**, respaldada por **PostgreSQL 16** mediante **SQLAlchemy** y **Alembic**, más un almacenamiento local de archivos para adjuntos y manuales.

---

## Diagrama de arquitectura de componentes

```mermaid
flowchart TB
    User["Agremiado / Personal Sindical (Navegador)"] -->|"HTTP / SPA"| FE["Frontend React 19 + Vite 8"]
    FE -->|"Axios + Bearer JWT"| CORS["FastAPI CORS Middleware"]
    CORS --> Auth["Router Auth (/api/auth)"]
    CORS --> Sol["Router Solicitudes (/api/solicitudes)"]
    CORS --> Arch["Router Archivos (/api/archivos)"]
    CORS --> Chat["Router Chat (/api/chat)"]
    CORS --> Stubs["Stubs Fase 8 y 9 (/api/firma, /api/calendario)"]

    Auth --> DB[("PostgreSQL 16 (suterm_db)")]
    Sol --> DB
    Arch --> DB
    Arch --> FS["Almacenamiento Local (./almacen)"]
```

---

## Modelo de datos (Esquema PostgreSQL)

Definido en `backend/models.py` y versionado en `backend/migrations/versions/d110871029d2_tablas_iniciales.py`.

```mermaid
erDiagram
    areas ||--o{ users : "asigna"
    areas ||--o{ solicitudes : "recibe"
    users ||--o{ solicitudes : "atiende"
    solicitudes ||--o{ estados_historial : "registra"
    solicitudes ||--o{ archivos : "adjunta"
    solicitudes ||--o{ firmas : "vincula"
    solicitudes ||--o{ eventos : "genera"

    areas {
        int id PK
        varchar nombre UK
        text descripcion
    }
    users {
        int id PK
        varchar username UK
        varchar password_hash
        varchar role
        int area_id FK
        boolean activo
        timestamptz created_at
    }
    folio_secuencias {
        int anio PK
        int ultimo_numero
    }
    solicitudes {
        int id PK
        varchar folio UK
        varchar tipo
        int area_id FK
        text descripcion
        varchar contacto
        varchar status
        boolean anonima
        boolean confidencial
        int user_id FK
        timestamptz created_at
        timestamptz updated_at
    }
    estados_historial {
        int id PK
        int solicitud_id FK
        varchar estado
        varchar responsable
        timestamptz fecha
        text comentario
    }
    archivos {
        int id PK
        int solicitud_id FK
        varchar nombre
        varchar ruta
        varchar tipo
        timestamptz created_at
    }
    firmas {
        int id PK
        int solicitud_id FK
        varchar imagen_path
        varchar hash_sha256
        timestamptz firmado_en
        varchar ip
    }
    eventos {
        int id PK
        varchar titulo
        varchar tipo
        timestamptz fecha_inicio
        timestamptz fecha_fin
        int solicitud_id FK
        boolean publico
    }
```

---

## Flujos críticos del diseño

### 1. Generación atómica de folios (`S142-YYYY-NNNNN`)
En lugar de contar filas en `solicitudes` (propenso a colisiones bajo concurrencia), `backend/routers/solicitudes.py` implementa la función `_siguiente_folio(db)` usando la tabla `folio_secuencias`:

1. Obtiene el año UTC actual.
2. Ejecuta un `INSERT ... ON CONFLICT (anio) DO UPDATE SET ultimo_numero = ultimo_numero + 1 RETURNING ultimo_numero` de PostgreSQL.
3. Formatea el resultado como `S142-{anio}-{secuencia:05d}` dentro de la misma transacción que inserta la solicitud y su primer registro en `estados_historial`.

### 2. Ciclo de vida de estados de una solicitud
Los estados reconocidos en el frontend (`frontend/src/constants.js`) y persistidos en `solicitudes.status` + `estados_historial` son:

| Orden | Estado | Significado operativo |
|-------|--------|-----------------------|
| 1 | `Recibido` | Estado inicial automático al crear la solicitud |
| 2 | `En revisión` | Toma de conocimiento por secretaría o comité |
| 3 | `En gestión` | Trámite activo en seguimiento |
| 4 | `Requiere información` | Solicitud pausada esperando datos del promovente |
| 5 | `Turnado` | Canalizado a otra área o instancia competente |
| 6 | `Resuelto` | Atención concluida |
| 7 | `Archivado` | Cierre administrativo del expediente |

### 3. Seguridad y autenticación actual
- **Hashing de contraseñas:** `passlib.context.CryptContext(schemes=["bcrypt"])`.
- **Tokens:** JWT `HS256` firmados con `JWT_SECRET`, incluyendo `sub` (username), `role` (`admin`, `secretaria`, `comite`, `honor`) y `area_id`.
- **Almacenamiento de archivos:** Se sanitiza el nombre con `os.path.basename` y se antepone `uuid.uuid4()` para impedir sobrescrituras o path traversal básico.
- **Brechas conocidas (cubiertas en Fase 10):** Actualmente `GET /api/solicitudes` y `GET /api/solicitudes/{id}` no exigen JWT y no filtran registros con `confidencial=True` ni restringen por `area_id`; asimismo `PUT`/`PATCH`/`DELETE` validan usuario autenticado pero aún no validan rol/área específica.

---

## Siguiente paso

Revisa [API_REFERENCIA.md](API_REFERENCIA.md) para consultar cada endpoint, parámetro y esquema JSON disponible.
