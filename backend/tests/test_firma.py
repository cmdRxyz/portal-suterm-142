import base64
import hashlib
import os
import tempfile
import unittest
from types import SimpleNamespace

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database import Base
from models import Area, Firma, Solicitud, User
from routers.firma import (
    estado_firma,
    listar_firmas_solicitud,
    obtener_imagen_firma,
    registrar_firma,
    verificar_firma,
)
from schemas import FirmaCreate
from signature_crypto import PNG_MAGIC_BYTES, decode_png_base64

# PNG mínimo válido de 1x1 píxel transparente
VALID_PNG_BYTES = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="
)
VALID_PNG_DATA_URI = "data:image/png;base64," + base64.b64encode(VALID_PNG_BYTES).decode("ascii")


def _fake_request(ip: str = "198.51.100.10", forwarded: str | None = None):
    headers = {"x-forwarded-for": forwarded} if forwarded else {}
    return SimpleNamespace(headers=headers, client=SimpleNamespace(host=ip))


class SignatureCryptoTest(unittest.TestCase):
    def test_decode_png_base64_accepts_valid_and_rejects_invalid_inputs(self):
        self.assertEqual(decode_png_base64(VALID_PNG_DATA_URI), VALID_PNG_BYTES)
        raw_b64 = base64.b64encode(VALID_PNG_BYTES).decode("ascii")
        self.assertEqual(decode_png_base64(raw_b64), VALID_PNG_BYTES)

        with self.assertRaises(ValueError):
            decode_png_base64("")
        with self.assertRaises(ValueError):
            decode_png_base64("data:image/jpeg;base64,/9j/4AAQ")
        with self.assertRaises(ValueError):
            decode_png_base64("data:image/png;base64,not-valid-base64!!!")
        with self.assertRaises(ValueError):
            not_png = base64.b64encode(b"plain text not png").decode("ascii")
            decode_png_base64(f"data:image/png;base64,{not_png}")


class FirmaRouterTest(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.prev_sig_dir = os.environ.get("SIGNATURES_DIR")
        self.prev_sig_key = os.environ.get("SIGNATURE_ENCRYPTION_KEY")
        os.environ["SIGNATURES_DIR"] = self.tmpdir.name
        os.environ["SIGNATURE_ENCRYPTION_KEY"] = "test-signature-secret-key"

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
            folio="S142-2026-00010",
            tipo="Solicitud",
            area_id=1,
            descripcion="Solicitud de prueba con firma",
            contacto="afiliado@example.invalid",
            status="Recibido",
            anonima=False,
            confidencial=False,
        )
        self.sol_confidencial = Solicitud(
            id=2,
            folio="S142-2026-00011",
            tipo="Queja",
            area_id=8,
            descripcion="Queja confidencial con firma",
            contacto=None,
            status="Recibido",
            anonima=True,
            confidencial=True,
        )
        self.db.add_all([self.sol_general, self.sol_confidencial])
        self.db.commit()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()
        self.tmpdir.cleanup()
        if self.prev_sig_dir is None:
            os.environ.pop("SIGNATURES_DIR", None)
        else:
            os.environ["SIGNATURES_DIR"] = self.prev_sig_dir
        if self.prev_sig_key is None:
            os.environ.pop("SIGNATURE_ENCRYPTION_KEY", None)
        else:
            os.environ["SIGNATURE_ENCRYPTION_KEY"] = self.prev_sig_key

    def test_estado_firma_reports_active_status(self):
        status_payload = estado_firma()
        self.assertEqual(status_payload["modulo"], "firma")
        self.assertEqual(status_payload["estado"], "activo")

    def test_registrar_listar_verificar_y_descargar_firma_cifrada(self):
        created = registrar_firma(
            payload=FirmaCreate(solicitud_id=1, imagen_base64=VALID_PNG_DATA_URI),
            request=_fake_request(forwarded="203.0.113.5, 10.0.0.1"),
            db=self.db,
        )
        expected_hash = hashlib.sha256(VALID_PNG_BYTES).hexdigest()
        self.assertEqual(created.solicitud_id, 1)
        self.assertEqual(created.hash_sha256, expected_hash)
        self.assertEqual(created.ip, "203.0.113.5")

        # En disco debe quedar cifrada, nunca en PNG plano
        stored = self.db.query(Firma).filter(Firma.id == created.id).first()
        self.assertTrue(os.path.isfile(stored.imagen_path))
        with open(stored.imagen_path, "rb") as handle:
            on_disk = handle.read()
        self.assertFalse(on_disk.startswith(PNG_MAGIC_BYTES))

        # Listar, verificar y descargar como secretaría del área
        firmas = listar_firmas_solicitud(solicitud_id=1, db=self.db, current_user=self.sec_general)
        self.assertEqual(len(firmas), 1)
        self.assertEqual(firmas[0].id, created.id)

        ver = verificar_firma(firma_id=created.id, db=self.db, current_user=self.sec_general)
        self.assertTrue(ver.integra)
        self.assertEqual(ver.hash_actual, expected_hash)

        resp = obtener_imagen_firma(firma_id=created.id, db=self.db, current_user=self.sec_general)
        self.assertEqual(resp.media_type, "image/png")
        self.assertEqual(resp.body, VALID_PNG_BYTES)
        self.assertEqual(resp.headers.get("Cache-Control"), "no-store")

    def test_permissions_enforce_area_and_confidentiality(self):
        sig_pub = registrar_firma(
            payload=FirmaCreate(solicitud_id=1, imagen_base64=VALID_PNG_DATA_URI),
            request=_fake_request(),
            db=self.db,
        )
        sig_conf = registrar_firma(
            payload=FirmaCreate(solicitud_id=2, imagen_base64=VALID_PNG_DATA_URI),
            request=_fake_request(),
            db=self.db,
        )

        # Otra secretaría no puede ver ni verificar la firma del área 1
        with self.assertRaises(HTTPException) as ctx:
            listar_firmas_solicitud(solicitud_id=1, db=self.db, current_user=self.sec_trabajo)
        self.assertEqual(ctx.exception.status_code, 403)

        with self.assertRaises(HTTPException) as ctx:
            obtener_imagen_firma(firma_id=sig_pub.id, db=self.db, current_user=self.sec_trabajo)
        self.assertEqual(ctx.exception.status_code, 403)

        # Solicitud confidencial: bloqueada para secretaría, permitida para honor y admin
        with self.assertRaises(HTTPException) as ctx:
            verificar_firma(firma_id=sig_conf.id, db=self.db, current_user=self.sec_general)
        self.assertEqual(ctx.exception.status_code, 403)

        ver_honor = verificar_firma(firma_id=sig_conf.id, db=self.db, current_user=self.honor)
        self.assertTrue(ver_honor.integra)

        ver_admin = verificar_firma(firma_id=sig_conf.id, db=self.db, current_user=self.admin)
        self.assertTrue(ver_admin.integra)

    def test_detects_tampering_and_missing_files_and_bad_requests(self):
        # Solicitud inexistente -> 404
        with self.assertRaises(HTTPException) as ctx:
            registrar_firma(
                payload=FirmaCreate(solicitud_id=999, imagen_base64=VALID_PNG_DATA_URI),
                request=_fake_request(),
                db=self.db,
            )
        self.assertEqual(ctx.exception.status_code, 404)

        # Imagen no PNG -> 400
        with self.assertRaises(HTTPException) as ctx:
            registrar_firma(
                payload=FirmaCreate(solicitud_id=1, imagen_base64="data:image/png;base64,invalid"),
                request=_fake_request(),
                db=self.db,
            )
        self.assertEqual(ctx.exception.status_code, 400)

        created = registrar_firma(
            payload=FirmaCreate(solicitud_id=1, imagen_base64=VALID_PNG_DATA_URI),
            request=_fake_request(),
            db=self.db,
        )
        stored = self.db.query(Firma).filter(Firma.id == created.id).first()

        # Alteración del archivo cifrado en disco
        with open(stored.imagen_path, "ab") as handle:
            handle.write(b"corrupted")

        ver_tampered = verificar_firma(firma_id=created.id, db=self.db, current_user=self.admin)
        self.assertFalse(ver_tampered.integra)
        self.assertIsNone(ver_tampered.hash_actual)

        with self.assertRaises(HTTPException) as ctx:
            obtener_imagen_firma(firma_id=created.id, db=self.db, current_user=self.admin)
        self.assertEqual(ctx.exception.status_code, 409)

        # Eliminación del archivo cifrado en disco
        os.remove(stored.imagen_path)
        ver_missing = verificar_firma(firma_id=created.id, db=self.db, current_user=self.admin)
        self.assertFalse(ver_missing.integra)

        with self.assertRaises(HTTPException) as ctx:
            obtener_imagen_firma(firma_id=created.id, db=self.db, current_user=self.admin)
        self.assertEqual(ctx.exception.status_code, 404)


if __name__ == "__main__":
    unittest.main()
