# Fase 7: recomendación provisional para Ollama

Para la fase 7 del portal, empezaría con `qwen3:8b` en Ollama para redactar las respuestas y `qwen3-embedding:0.6b` para buscar en los manuales oficiales. Son dos tareas distintas: si alguien pregunta «¿qué documentos necesito para este trámite?», el segundo modelo localiza el pasaje pertinente y el primero lo explica en español. Si el manual no contiene la respuesta, el chat debe decirlo en vez de inventar un requisito.

Para los folios, no indexaría expedientes junto con los manuales. FastAPI debe comprobar primero quién pregunta y si tiene permiso sobre ese folio. Solo entonces entregaría al modelo local los datos necesarios para responder. Si Ollama no está disponible, el portal conservaría el asistente por reglas, tal como pide el plan.

La descarga de `qwen3:8b` es de 5.2 GB y la del modelo de búsqueda es de 639 MB; eso no equivale a la memoria necesaria al ejecutarlos. Si tu equipo tiene recursos limitados, probaría `qwen3:4b`, de 2.5 GB, sin cambiar el resto del diseño. No he medido el rendimiento en tu equipo.

**¿Qué RAM y tarjeta gráfica tiene la computadora personal donde correrá Ollama?**

- RAM del servidor: pendiente.
- Tarjeta gráfica y memoria de video (VRAM): pendientes.

---

# Fase 10: Validar un trámite con adjunto, folio e historial

**Estado: pendiente de ejecución.** Esta prueba se realiza en una copia local del fork, en la computadora personal. El resultado solo es satisfactorio si se registra el trámite desde el portal, se recupera el mismo adjunto y el cambio de estado sigue presente después de reiniciar la API. No implementar estadísticas, áreas ni correcciones durante la prueba.

## 1. Preparar un entorno desechable

Usar Windows con PowerShell 7.4 o posterior, Docker Desktop local con contenedores Linux, Python 3.12 y Node.js 24 con npm. Se necesita acceso a los registros públicos para las descargas iniciales. Usar un clon limpio, sin archivos `.env` personales ni cuentas reales. No apuntar a un servidor remoto, usar el Compose habitual del proyecto ni reutilizar su volumen. Si falta un requisito o falla un comando, detener esa etapa y registrar el error; no sustituir PostgreSQL por SQLite ni la interfaz por datos simulados.

**Terminal A**, desde la raíz del clon. Ejecutar por bloques. El motor Docker se selecciona mediante su canal local de Windows; si no responde, no cambiar a un contexto remoto.

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$root = (Get-Location).Path
git rev-parse HEAD
$engine = 'npipe:////./pipe/dockerDesktopLinuxEngine'
docker --host $engine version
foreach ($p in 55432,8000,5173) {
    if (Get-NetTCPConnection -State Listen -LocalPort $p -ErrorAction SilentlyContinue) {
        throw "Puerto $p ocupado. No detener el servicio existente."
    }
}
$run = 'suterm-e2e-' + [guid]::NewGuid().ToString('N')
$tmp = Join-Path $env:TEMP $run
New-Item -ItemType Directory -Path $tmp | Out-Null
$pw = [guid]::NewGuid().ToString('N')
$env:POSTGRES_PASSWORD = $pw
docker --host $engine run -d --rm --name $run -p 127.0.0.1:55432:5432 --tmpfs /var/lib/postgresql/data -e POSTGRES_DB=portal_e2e -e POSTGRES_USER=portal_e2e -e POSTGRES_PASSWORD postgres:16
```

Confirmar disponibilidad con el siguiente comando. Si aún está arrancando, esperar unos segundos y repetir solo esta comprobación. No continuar sin ver `accepting connections`.

```powershell
docker --host $engine exec $run pg_isready -U portal_e2e -d portal_e2e
```

Preparar exclusivamente la base recién creada. Mantener esta terminal abierta: conserva la configuración necesaria para reiniciar la API sin perder la base.

```powershell
$env:DATABASE_URL = "postgresql://portal_e2e:${pw}@127.0.0.1:55432/portal_e2e"
$env:STORAGE_DIR = Join-Path $tmp 'adjuntos'
$env:JWT_SECRET = [guid]::NewGuid().ToString('N')
$env:SEED_ADMIN_USER = 'operador_prueba'
$env:SEED_ADMIN_PASS = [guid]::NewGuid().ToString('N')
$original = Join-Path $tmp 'prueba-ficticia.txt'
Set-Content -LiteralPath $original -Value "Adjunto ficticio $run" -Encoding utf8
Write-Host "Adjunto para el formulario: $original"
py -3.12 -m venv (Join-Path $tmp 'venv')
$python = Join-Path $tmp 'venv/Scripts/python.exe'
Set-Location (Join-Path $root 'backend')
& $python -m pip install -r requirements.txt
& $python -m alembic upgrade head
& $python seed.py
& $python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

El seed debe indicar **8 áreas**. Muestra la contraseña temporal en esa terminal: usarla para entrar al panel, pero no copiarla en el informe ni compartir esa salida.

**Terminal B**, desde la raíz del mismo clon:

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
(Invoke-RestMethod 'http://127.0.0.1:8000/api/salud').estado  # esperado: ok
Set-Location frontend
$env:VITE_API_URL = 'http://127.0.0.1:8000/api'
npm.cmd ci
npm.cmd run dev -- --host localhost --port 5173 --strictPort
```

## 2. Recorrer el trámite en el navegador

Abrir una ventana privada en **http://localhost:5173**. Usar exactamente ese origen: es el que permite CORS en el backend. En las herramientas del navegador, abrir **Red** para anotar códigos HTTP e identificadores; no exportar cabeceras, contraseñas ni tokens.

| Paso | Acción | Evidencia necesaria |
|---|---|---|
| 1. Registrar | En **Trámites**, usar nombre `Persona Prueba`, contacto `prueba@example.invalid`, tipo **Solicitud**, área **Secretaría General**, descripción `Validación ficticia de seguimiento` y el archivo indicado por la terminal A. No solicitar firma. Enviar una sola vez. | Dos respuestas **201**: creación de solicitud y subida de archivo. Anotar el ID de solicitud, el folio real `S142-AAAA-NNNNN` y el `archivo_id`. La pantalla debe mostrar ese folio y **Recibido**. |
| 2. Consultar | Ir a **Inicio → Consulta tu folio** e introducir el folio anotado. | Respuesta **200** y coincidencia visible de folio, área, descripción y estado **Recibido**. En el JSON de la consulta, comprobar una sola entrada inicial: **Recibido**, responsable **Sistema**. |
| 3. Cambiar estado | Iniciar sesión con el usuario del seed, abrir el panel `/admin` y localizar ese mismo folio. Escribir `Operador de prueba` en el campo responsable **antes** de seleccionar **En revisión**. No usar el modo demostración. | El inicio de sesión y el `PATCH /api/solicitudes/{id}/estado` devuelven **200**. El panel muestra **En revisión**. |

**Si falla la subida:** la solicitud se crea antes que el adjunto. Conservar el primer ID y folio desde la respuesta de red y reportar el resultado parcial. No reenviar el formulario: podría generar un segundo trámite.

## 3. Comprobar persistencia y contenido del adjunto

En la **terminal A**, detener **solo Uvicorn** con Ctrl+C y repetir el último comando de Uvicorn. **No detener PostgreSQL**: su almacenamiento es temporal. Volver a consultar el folio en Inicio y comprobar que muestra **En revisión** después del reinicio. La pantalla de consulta no muestra la bitácora completa; verificarla en la API con una lectura nueva.

En una **terminal C**, ejecutar lo siguiente e introducir los valores reales del paso 1. Si algo no coincide, el bloque se detiene en esa comprobación.

```powershell
$ErrorActionPreference = 'Stop'
$api = 'http://127.0.0.1:8000/api'
$folio = Read-Host 'Folio creado'
$id = [int](Read-Host 'ID de solicitud')
$archivo = [int](Read-Host 'ID del adjunto')
$original = Read-Host 'Ruta completa del archivo ficticio de la terminal A (sin comillas)'
$s = Invoke-RestMethod "$api/solicitudes/folio/$folio"
if ($s.id -ne $id -or $s.folio -cne $folio -or $s.status -cne 'En revisión') { throw 'Solicitud o estado incorrectos' }
$h = @($s.historial)
if ($h.Count -ne 2 -or $h[0].estado -cne 'Recibido' -or $h[0].responsable -cne 'Sistema' -or
    $h[1].estado -cne 'En revisión' -or $h[1].responsable -cne 'Operador de prueba' -or
    !$h[0].fecha -or !$h[1].fecha) { throw 'Bitácora incompleta o inesperada' }
$lista = Invoke-RestMethod "$api/archivos?tipo=adjunto&solicitud_id=$id"
$a = @($lista | Where-Object { $_.id -eq $archivo -and $_.solicitud_id -eq $id -and $_.nombre -ceq 'prueba-ficticia.txt' })
if ($a.Count -ne 1) { throw 'El adjunto no corresponde a la solicitud' }
$copia = Join-Path (Split-Path -Parent $original) 'descarga-verificada.txt'
Invoke-WebRequest "$api/archivos/$archivo/descargar" -OutFile $copia
$hash = (Get-FileHash -LiteralPath $original -Algorithm SHA256).Hash
if ((Get-FileHash -LiteralPath $copia -Algorithm SHA256).Hash -ne $hash) { throw 'El contenido descargado no coincide' }
"Folio: $folio | Solicitud: $id | Adjunto: $archivo | SHA-256: $hash"
$h | Select-Object estado,responsable,fecha
```

## 4. Entregar el resultado y cerrar

Informar **commit probado, fecha, folio y ambos IDs, códigos HTTP observados, estados visibles antes/después, bitácora y SHA-256**. Indicar por separado qué se observó en pantalla y qué se comprobó por API. Usar **verificado** solo si se cumplen todos los pasos; **parcial** si alguno falla o solo se prueba la API; **bloqueado** si no arranca el entorno. Ante un error, incluir el paso y el mensaje sin secretos, sin modificar dependencias, código ni alcance para obtener un resultado favorable.

Tras guardar la evidencia, cerrar la ventana privada y detener Vite y Uvicorn con Ctrl+C. En la terminal A ejecutar `docker --host $engine stop $run`: elimina únicamente el contenedor desechable de esta ejecución y sus datos temporales. La carpeta indicada por `$tmp` conserva el adjunto, la descarga y el entorno Python; revisarla y eliminarla manualmente cuando ya no se necesite. No usar `docker system prune` ni borrar volúmenes del proyecto.
