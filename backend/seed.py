import os

from dotenv import load_dotenv
from passlib.context import CryptContext

from database import SessionLocal
from models import Area, User

load_dotenv()

AREAS_INICIALES = [
    ("Secretaría General", "Coordinación y atención general de asuntos sindicales."),
    ("Secretaría del Trabajo", "Atención y seguimiento de asuntos laborales."),
    ("Secretaría del Interior", "Atención de asuntos internos y procesos."),
    ("Secretaría de Organización", "Organización, actividades y comunicación con compañeros."),
    ("Secretaría de Previsión Social", "Orientación y seguimiento de asuntos de previsión social."),
    ("Secretaría de Finanzas", "Gestión y orientación de asuntos financieros."),
    ("Secretaría del Exterior", "Vinculación y gestiones de asuntos externos."),
    ("Comité de Honor y Justicia", "Atención restringida de asuntos de su competencia."),
]

ADMIN_USER = os.getenv("SEED_ADMIN_USER", "admin")
ADMIN_PASS = os.getenv("SEED_ADMIN_PASS", "SUTERM142Admin!")

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def run_seed() -> None:
    """Crea de forma idempotente las 8 áreas sindicales y el usuario administrador inicial."""
    db = SessionLocal()
    try:
        for nombre, descripcion in AREAS_INICIALES:
            existe = db.query(Area).filter(Area.nombre == nombre).first()
            if not existe:
                db.add(Area(nombre=nombre, descripcion=descripcion))
        db.flush()

        admin = db.query(User).filter(User.username == ADMIN_USER).first()
        if not admin:
            db.add(
                User(
                    username=ADMIN_USER,
                    password_hash=pwd_context.hash(ADMIN_PASS),
                    role="admin",
                    area_id=None,
                    activo=True,
                )
            )
            print(f"Usuario admin creado -> usuario: {ADMIN_USER} | contraseña: {ADMIN_PASS}")
        else:
            print(f"Usuario admin '{ADMIN_USER}' ya existe; sin cambios.")

        db.commit()
        total_areas = db.query(Area).count()
        print(f"Seed completado. Áreas registradas: {total_areas}")
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()
