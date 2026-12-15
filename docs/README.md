# Centro de Documentación · Portal SUTERM Sección 142

> **Documentación técnica integral** del **Portal Sindical de Atención, Gestión y Comunicación (SUTERM · Sección 142)**. Aquí encontrarás el mapa completo de fases de desarrollo, arquitectura, contratos de API, guía del frontend, despliegue local y estrategia de ramas para futuras integraciones.

---

## Ruta rápida por perfil

| Si necesitas… | Empieza por | Qué encontrarás |
|---------------|-------------|-----------------|
| Entender qué ya funciona y qué falta | [FASES_DESARROLLO.md](FASES_DESARROLLO.md) | Estado real de Fases 1–10 y alcance de Fase 11 |
| Preparar despliegue en servidor CTM y pruebas pre-go-live | [DESPLIEGUE_SERVIDOR_CTM.md](DESPLIEGUE_SERVIDOR_CTM.md) | Checklist de servidor, secretos, Fase 11 y matriz de integración total |
| Reproducir el piloto de manuales de la fase 7 | [Piloto de consulta de manuales](FASE_7_PILOTO_MANUALES.md) | Validación con PostgreSQL + Ollama y pruebas unitarias |
| Levantar el proyecto en local | [INSTALACION_DESPLIEGUE.md](INSTALACION_DESPLIEGUE.md) | Docker PostgreSQL, Alembic, `seed.py`, FastAPI y Vite |
| Revisar diseño técnico y datos | [ARQUITECTURA.md](ARQUITECTURA.md) | Diagramas de componentes, modelo ER de 8 tablas y flujos |
| Consumir o extender el backend | [API_REFERENCIA.md](API_REFERENCIA.md) | Endpoints actuales, esquemas Pydantic, JWT y brechas |
| Trabajar en la interfaz React | [FRONTEND_GUIA.md](FRONTEND_GUIA.md) | Rutas, componentes, interceptor Axios y fallbacks |
| Integrar nuevas fases en Git | [RAMAS_Y_CONTRIBUCION.md](RAMAS_Y_CONTRIBUCION.md) | Estrategia de ramas `feat/fase-*`, commits y flujo PR |

---

## Panorama del proyecto

| Aspecto | Estado actual (`main`) |
|---------|------------------------|
| **Backend** | FastAPI + SQLAlchemy (`<2.1`) + Alembic + PostgreSQL 16 |
| **Autenticación** | JWT (`HS256`, `python-jose`) + hashing `bcrypt` (`passlib`) |
| **Frontend** | React 19 + Vite 8 + React Router 7 + Axios + FullCalendar |
| **Fases completadas** | Fases 1 a 10 (Infraestructura, Auth, Solicitudes/Folios, Archivos, Frontend SPA, Chatbot FAQ + RAG, Firma cifrada, Calendario/Citas, Seguridad/Privacidad/Métricas/Notificaciones) |
| **Fase pendiente (en servidor CTM)** | Fase 11 (Contenerización productiva, Nginx/TLS, respaldos y CI/CD — ver [DESPLIEGUE_SERVIDOR_CTM.md](DESPLIEGUE_SERVIDOR_CTM.md)) |
| **Licencia** | Propietaria — Propiedad Intelectual Individual de Ing. Apolo Reynoso ([LICENSE](../LICENSE)) |

---

## Siguiente paso

Consulta [FASES_DESARROLLO.md](FASES_DESARROLLO.md) para ver el detalle completo del progreso actual y la hoja de ruta técnica de las siguientes integraciones.
