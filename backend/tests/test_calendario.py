from datetime import datetime, timezone
import os
import unittest

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database import Base
from models import Area, Solicitud, User
from routers.calendario import (
    actualizar_evento,
    crear_evento,
    eliminar_evento,
    estado_calendario,
    listar_eventos,
    obtener_evento,
)
from schemas import EventoCreate, EventoUpdate


class CalendarioRouterTest(unittest.TestCase):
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

        self.sol_general = Solicitud(
            id=1,
            folio="S142-2026-00020",
            tipo="Solicitud",
            area_id=1,
            descripcion="Cita para revisión de expediente",
            contacto="afiliado@example.invalid",
            status="Recibido",
            anonima=False,
            confidencial=False,
        )
        self.sol_confidencial = Solicitud(
            id=2,
            folio="S142-2026-00021",
            tipo="Queja",
            area_id=8,
            descripcion="Sesión confidencial de Honor y Justicia",
            contacto=None,
            status="En revisión",
            anonima=True,
            confidencial=True,
        )
        self.db.add_all([self.sol_general, self.sol_confidencial])
        self.db.commit()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_estado_calendario_reports_active(self):
        self.assertEqual(estado_calendario(), {"modulo": "calendario", "estado": "activo"})

    def test_public_and_private_visibility_and_folio_linking(self):
        t1 = datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc)
        t2 = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)

        ev_pub = crear_evento(
            payload=EventoCreate(
                titulo="Asamblea General",
                tipo="asamblea",
                fecha_inicio=t1,
                fecha_fin=t2,
                publico=True,
            ),
            db=self.db,
            current_user=self.admin,
        )
        ev_cita = crear_evento(
            payload=EventoCreate(
                titulo="Cita de seguimiento",
                tipo="cita",
                fecha_inicio=t1,
                folio="s142-2026-00020",
                publico=False,
            ),
            db=self.db,
            current_user=self.sec_general,
        )
        ev_conf = crear_evento(
            payload=EventoCreate(
                titulo="Audiencia privada",
                tipo="cita",
                fecha_inicio=t2,
                folio="S142-2026-00021",
                publico=False,
            ),
            db=self.db,
            current_user=self.honor,
        )

        self.assertEqual(ev_cita.solicitud_id, 1)
        self.assertEqual(ev_cita.folio, "S142-2026-00020")
        self.assertEqual(ev_conf.solicitud_id, 2)

        # Visitante sin JWT solo ve eventos públicos
        anon_list = listar_eventos(
            tipo=None, solicitud_id=None, desde=None, hasta=None, solo_publicos=False,
            db=self.db, current_user=None,
        )
        self.assertEqual([e.id for e in anon_list], [ev_pub.id])

        with self.assertRaises(HTTPException) as ctx:
            obtener_evento(evento_id=ev_cita.id, db=self.db, current_user=None)
        self.assertEqual(ctx.exception.status_code, 401)

        # Secretaría General ve el público y su cita, pero no la confidencial de Honor
        sec1_list = listar_eventos(
            tipo=None, solicitud_id=None, desde=None, hasta=None, solo_publicos=False,
            db=self.db, current_user=self.sec_general,
        )
        self.assertEqual([e.id for e in sec1_list], [ev_pub.id, ev_cita.id])

        # Secretaría del Trabajo no puede abrir la cita privada del área 1
        with self.assertRaises(HTTPException) as ctx:
            obtener_evento(evento_id=ev_cita.id, db=self.db, current_user=self.sec_trabajo)
        self.assertEqual(ctx.exception.status_code, 403)

        # Admin ve los 3 eventos
        admin_list = listar_eventos(
            tipo=None, solicitud_id=None, desde=None, hasta=None, solo_publicos=False,
            db=self.db, current_user=self.admin,
        )
        self.assertEqual([e.id for e in admin_list], [ev_pub.id, ev_cita.id, ev_conf.id])

    def test_update_delete_and_validation_errors(self):
        t1 = datetime(2026, 12, 22, 10, 0, tzinfo=timezone.utc)
        t0 = datetime(2026, 12, 22, 9, 0, tzinfo=timezone.utc)

        # fecha_fin < fecha_inicio -> 400
        with self.assertRaises(HTTPException) as ctx:
            crear_evento(
                payload=EventoCreate(titulo="Inválido", tipo="cita", fecha_inicio=t1, fecha_fin=t0),
                db=self.db,
                current_user=self.admin,
            )
        self.assertEqual(ctx.exception.status_code, 400)

        # Folio inexistente -> 404
        with self.assertRaises(HTTPException) as ctx:
            crear_evento(
                payload=EventoCreate(titulo="Cita", tipo="cita", fecha_inicio=t1, folio="S142-2026-99999"),
                db=self.db,
                current_user=self.admin,
            )
        self.assertEqual(ctx.exception.status_code, 404)

        # Otra secretaría no puede vincular evento al folio del área 1 -> 403
        with self.assertRaises(HTTPException) as ctx:
            crear_evento(
                payload=EventoCreate(titulo="Cita ajena", tipo="cita", fecha_inicio=t1, folio="S142-2026-00020"),
                db=self.db,
                current_user=self.sec_trabajo,
            )
        self.assertEqual(ctx.exception.status_code, 403)

        created = crear_evento(
            payload=EventoCreate(
                titulo="Cita inicial",
                tipo="cita",
                fecha_inicio=t1,
                folio="S142-2026-00020",
                publico=False,
            ),
            db=self.db,
            current_user=self.sec_general,
        )

        # Otra secretaría no puede modificar ni eliminar -> 403
        with self.assertRaises(HTTPException) as ctx:
            actualizar_evento(
                evento_id=created.id,
                payload=EventoUpdate(titulo="Alterado"),
                db=self.db,
                current_user=self.sec_trabajo,
            )
        self.assertEqual(ctx.exception.status_code, 403)

        updated = actualizar_evento(
            evento_id=created.id,
            payload=EventoUpdate(titulo="Cita reprogramada", publico=True),
            db=self.db,
            current_user=self.sec_general,
        )
        self.assertEqual(updated.titulo, "Cita reprogramada")
        self.assertTrue(updated.publico)

        resp = eliminar_evento(evento_id=created.id, db=self.db, current_user=self.sec_general)
        self.assertEqual(resp.status_code, 204)

        with self.assertRaises(HTTPException) as ctx:
            obtener_evento(evento_id=created.id, db=self.db, current_user=self.admin)
        self.assertEqual(ctx.exception.status_code, 404)


if __name__ == "__main__":
    unittest.main()
