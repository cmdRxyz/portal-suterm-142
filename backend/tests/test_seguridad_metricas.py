from datetime import datetime, timedelta, timezone
import os
import unittest

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database import Base
from models import Area, EstadoHistorial, Evento, Solicitud, User
from routers.areas import listar_areas
from routers.notificaciones import listar_notificaciones
from routers.solicitudes import (
    cambiar_estado,
    consultar_por_folio,
    eliminar_solicitud,
    listar_solicitudes,
    obtener_estadisticas,
    obtener_solicitud,
)
from schemas import CambioEstado


class SeguridadMetricasTest(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        self.db = SessionLocal()

        self.area_general = Area(id=1, nombre="Secretaría General", descripcion="General")
        self.area_trabajo = Area(id=2, nombre="Secretaría del Trabajo", descripcion="Trabajo")
        self.area_honor = Area(id=8, nombre="Comité de Honor y Justicia", descripcion="Honor")
        self.db.add_all([self.area_general, self.area_trabajo, self.area_honor])

        self.admin = User(id=1, username="admin1", password_hash="x", role="admin", area_id=None, activo=True)
        self.sec_general = User(id=2, username="sec1", password_hash="x", role="secretaria", area_id=1, activo=True)
        self.sec_trabajo = User(id=3, username="sec2", password_hash="x", role="secretaria", area_id=2, activo=True)
        self.honor = User(id=4, username="honor1", password_hash="x", role="honor", area_id=8, activo=True)
        self.db.add_all([self.admin, self.sec_general, self.sec_trabajo, self.honor])

        self.sol_area1 = Solicitud(
            id=1,
            folio="S142-2026-00031",
            tipo="Solicitud",
            area_id=1,
            descripcion="Constancia laboral",
            contacto="persona1@example.invalid",
            status="Recibido",
            anonima=False,
            confidencial=False,
        )
        self.sol_area2 = Solicitud(
            id=2,
            folio="S142-2026-00032",
            tipo="Solicitud",
            area_id=2,
            descripcion="Revisión de contrato",
            contacto="persona2@example.invalid",
            status="Resuelto",
            anonima=False,
            confidencial=False,
        )
        self.sol_honor = Solicitud(
            id=3,
            folio="S142-2026-00033",
            tipo="Queja",
            area_id=8,
            descripcion="Denuncia confidencial sensible",
            contacto=None,
            status="En revisión",
            anonima=True,
            confidencial=True,
        )
        self.db.add_all([self.sol_area1, self.sol_area2, self.sol_honor])
        self.db.flush()
        self.db.add(
            EstadoHistorial(
                solicitud_id=3,
                estado="Recibido",
                responsable="Sistema",
                comentario="Registro inicial",
            )
        )

        mañana = datetime.now(timezone.utc) + timedelta(days=2)
        self.db.add_all(
            [
                Evento(id=1, titulo="Asamblea pública", tipo="asamblea", fecha_inicio=mañana, publico=True),
                Evento(
                    id=2,
                    titulo="Audiencia privada Honor",
                    tipo="cita",
                    fecha_inicio=mañana,
                    solicitud_id=3,
                    publico=False,
                ),
            ]
        )
        self.db.commit()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_listar_areas_and_estadisticas(self):
        areas = listar_areas(db=self.db)
        self.assertEqual([a.id for a in areas], [1, 2, 8])

        stats = obtener_estadisticas(db=self.db)
        self.assertEqual(stats.total, 3)
        self.assertEqual(stats.pendientes, 2)
        self.assertEqual(stats.resueltas, 1)
        self.assertEqual(stats.areas_activas, 3)
        self.assertEqual(stats.por_estado.get("Resuelto"), 1)

    def test_role_and_area_isolation_on_solicitudes(self):
        admin_items = listar_solicitudes(area_id=None, status_filter=None, tipo=None, db=self.db, current_user=self.admin)
        self.assertEqual(len(admin_items), 3)

        sec1_items = listar_solicitudes(area_id=None, status_filter=None, tipo=None, db=self.db, current_user=self.sec_general)
        self.assertEqual([s.id for s in sec1_items], [1])

        honor_items = listar_solicitudes(area_id=None, status_filter=None, tipo=None, db=self.db, current_user=self.honor)
        self.assertEqual([s.id for s in honor_items], [3])

        # Acceso directo por ID bloqueado fuera de ámbito
        with self.assertRaises(HTTPException) as ctx:
            obtener_solicitud(solicitud_id=3, db=self.db, current_user=self.sec_general)
        self.assertEqual(ctx.exception.status_code, 403)

        with self.assertRaises(HTTPException) as ctx:
            cambiar_estado(
                solicitud_id=1,
                payload=CambioEstado(estado="Resuelto"),
                db=self.db,
                current_user=self.sec_trabajo,
            )
        self.assertEqual(ctx.exception.status_code, 403)

        with self.assertRaises(HTTPException) as ctx:
            eliminar_solicitud(solicitud_id=3, db=self.db, current_user=self.sec_general)
        self.assertEqual(ctx.exception.status_code, 403)

    def test_public_folio_hides_contact_and_masks_confidential_description(self):
        pub_normal = consultar_por_folio(folio="S142-2026-00031", db=self.db, current_user=None)
        self.assertFalse(hasattr(pub_normal, "contacto"))
        self.assertEqual(pub_normal.descripcion, "Constancia laboral")

        pub_conf = consultar_por_folio(folio="S142-2026-00033", db=self.db, current_user=None)
        self.assertNotIn("Denuncia confidencial sensible", pub_conf.descripcion)
        self.assertTrue(pub_conf.confidencial)

        honor_conf = consultar_por_folio(folio="S142-2026-00033", db=self.db, current_user=self.honor)
        self.assertEqual(honor_conf.descripcion, "Denuncia confidencial sensible")

    def test_notificaciones_respect_auth_and_permissions(self):
        anon_notifs = listar_notificaciones(db=self.db, current_user=None)
        self.assertEqual([n.id for n in anon_notifs], ["ev-1"])

        sec1_notifs = listar_notificaciones(db=self.db, current_user=self.sec_general)
        self.assertIn("sol-1", [n.id for n in sec1_notifs])
        self.assertIn("ev-1", [n.id for n in sec1_notifs])
        self.assertNotIn("sol-3", [n.id for n in sec1_notifs])
        self.assertNotIn("ev-2", [n.id for n in sec1_notifs])

        honor_notifs = listar_notificaciones(db=self.db, current_user=self.honor)
        self.assertIn("sol-3", [n.id for n in honor_notifs])
        self.assertIn("ev-2", [n.id for n in honor_notifs])
        self.assertNotIn("sol-1", [n.id for n in honor_notifs])


if __name__ == "__main__":
    unittest.main()
