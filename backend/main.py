from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import archivos, areas, auth, calendario, chat, firma, notificaciones, solicitudes

app = FastAPI(title="SUTERM 142 API")

# En desarrollo React corre en otro puerto; esto permite que se hablen
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],   # en producción: tu dominio
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(areas.router,          prefix="/api/areas",          tags=["areas"])
app.include_router(notificaciones.router, prefix="/api/notificaciones", tags=["notificaciones"])
app.include_router(solicitudes.router,    prefix="/api/solicitudes",    tags=["solicitudes"])
app.include_router(auth.router,           prefix="/api/auth",           tags=["auth"])
app.include_router(archivos.router,       prefix="/api/archivos",       tags=["archivos"])
app.include_router(calendario.router,     prefix="/api/calendario",     tags=["calendario"])
app.include_router(firma.router,          prefix="/api/firma",          tags=["firma"])
app.include_router(chat.router,           prefix="/api/chat",           tags=["chat"])


@app.get("/api/salud")
def salud():
    return {"estado": "ok"}
