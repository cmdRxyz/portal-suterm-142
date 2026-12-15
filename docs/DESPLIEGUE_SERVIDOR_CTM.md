# Plan de Despliegue en Servidor CTM e Integración Total (Pre-Go-Live)

> **Estado:** Preparado y en espera de acceso al servidor oficial de CTM. Las **Fases 1 a 10** ya están integradas en `main`; la **Fase 11** (`feat/fase-11-despliegue-produccion`) se ejecutará directamente con las especificaciones reales del servidor antes de abrir el portal a producción.

---

## 1. Requisitos previos en el servidor CTM

Antes de iniciar la Fase 11, confirmar y registrar:

- [ ] **Hardware del servidor:** CPU, RAM disponible y GPU/VRAM (actualizar en [instructions.md](instructions.md#L7-L10) para confirmar modelos de Ollama).
- [ ] **Red y dominio:** dominio/subdominio oficial, certificado TLS (HTTPS) y puertos permitidos (`80`/`443` expuestos; `5432`, `8000` y `11434` solo en red interna/localhost).
- [ ] **Software base:** Docker + Docker Compose, Python 3.12+, Node.js 20+, Ollama instalado con `qwen3-embedding` y `qwen3:0.6b` (o modelo superior si la VRAM del servidor lo permite).
  - Bootstrap automatizado disponible en [requirements.txt](../requirements.txt) (dependencias Python `pip`), [scripts/setup-server.ps1](../scripts/setup-server.ps1) (Windows con Scoop/Winget) y [scripts/setup-server.sh](../scripts/setup-server.sh) (Linux Debian/Ubuntu).
- [ ] **Manuales oficiales:** archivos definitivos (`.pdf`/`.txt`) que sustituirán al manual sintético de pruebas (`ManualCTM.pdf`) en la biblioteca (`tipo="manual"`).

---

## 2. Procesos de despliegue a ejecutar en el servidor (Fase 11)

### 2.1 Variables de entorno y secretos productivos

Generar `.env` en el servidor a partir de [.env.example](../.env.example) sin reutilizar valores de desarrollo:

| Variable | Requisito en servidor CTM |
|----------|---------------------------|
| `DATABASE_URL` | Credenciales robustas de PostgreSQL 16 (sin contraseña por defecto) |
| `JWT_SECRET` | Secreto aleatorio de al menos 32 bytes |
| `SIGNATURE_ENCRYPTION_KEY` | Clave independiente y respaldada de forma segura (pérdida = firmas no descifrables) |
| `STORAGE_DIR` / `SIGNATURES_DIR` | Ruta en volumen persistente con permisos restringidos y respaldo diario |
| `SEED_ADMIN_USER` / `SEED_ADMIN_PASS` | Cuenta administradora inicial; rotar contraseña tras primer ingreso |
| `OLLAMA_BASE_URL` / `OLLAMA_CHAT_MODEL` / `OLLAMA_EMBED_MODEL` / `OLLAMA_TIMEOUT` | Instancia local de Ollama en el servidor (`http://127.0.0.1:11434` o red interna Docker) |
| `CORS_ORIGINS` *(a parametrizar en Fase 11)* | Solo el origen HTTPS oficial del portal (eliminar `http://localhost:5173` en producción) |

### 2.2 Contenerización y proxy inverso (Fase 11)

1. Ampliar [docker-compose.yml](../docker-compose.yml) en `feat/fase-11-despliegue-produccion` con:
   - `db`: PostgreSQL 16 sin exponer `5432` fuera de la red interna Docker.
   - `backend`: FastAPI con Gunicorn/Uvicorn Workers, variables desde `.env` y volumen persistente para `STORAGE_DIR`.
   - `frontend`: Nginx sirviendo el build estático `frontend/dist` (`VITE_API_URL=/api`) con proxy inverso `/api/` → `backend:8000` y terminación TLS.
2. Ejecutar migraciones y semilla inicial:
   ```bash
   alembic upgrade head
   python seed.py
   ```
3. Configurar respaldo automatizado diario (`pg_dump` de `suterm142` + copia cifrada de `STORAGE_DIR` incluyendo `firmas/*.png.enc`) y validar una restauración de prueba.
4. Configurar pipeline CI/CD en GitHub Actions ejecutando `unittest` de `backend/tests` y `npm run build` + `npm run lint` de `frontend/`.

---

## 3. Plan de pruebas de integración total (Pre-Go-Live)

Ejecutar esta matriz completa en el servidor CTM **antes** de habilitar el acceso general a los agremiados. Ningún punto debe omitirse ni sustituirse por datos simulados.

### 3.1 Pruebas automatizadas

- [ ] Backend: `python -B -m unittest discover -s tests -v` (`24/24` o más pruebas aprobadas).
- [ ] Frontend: `npm run build` y `npm run lint` sin errores.
- [ ] Salud del servicio: `GET /api/salud` devuelve `{"estado": "ok"}` a través de Nginx/HTTPS.

### 3.2 Integración funcional extremo a extremo (E2E)

| # | Módulo | Escenario de prueba en servidor CTM | Criterio de aceptación |
|---|--------|-------------------------------------|------------------------|
| 1 | **Trámites, folios y persistencia** | Ejecutar el flujo de [instructions.md](instructions.md#L19-L135): crear solicitud con adjunto, consultar folio, cambiar estado en `/admin`, reiniciar el servicio backend y volver a consultar + descargar adjunto. | Folio `S142-AAAA-NNNNN`, bitácora con 2 estados tras reinicio y SHA-256 idéntico del adjunto. |
| 2 | **Firma electrónica cifrada (Fase 8)** | Registrar trámite con firma en `Tramites.jsx`; verificar en disco que existe `.png.enc` (no PNG plano); abrir `/admin`, pulsar **Ver / verificar firma** y descargar PNG. | `POST /api/firma` `201`, `GET /api/firma/{id}/verificar` devuelve `integra: true`, imagen descifrada visible y descargable solo con JWT autorizado (`403` para otra área). |
| 3 | **Calendario y citas por folio (Fase 9)** | Crear 1 evento público y 1 cita privada ligada a un folio real; consultar `/calendario` sin sesión y con sesión de distintas áreas. | Sin sesión solo se ve el evento público (`401` al consultar privado directo); con sesión autorizada se ve la cita y el folio; otra área recibe `403`. |
| 4 | **Seguridad, privacidad y métricas (Fase 10)** | Crear queja anónima y confidencial en `Buzon.jsx`; comprobar `Inicio.jsx` (`GET /api/solicitudes/estadisticas`), `Secretarias.jsx` (`GET /api/areas`), campana de notificaciones (`GET /api/notificaciones`) y consulta pública por folio. | Sin JWT: `GET /api/solicitudes` devuelve `401`, el folio público no expone `contacto` y enmascara `descripcion` confidencial. Solo `honor` y `admin` ven el expediente confidencial y sus notificaciones. |
| 5 | **Chatbot RAG + Ollama (Fase 7)** | Subir manuales oficiales reales (`tipo="manual"`). Probar: (a) pregunta cubierta por manual, (b) pregunta relacionada sin dato en el manual, (c) pregunta ajena, (d) consulta de folio sin JWT (`401`), con área ajena (`403`) y con usuario autorizado (`200`), (e) detener Ollama y validar respaldo FAQ. | Cita `Fuente: <manual>` en (a); responde sin inventar en (b) y (c); respeta permisos en (d); conserva fallback FAQ en (e). |

---

## 4. Criterio de liberación (Go / No-Go)

Se autoriza la apertura total del despliegue únicamente cuando:

- [ ] Todos los puntos de las secciones **2** y **3** estén marcados como **verificados** con evidencia (fecha, commit, folios de prueba y códigos HTTP).
- [ ] Los datos de prueba generados durante la validación pre-go-live hayan sido limpiados de la base de datos y de `STORAGE_DIR`.
- [ ] `SIGNATURE_ENCRYPTION_KEY`, `JWT_SECRET` y las credenciales de PostgreSQL estén resguardadas fuera del repositorio.
- [ ] El respaldo automático de `suterm142` y `STORAGE_DIR` haya sido probado con éxito.
- [ ] [FASES_DESARROLLO.md](FASES_DESARROLLO.md) y [README.md](../README.md) se actualicen cerrando **Fase 11** tras el merge final a `main`.
