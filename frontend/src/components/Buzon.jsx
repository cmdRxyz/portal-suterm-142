import { useState } from 'react';
import api from '../api';
import { AREAS_DEFAULT } from '../constants';

export default function Buzon() {
  const [type, setType] = useState('');
  const [areaId, setAreaId] = useState('');
  const [description, setDescription] = useState('');
  const [contact, setContact] = useState('');
  const [anon, setAnon] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setResult(null);

    try {
      const { data } = await api.post('/solicitudes', {
        tipo: type,
        area_id: Number(areaId),
        descripcion: description,
        contacto: anon ? null : contact.trim() || null,
        anonima: anon,
      });

      const areaNombre =
        AREAS_DEFAULT.find((a) => a.id === Number(areaId))?.nombre || `Área ${areaId}`;

      setResult({ folio: data.folio, area: areaNombre });
      setType('');
      setAreaId('');
      setDescription('');
      setContact('');
      setAnon(false);
    } catch (err) {
      setError(
        err?.response?.data?.detail ||
          'No se pudo enviar el mensaje al buzón. Verifica que el backend esté activo.'
      );
    }
  };

  return (
    <section id="buzon" className="section active">
      <div className="panel">
        <h2>Buzón de sugerencias, quejas y comentarios</h2>
        <form id="feedbackForm" onSubmit={handleSubmit}>
          <div className="formrow">
            <div>
              <label>Tipo de mensaje</label>
              <select
                name="type"
                value={type}
                onChange={(e) => setType(e.target.value)}
                required
              >
                <option value="">Selecciona…</option>
                <option>Sugerencia</option>
                <option>Queja</option>
                <option>Reconocimiento</option>
                <option>Reporte</option>
              </select>
            </div>
            <div>
              <label>Área relacionada</label>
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
          <label>Mensaje</label>
          <textarea
            name="description"
            required
            placeholder="Escribe tu comentario…"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
          />
          <div className="formrow">
            <div>
              <label>Contacto (opcional)</label>
              <input
                name="contact"
                placeholder="Correo o teléfono"
                value={contact}
                onChange={(e) => setContact(e.target.value)}
                disabled={anon}
              />
            </div>
            <div>
              <label className="checkrow" style={{ marginTop: 24 }}>
                <input
                  type="checkbox"
                  name="anon"
                  checked={anon}
                  onChange={(e) => setAnon(e.target.checked)}
                />{' '}
                Enviar de forma anónima
              </label>
            </div>
          </div>
          <button className="primary" type="submit">
            Enviar al buzón
          </button>
        </form>
        <div id="feedbackResult">
          {error && (
            <div className="notice" style={{ marginTop: 15 }}>
              {error}
            </div>
          )}
          {result && (
            <div className="notice" style={{ marginTop: 15 }}>
              Mensaje registrado. Folio: <strong>{result.folio}</strong> · Área: {result.area}
            </div>
          )}
        </div>
        <p className="notice">
          <strong>Privacidad:</strong> este prototipo no ofrece anonimato ni manejo seguro de
          expedientes. En la versión de producción se definirán avisos de privacidad, controles de
          acceso y canales restringidos para asuntos sensibles.
        </p>
      </div>
    </section>
  );
}
