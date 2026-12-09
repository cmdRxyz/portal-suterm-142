# Política de Seguridad · Portal CTM (Desarrollo CTM Querétaro / Fase Piloto SUTERM Sección 142)

Este documento define las directrices de seguridad, reporte responsable de vulnerabilidades y requisitos de endurecimiento para la plataforma **Portal CTM**, desarrollada inicialmente en **CTM Querétaro** (fase actual operativa en **SUTERM · Sección 142**) con arquitectura proyectada para despliegue a **nivel nacional**.

Todo el código fuente, arquitectura y documentación del proyecto están protegidos bajo la [Licencia Propietaria de Propiedad Intelectual Individual](LICENSE) de **Ing. Apolo Reynoso**.

---

## 1. Alcance y versiones soportadas

| Rama / Entorno | Alcance | Estado de seguridad | Soporte |
|----------------|---------|---------------------|---------|
| `main` (Fases 1–6) | Fase piloto / zona inicial (SUTERM Sección 142) | ✅ Parches de seguridad activos (uso en entorno controlado/local) | Soportada |
| `feat/fase-7-*` a `feat/fase-11-*` | Integraciones futuras y escalamiento nacional | ⚠️ En desarrollo; no aptas para exposición pública sin cierre de Fase 10 y 11 | En construcción |

> [!CAUTION]
> **Advertencia de despliegue:** El estado actual en `main` corresponde a una fase piloto inicial. **No debe exponerse a internet ni operarse a escala nacional** sin completar los controles de autorización por área/zona, confidencialidad y endurecimiento de infraestructura definidos en `feat/fase-10-seguridad-privacidad-roles` y `feat/fase-11-despliegue-produccion`.

---

## 2. Cómo reportar una vulnerabilidad

Si detectas una vulnerabilidad de seguridad, falla de control de acceso o exposición indebida de datos:

- **NO** abras un *Issue* público, *Pull Request* ni divulgues detalles en canales abiertos.
- Envía un reporte confidencial por correo a: **`apoloreyru@gmail.com`**
  - **Asunto sugerido:** `[SECURITY] Portal CTM / SUTERM 142 - <breve descripción>`
  - *(Alternativamente, utiliza la función **Private Vulnerability Reporting** en la pestaña **Security** de GitHub si se encuentra habilitada.)*

### Información recomendada en el reporte
1. Componente, ruta de API o vista afectada (ej. `/api/solicitudes`, `/api/archivos`, `/api/auth`).
2. Commit, rama o entorno donde se observó el problema.
3. Pasos claros para reproducir el hallazgo y prueba de concepto acotada (sin extraer, alterar ni destruir información real).
4. Impacto potencial estimado (exposición de identidad de agremiados, escalamiento de privilegios, fuga de documentos, etc.).

### Tiempos de atención comprometidos

| Etapa | Tiempo objetivo |
|-------|-----------------|
| Acuse de recibo del reporte | Hasta 48 horas hábiles |
| Evaluación inicial y clasificación de severidad | Hasta 5 días hábiles |
| Plan de mitigación o parche (Crítica / Alta) | Prioritario en la siguiente actualización de `main` |

---

## 3. Reglas de prueba responsable

Se autoriza la revisión de seguridad únicamente sobre copias locales o entornos de prueba aislados con datos ficticios. Queda estrictamente prohibido:

- Ejecutar pruebas automatizadas, escaneos agresivos o intentos de intrusión contra instancias productivas o piloto reales sin autorización expresa por escrito.
- Realizar ataques de denegación de servicio (DoS/DDoS), fuerza bruta contra credenciales reales o ingeniería social hacia personal sindical o administrativo.
- Descargar, copiar o divulgar expedientes, adjuntos, firmas o datos de contacto reales.

---

## 4. Controles de seguridad vigentes en `main`

- **Autenticación y contraseñas:** Hashing con `bcrypt` (`passlib`) y emisión de tokens JWT `HS256` (`python-jose`) con expiración configurable (`ACCESS_TOKEN_EXPIRE_MINUTES`).
- **Registro controlado:** `/api/auth/registro` restringido a roles operativos (`secretaria`, `comite`, `honor`); bloquea la creación pública de cuentas `admin` (`403 Forbidden`).
- **Gestión de archivos:** Sanitización básica con `os.path.basename` y prefijo `uuid.uuid4()` en `./almacen` para evitar colisiones y sobrescrituras.
- **Secretos fuera del repositorio:** `.env`, `frontend/.env`, almacenamientos locales (`almacen/`) y entornos virtuales están excluidos mediante `.gitignore`.

---

## 5. Requisitos obligatorios antes del despliegue nacional (CTM)

Para escalar la plataforma desde la zona piloto actual (CTM Querétaro / SUTERM Sección 142) hacia operación multi-sección a nivel nacional, son obligatorios los siguientes controles (programados en las ramas **Fase 8**, **Fase 10** y **Fase 11**):

- [ ] **Aislamiento multi-zona y RBAC estricto:** Restringir lectura, listado y descarga (`GET /api/solicitudes`, `GET /api/solicitudes/{id}`, `GET /api/archivos/{id}/descargar`) mediante JWT válido, rol autorizado y alcance territorial/secretaría (`area_id` y zona/sección CTM).
- [ ] **Protección de asuntos sensibles y anonimato:** Aislar registros con `confidencial=True` (Comité de Honor y Justicia) y garantizar que las solicitudes anónimas (`anonima=True`) no registren ni expongan metadatos identificables innecesarios, en cumplimiento con los principios de protección de datos personales aplicables en México.
- [ ] **Rotación de secretos:** Reemplazar `JWT_SECRET`, `POSTGRES_PASSWORD` y credenciales iniciales de `seed.py` antes de cada despliegue; utilizar gestión segura de secretos en producción.
- [ ] **Cifrado e integridad:** HTTPS/TLS obligatorio en tránsito, CORS limitado a los dominios oficiales de CTM y validación criptográfica (`hash_sha256`, marca temporal y trazabilidad) en firma electrónica (Fase 8).
- [ ] **Auditoría y respaldos:** Registro inmutable de acciones administrativas sobre expedientes y respaldos cifrados periódicos de PostgreSQL y almacenamiento documental.

---

## 6. Contacto institucional y titularidad

- **Desarrollado en:** CTM Querétaro (plataforma propia proyectada para CTM a nivel nacional)
- **Titular de Propiedad Intelectual y Seguridad:** Ing. Apolo Reynoso
- **Contacto de seguridad:** `apoloreyru@gmail.com`
