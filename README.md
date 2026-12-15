<div align="center">

# ⚡ Portal Sindical SUTERM · Sección 142

**Plataforma digital de atención, gestión de trámites con folio transaccional, biblioteca documental y comunicación sindical.**

[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PostgreSQL 16](https://img.shields.io/badge/PostgreSQL_16-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-D71F00?style=for-the-badge&logo=sqlalchemy&logoColor=white)](https://www.sqlalchemy.org/)
[![Alembic](https://img.shields.io/badge/Alembic-6BA539?style=for-the-badge&logo=alembic&logoColor=white)](https://alembic.sqlalchemy.org/)
[![React 19](https://img.shields.io/badge/React_19-61DAFB?style=for-the-badge&logo=react&logoColor=111827)](https://react.dev/)
[![Vite 8](https://img.shields.io/badge/Vite_8-646CFF?style=for-the-badge&logo=vite&logoColor=white)](https://vite.dev/)
[![License: Proprietary](https://img.shields.io/badge/License-Propiedad_Intelectual_Individual-b91c1c?style=for-the-badge)](LICENSE)

[Fases de Desarrollo](docs/FASES_DESARROLLO.md) · [Documentación Completa](docs/README.md) · [Arquitectura](docs/ARQUITECTURA.md) · [API Reference](docs/API_REFERENCIA.md) · [Instalación](docs/INSTALACION_DESPLIEGUE.md)

</div>

---

## ¿Qué resuelve este proyecto?

El **Portal SUTERM · Sección 142** centraliza la atención sindical en una sola aplicación web moderna: permite registrar solicitudes y mensajes de buzón con **folios atómicos anuales (`S142-YYYY-NNNNN`)**, consultar su historial de seguimiento, descargar manuales oficiales, visualizar eventos sindicales y administrar expedientes por secretaría.

- **Estado actual (`main`):** Fases **1 a 10** implementadas y operativas (PostgreSQL + Alembic, JWT/roles, solicitudes/folios, biblioteca, SPA React, Chatbot RAG con Ollama, Firma Electrónica cifrada, Calendario/citas por folio, aislamiento por área/confidencialidad, métricas y notificaciones).
- **Próxima integración:** **Fase 11** en `feat/fase-11-despliegue-produccion` (Docker multi-servicio, Nginx, respaldo de volúmenes y CI/CD).

---

## Capturas de pantalla del portal

Capturas reales ejecutadas en vivo contra **PostgreSQL 16 + FastAPI + React/Vite** con datos sintéticos de demostración:

### Inicio, métricas en tiempo real y consulta de folio
![Inicio del Portal SUTERM 142](docs/screenshots/01-inicio.png)

### Registro de trámites con adjunto y firma electrónica cifrada
![Registro de trámites](docs/screenshots/02-tramites.png)

### Calendario compartido y citas ligadas a folios
![Calendario de actividades y citas](docs/screenshots/03-calendario.png)

### Biblioteca digital (manuales oficiales) y Directorio de secretarías
| Biblioteca digital | Directorio de las ocho áreas |
|--------------------|------------------------------|
| ![Biblioteca digital](docs/screenshots/04-biblioteca.png) | ![Directorio de secretarías](docs/screenshots/05-secretarias.png) |

---

## Documentación del proyecto

| Documento | Contenido |
|-----------|-----------|
| [docs/README.md](docs/README.md) | Índice maestro de documentación por rol |
| [docs/FASES_DESARROLLO.md](docs/FASES_DESARROLLO.md) | Documento completo de las **11 fases de desarrollo** (estado actual y roadmap) |
| [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md) | Arquitectura cliente-servidor, modelo ER (8 tablas) y flujos críticos |
| [docs/API_REFERENCIA.md](docs/API_REFERENCIA.md) | Contratos REST de FastAPI, esquemas Pydantic, JWT y endpoints pendientes |
| [docs/FRONTEND_GUIA.md](docs/FRONTEND_GUIA.md) | Rutas React Router, componentes, cliente Axios y fallbacks demostrativos |
| [docs/INSTALACION_DESPLIEGUE.md](docs/INSTALACION_DESPLIEGUE.md) | Guía paso a paso de arranque local y checklist de endurecimiento |
| [docs/RAMAS_Y_CONTRIBUCION.md](docs/RAMAS_Y_CONTRIBUCION.md) | Estrategia de ramas `feat/fase-*`, Conventional Commits y flujo de PRs |

---

## Arquitectura general

```mermaid
flowchart LR
    Cliente["Navegador (React 19 + Vite 8)"] -->|"HTTP / JSON + JWT"| API["FastAPI (SUTERM 142 API)"]
    API -->|"SQLAlchemy + Alembic"| PG[("PostgreSQL 16 (suterm_db)")]
    API -->|"Upload / FileResponse"| FS["Almacenamiento Local (./almacen)"]
```

---

## Estado por módulo

| Módulo | Estado | Implementación | Rama |
|--------|--------|----------------|------|
| **Base de datos y migraciones** | ✅ Operativo | 8 tablas en PostgreSQL 16, Alembic y `seed.py` (8 áreas + `admin`) | `main` |
| **Autenticación JWT y roles** | ✅ Operativo | Login, registro (`secretaria`, `comite`, `honor`), hashing `bcrypt` | `main` |
| **Solicitudes y folios atómicos** | ✅ Operativo | Secuencia anual `S142-YYYY-NNNNN`, CRUD y bitácora `estados_historial` | `main` |
| **Archivos y Biblioteca Digital** | ✅ Operativo | Subida multipart, filtrado por `tipo` y descarga directa | `main` |
| **Portal SPA React** | ✅ Operativo | 7 rutas, panel `/admin` protegido, consulta de folio y FullCalendar | `main` |
| **Chatbot Nivel 1 (Reglas)** | ✅ Operativo | Endpoint `/api/chat` con 10 reglas FAQ y fallback local | `main` |
| **Chatbot Nivel 2 (LLM + RAG)** | ✅ Operativo | RAG sobre manuales (`tipo="manual"`) y consulta autorizada de folios con Ollama + fallback FAQ | `main` |
| **Firma Electrónica Cifrada** | ✅ Operativo | Cifrado Fernet en reposo, SHA-256, fecha/hora, IP, verificación y visor en `/admin` | `main` |
| **Calendario Compartido y Citas** | ✅ Operativo | CRUD en tabla `eventos`, visibilidad público/privado y citas ligadas a folios | `main` |
| **Seguridad, Privacidad y Métricas** | ✅ Operativo | `/api/areas`, `/api/solicitudes/estadisticas`, `/api/notificaciones`, aislamiento por área/rol y confidencialidad | `main` |
| **Despliegue Productivo** | 🟡 Pendiente | Docker multi-servicio, Nginx, S3/MinIO y CI/CD | `feat/fase-11-despliegue-produccion` |

---

## Arranque rápido (Quick Start)

> Para la guía detallada de variables de entorno, migraciones y verificación, consulta [docs/INSTALACION_DESPLIEGUE.md](docs/INSTALACION_DESPLIEGUE.md).

### 1. Configurar entorno y levantar PostgreSQL

```bash
cp .env.example .env
docker compose up -d
```

### 2. Iniciar Backend (FastAPI)

```bash
cd backend
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate

pip install -r requirements.txt
alembic upgrade head
python seed.py
uvicorn main:app --reload --port 8000
```

- API disponible en `http://localhost:8000` · Swagger UI en `http://localhost:8000/docs`

### 3. Iniciar Frontend (React + Vite)

```bash
cd frontend
npm install
npm run dev
```

- Portal disponible en `http://localhost:5173`

---

## Estructura del repositorio

```text
portal-suterm-142/
├── backend/
│   ├── migrations/              # Migraciones Alembic (esquema inicial)
│   ├── routers/                 # auth, solicitudes, archivos, chat, firma (stub), calendario (stub)
│   ├── database.py              # Conexión SQLAlchemy y sesión get_db
│   ├── main.py                  # App FastAPI, CORS y /api/salud
│   ├── models.py                # 8 modelos ORM (areas, users, solicitudes, firmas, eventos, etc.)
│   ├── schemas.py               # Contratos Pydantic v2
│   ├── seed.py                  # Carga idempotente de las 8 áreas y usuario admin
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/          # Inicio, Tramites, Buzon, Biblioteca, Secretarias, Calendario, Admin, ChatWidget, SignatureModal
│   │   ├── App.jsx              # Enrutador SPA y restauración de sesión JWT
│   │   ├── api.js               # Cliente Axios con interceptor Authorization Bearer
│   │   └── constants.js         # Catálogo base de 8 áreas, 7 estados y documentos de muestra
│   ├── portal_suterm_seccion142_v2_visual.html
│   └── package.json
├── docs/                        # Documentación integral y fases de desarrollo
├── docker-compose.yml           # PostgreSQL 16 (suterm_db)
├── .env.example                 # Plantilla de variables de entorno
├── LICENSE                      # Licencia Propietaria de Propiedad Intelectual Individual
└── README.md
```

---

## Ramas de futuras integraciones

Cada actualización futura respecto al estado actual en `main` cuenta con su propia rama lista para trabajar mediante Pull Requests:

| Rama | Objetivo |
|------|----------|
| `feat/fase-7-chatbot-rag` | Asistente virtual Nivel 2 conectado a manuales y expedientes (LLM + RAG) |
| `feat/fase-8-firma-electronica` | Almacenamiento, hash SHA-256 y verificación de firmas electrónicas |
| `feat/fase-9-calendario-citas` | Gestión de eventos públicos/privados y citas ligadas a folios |
| `feat/fase-10-seguridad-privacidad-roles` | Endpoints `/areas` y `/estadisticas`, permisos por área, confidencialidad y notificaciones |
| `feat/fase-11-despliegue-produccion` | Contenerización backend/frontend, Nginx, CI/CD y endurecimiento |

---

## Licencia y propiedad intelectual

Este proyecto y todo su contenido (código fuente, arquitectura, diseño de datos, interfaces y documentación) están protegidos bajo una **Licencia Propietaria de Propiedad Intelectual Individual (Todos los derechos reservados)**.

- **Titular:** Ing. Apolo Reynoso (`apoloreyru@gmail.com`)
- Consulta el texto legal completo en [LICENSE](LICENSE).
