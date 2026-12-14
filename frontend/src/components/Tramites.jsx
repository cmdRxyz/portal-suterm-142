import { useState } from 'react';
import api from '../api';
import { AREAS_DEFAULT } from '../constants';
import SignatureModal from './SignatureModal';

export default function Tramites() {
  const [name, setName] = useState('');
  const [contact, setContact] = useState('');
  const [type, setType] = useState('');
  const [areaId, setAreaId] = useState('');
  const [description, setDescription] = useState('');
  const [file, setFile] = useState(null);
  const [needSig, setNeedSig] = useState(false);
  const [sigModalOpen, setSigModalOpen] = useState(false);
  const [sigData, setSigData] = useState(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');

  const handleSigCheck = (checked) => {
    setNeedSig(checked);
    if (checked) {
      setSigModalOpen(true);
      setSigData(null);
    } else {
      setSigData(null);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setResult(null);

    const contactoFinal = [name.trim(), contact.trim()].filter(Boolean).join(' · ') || null;

    try {
      const { data } = await api.post('/solicitudes', {
        tipo: type,
        area_id: Number(areaId),
        descripcion: description,
        contacto: contactoFinal,
        anonima: false,
      });

      let uploadedName = null;
      if (file) {
        const formData = new FormData();
        formData.append('archivo', file);
        const uploadRes = await api.post('/archivos/subir', formData, {
          params: { solicitud_id: data.id, tipo: 'adjunto' },
        });
        uploadedName = uploadRes.data?.nombre || file.name;
      }

      let firmaInfo = null;
      let firmaWarning = '';
      if (sigData) {
        try {
          const firmaRes = await api.post('/firma', {
            solicitud_id: data.id,
            imagen_base64: sigData,
          });
          firmaInfo = firmaRes.data;
        } catch (firmaErr) {
          firmaWarning =
            firmaErr?.response?.data?.detail ||
            'La solicitud se registró, pero no se pudo guardar la firma electrónica.';
        }
      }

      const areaNombre =
        AREAS_DEFAULT.find((a) => a.id === Number(areaId))?.nombre || `Área ${areaId}`;

      setResult({
        folio: data.folio,
        area: areaNombre,
        status: data.status,
        hasSignature: Boolean(sigData),
        firmaHash: firmaInfo?.hash_sha256 || null,
        firmaWarning,
        uploadedName,
      });

      setName('');
      setContact('');
      setType('');
      setAreaId('');
      setDescription('');
      setFile(null);
      setSigData(null);
      setNeedSig(false);
      e.target.reset();
    } catch (err) {
      const msg =
        err?.response?.data?.detail ||
        'No se pudo registrar la solicitud. Verifica que el backend esté activo y el área exista en la base de datos.';
      setError(msg);
    }
  };

  const copyFolio = (folio) => {
    if (navigator.clipboard) {
      navigator.clipboard.writeText(folio).then(() => alert('Folio copiado'));
    } else {
      alert('Folio: ' + folio);
    }
  };

  return (
    <section id="tramites" className="section active">
      <div className="panel">
        <h2>Registrar un trámite o solicitud</h2>
        <p>
          Completa los datos para generar un folio demostrativo. En la versión real se conectará
          con cuentas, documentos y notificaciones.
        </p>
        <form id="requestForm" onSubmit={handleSubmit}>
          <div className="formrow">
            <div>
              <label>Nombre</label>
              <input
                name="name"
                placeholder="Nombre (opcional para el prototipo)"
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
            </div>
            <div>
              <label>Correo o medio de contacto</label>
              <input
                name="contact"
                placeholder="Correo / teléfono"
                value={contact}
                onChange={(e) => setContact(e.target.value)}
              />
            </div>
          </div>
          <div className="formrow">
            <div>
              <label>Tipo de solicitud</label>
              <select
                name="type"
                value={type}
                onChange={(e) => setType(e.target.value)}
                required
              >
                <option value="">Selecciona…</option>
                <option>Solicitud</option>
                <option>Orientación</option>
                <option>Queja</option>
                <option>Sugerencia</option>
                <option>Reporte</option>
                <option>Otro</option>
              </select>
            </div>
            <div>
              <label>Secretaría destino</label>
              <select
                name="area"
                value={areaId}
                onChange={(e) => setAreaId(e.target.value)}
                required
              >
                <option value="">Selecciona…</option>
                {AREAS_DEFAULT.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.nombre}
                  </option>
                ))}
              </select>
            </div>
          </div>
          <label>Descripción</label>
          <textarea
            name="description"
            required
            placeholder="Describe brevemente el asunto…"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
          />
          <label>Adjuntar archivo (opcional)</label>
          <input type="file" onChange={(e) => setFile(e.target.files?.[0] || null)} />
          <div className="checkrow">
            <input
              type="checkbox"
              id="needSig"
              checked={needSig}
              onChange={(e) => handleSigCheck(e.target.checked)}
            />
            <label htmlFor="needSig" style={{ fontWeight: 500 }}>
              Este documento requiere mi firma electrónica
            </label>
          </div>
          <div id="sigSlot">
            {sigData && (
              <div className="sig-preview">
                <img src={sigData} alt="Firma" />
                <div>
                  <strong>Firma capturada</strong>
                  <br />
                  <small style={{ color: 'var(--muted)' }}>
                    Se cifrará y vinculará automáticamente al folio generado con huella SHA-256
                  </small>
                </div>
              </div>
            )}
          </div>
          <button className="primary" type="submit">
            Registrar y generar folio
          </button>
        </form>
        <div id="requestResult">
          {error && (
            <div className="notice" style={{ marginTop: 15 }}>
              {error}
            </div>
          )}
          {result && (
            <div className="notice" style={{ marginTop: 15 }}>
              <strong>Solicitud registrada.</strong>
              <br />
              Folio: <strong>{result.folio}</strong>
              <br />
              Área: {result.area}
              <br />
              Estado: {result.status}
              {result.uploadedName && (
                <>
                  <br />
                  📎 Archivo adjunto guardado: {result.uploadedName}
                </>
              )}
              {result.firmaHash && (
                <>
                  <br />
                  ✍️ Firma electrónica cifrada y registrada · SHA-256:{' '}
                  <code>{result.firmaHash.slice(0, 16)}…</code>
                </>
              )}
              {result.firmaWarning && (
                <>
                  <br />
                  ⚠️ {result.firmaWarning}
                </>
              )}
              <br />
              <button
                className="secondary"
                type="button"
                style={{ marginTop: 8 }}
                onClick={() => copyFolio(result.folio)}
              >
                Copiar folio
              </button>
            </div>
          )}
        </div>
      </div>

      <SignatureModal
        open={sigModalOpen}
        onSave={(dataUrl) => {
          setSigData(dataUrl);
          setSigModalOpen(false);
        }}
        onCancel={() => {
          setSigModalOpen(false);
          setNeedSig(false);
          setSigData(null);
        }}
      />
    </section>
  );
}
