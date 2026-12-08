# Guía del Frontend · React + Vite

La interfaz de usuario es una aplicación de una sola página (**SPA**) construida con **React 19**, **Vite 8**, **React Router DOM 7**, **Axios** y **FullCalendar**, tomando como referencia visual el boceto `frontend/portal_suterm_seccion142_v2_visual.html`.

---

## Mapa de rutas y componentes

Definido en `frontend/src/App.jsx` y `frontend/src/components/Nav.jsx`:

| Ruta | Componente | Acceso | Propósito |
|------|------------|--------|-----------|
| `/inicio` | `Inicio.jsx` + `ConsultaFolio.jsx` | Público | Hero, accesos rápidos, estadísticas, avisos y consulta por folio |
| `/tramites` | `Tramites.jsx` + `SignatureModal.jsx` | Público | Registro de solicitudes, adjunto de archivos y captura visual de firma |
| `/buzon` | `Buzon.jsx` | Público | Envío de sugerencias, quejas, reportes o reconocimientos (anónimo opcional) |
| `/biblioteca` | `Biblioteca.jsx` | Público | Búsqueda y descarga de manuales (`tipo=manual`) o catálogo demostrativo |
| `/secretarias` | `Secretarias.jsx` | Público | Directorio de las 8 áreas sindicales |
| `/calendario` | `Calendario.jsx` | Público | Vista mensual en español con FullCalendar (`dayGridMonth`) |
| `/admin` | `Admin.jsx` (vía `RutaPrivada.jsx`) | Rol `admin` | Panel de trabajo para filtrar solicitudes y cambiar su estado |

---

## Cliente HTTP y manejo de sesión

### Interceptor Axios (`frontend/src/api.js`)
- Configura `baseURL` a partir de `import.meta.env.VITE_API_URL` (por defecto `http://localhost:8000/api`).
- Inyecta automáticamente `Authorization: Bearer <token>` si existe `token` en `localStorage`.

### Sesión en el cliente (`App.jsx` y `RutaPrivada.jsx`)
- Al cargar la aplicación, `readInitialUser()` decodifica el payload Base64 del JWT guardado en `localStorage`, verifica su expiración (`exp * 1000 < Date.now()`) y reconstruye `{ username, role, area_id }`.
- `Header.jsx` gestiona los modales de inicio de sesión (`/api/auth/login`), registro (`/api/auth/registro`) y cierre de sesión.
- `RutaPrivada.jsx` valida la existencia del token y la pertenencia a `roles={['admin']}` para habilitar `/admin`.

---

## Fallbacks demostrativos incorporados

El frontend está diseñado para seguir siendo navegable incluso si algunos módulos futuros del backend aún no están implementados:

| Componente | Dato / Servicio esperado | Respaldo cuando no hay respuesta |
|------------|--------------------------|----------------------------------|
| `Inicio.jsx` | `GET /api/solicitudes/estadisticas` | Recalcula contadores desde `GET /api/solicitudes` (o muestra `0`) |
| `Secretarias.jsx` | `GET /api/areas` | Carga `AREAS_DEFAULT` desde `frontend/src/constants.js` |
| `Biblioteca.jsx` | `GET /api/archivos?tipo=manual` | Muestra `SAMPLE_DOCS` desde `frontend/src/constants.js` |
| `Calendario.jsx` | `GET /api/calendario` | Genera 5 eventos demostrativos en el mes actual |
| `ChatWidget.jsx` | `POST /api/chat` | Responde con `localBotReply()` en el navegador |
| `Tramites.jsx` | Firma en canvas (`SignatureModal.jsx`) | Captura el trazo en PNG base64 y muestra vista previa (envío al servidor reservado para Fase 8) |

---

## Scripts de desarrollo (`frontend/package.json`)

| Comando | Herramienta | Propósito |
|---------|-------------|-----------|
| `npm run dev` | Vite | Servidor de desarrollo con HMR en `http://localhost:5173` |
| `npm run build` | Vite | Empaquetado de producción en `frontend/dist/` |
| `npm run lint` | Oxlint | Análisis estático del código fuente JS/JSX |
| `npm run preview` | Vite | Previsualización local del build de producción |
