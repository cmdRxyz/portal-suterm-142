# Estrategia de Ramas y Flujo de Integración

Este repositorio separa el estado operativo verificado (**`main`**) de las integraciones futuras planificadas (**ramas `feat/fase-*`**), de modo que cada nueva capacidad pueda desarrollarse, revisarse y probarse de forma aislada antes de integrarse.

---

## Mapa de ramas del repositorio

| Rama | Base | Propósito | Estado |
|------|------|-----------|--------|
| `main` | — | Estado actual estable (Fases 1 a 6 + documentación completa) | Operativa |
| `feat/fase-7-chatbot-rag` | `main` | Asistente virtual Nivel 2 con LLM y RAG sobre manuales y folios | Lista para desarrollo |
| `feat/fase-8-firma-electronica` | `main` | Persistencia de firmas, hash SHA-256, fecha/IP y verificación | Lista para desarrollo |
| `feat/fase-9-calendario-citas` | `main` | CRUD de calendario compartido y citas vinculadas a folios | Lista para desarrollo |
| `feat/fase-10-seguridad-privacidad-roles` | `main` | Endpoints `/areas` y `/estadisticas`, control por área, confidencialidad y alertas | Lista para desarrollo |
| `feat/fase-11-despliegue-produccion` | `main` | Docker multi-servicio, Nginx, CI/CD y endurecimiento productivo | Lista para desarrollo |

---

## Flujo de trabajo recomendado

1. **Cambiar a la rama de la integración a desarrollar:**
   ```bash
   git checkout feat/fase-8-firma-electronica
   ```
2. **Sincronizar con `main` si hubo actualizaciones previas:**
   ```bash
   git merge main
   ```
3. **Realizar commits por unidad de trabajo** usando **Conventional Commits**:
   - `feat(firma): ...` para nuevas funcionalidades
   - `fix(auth): ...` para correcciones
   - `docs(api): ...` para actualizaciones de documentación
   - `test(solicitudes): ...` para pruebas
4. **Verificar antes de abrir Pull Request hacia `main`:**
   - Migraciones Alembic reversibles (`alembic upgrade head` y `downgrade`) si hubo cambios de modelo.
   - `npm run lint` y `npm run build` sin errores en `frontend/`.
   - Actualización de [FASES_DESARROLLO.md](FASES_DESARROLLO.md) y [API_REFERENCIA.md](API_REFERENCIA.md) dentro del mismo cambio.

---

## Propiedad intelectual

Todas las ramas y contribuciones están sujetas a la [Licencia Propietaria de Propiedad Intelectual Individual](../LICENSE) de **Ing. Apolo Reynoso**.
