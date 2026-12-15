# Guía de Instalación y Despliegue Local

Sigue esta guía para levantar el entorno completo de desarrollo (**PostgreSQL 16 + Backend FastAPI + Frontend React/Vite**) en menos de 5 minutos.

---

## Prerrequisitos

- **Docker** y **Docker Compose** (para la base de datos PostgreSQL 16)
- **Python 3.12+**
- **Node.js 20+** y **npm**

---

## 1. Variables de entorno

Copia la plantilla `.env.example` en la raíz del proyecto hacia `.env` (archivo ignorado por Git):

```bash
cp .env.example .env
```

Variables definidas en `.env.example` y utilizadas por el backend:

| Variable | Valor por defecto en ejemplo | Uso |
|----------|------------------------------|-----|
| `DATABASE_URL` | `postgresql://suterm:cambia-esta-clave@localhost:5432/suterm142` | Cadena de conexión PostgreSQL |
| `JWT_SECRET` | `cambia-este-secreto-jwt` | Clave de firma HS256 para tokens JWT |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `480` (opcional) | Vigencia del JWT en minutos |
| `STORAGE_DIR` | `./almacen` (opcional) | Carpeta de archivos subidos |
| `SEED_ADMIN_USER` | `admin` (opcional) | Usuario administrador creado por `seed.py` |
| `SEED_ADMIN_PASS` | `SUTERM142Admin!` (opcional) | Contraseña inicial del administrador |

En `frontend/`, opcionalmente puedes definir `VITE_API_URL` (por defecto apunta a `http://localhost:8000/api`).

---

## 2. Base de datos PostgreSQL (Docker)

```bash
docker compose up -d
```

Esto inicia el contenedor `suterm_db` (`postgres:16`) escuchando en el puerto `5432` con volumen persistente `pgdata`.

---

## 3. Backend (FastAPI + Alembic + Seed)

Desde la carpeta `backend/`:

```bash
cd backend
python -m venv .venv
# En Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# En Linux/macOS:
# source .venv/bin/activate

pip install -r requirements.txt
alembic upgrade head
python seed.py
uvicorn main:app --reload --port 8000
```

Al finalizar:
- API activa en `http://localhost:8000`
- Documentación Swagger en `http://localhost:8000/docs`
- Healthcheck en `http://localhost:8000/api/salud`
- Las **8 áreas sindicales** y el usuario administrador inicial quedan cargados en PostgreSQL.

---

## 4. Frontend (React + Vite)

En una segunda terminal, desde `frontend/`:

```bash
cd frontend
npm install
npm run dev
```

El portal estará disponible en `http://localhost:5173`.

---

## Lista de verificación de arranque

- [ ] Contenedor `suterm_db` en estado `Up` (`docker ps`)
- [ ] `alembic upgrade head` aplicado sin errores
- [ ] `python seed.py` ejecutado (`Áreas registradas: 8`)
- [ ] `GET http://localhost:8000/api/salud` devuelve `{"estado": "ok"}`
- [ ] `npm run lint` pasa sin errores en `frontend/`

---

## Notas de endurecimiento antes de producción (Fase 11)

> Para el procedimiento completo en el servidor oficial de CTM y la matriz de pruebas de integración total previa a la apertura, consulta [DESPLIEGUE_SERVIDOR_CTM.md](DESPLIEGUE_SERVIDOR_CTM.md).

1. Cambia `POSTGRES_PASSWORD`, `JWT_SECRET`, `SIGNATURE_ENCRYPTION_KEY` y `SEED_ADMIN_PASS` por secretos robustos.
2. Restringe `allow_origins` en `backend/main.py` al dominio productivo con HTTPS.
3. Coloca almacenamiento persistente/respaldado para `STORAGE_DIR` (incluyendo `firmas/*.png.enc`) y la base de datos `pgdata`.
4. Ejecuta la matriz completa de pruebas pre-go-live antes de habilitar el acceso general.
