import { useState } from 'react';
import api from '../api';
import { AREAS_DEFAULT } from '../constants';

export default function ConsultaFolio() {
  const [folioInput, setFolioInput] = useState('');
  const [resultado, setResultado] = useState(null);
  const [buscado, setBuscado] = useState(false);

  const areaNombre = (areaId) =>
    AREAS_DEFAULT.find((a) => a.id === areaId)?.nombre || `Área ${areaId}`;

  const handleSubmit = async (e) => {
    e.preventDefault();
    const folio = folioInput.trim().toUpperCase();
    if (!folio) return;
    setBuscado(true);
    try {
      const { data } = await api.get(`/solicitudes/folio/${encodeURIComponent(folio)}`);
      setResultado(data);
    } catch {
      setResultado(null);
    }
  };

  return (
    <div className="panel">
      <h2>🔎 Consulta tu folio</h2>
      <form id="lookupForm" onSubmit={handleSubmit}>
        <label htmlFor="lookup">Folio de solicitud</label>
        <input
          id="lookup"
          placeholder="Ej. S142-2026-00001"
          value={folioInput}
          onChange={(e) => setFolioInput(e.target.value)}
          required
        />
        <button className="primary" type="submit">
          Consultar
        </button>
      </form>
      <div id="lookupResult">
        {buscado && resultado && (
          <div className="item" style={{ marginTop: 12 }}>
            <strong>{resultado.folio}</strong>
            <br />
            {areaNombre(resultado.area_id)}
            <br />
            <span className="badge">{resultado.status}</span>
            <p>{resultado.descripcion}</p>
            <small>
              Registrado: {new Date(resultado.created_at).toLocaleString('es-MX')}
            </small>
          </div>
        )}
        {buscado && !resultado && (
          <p className="empty">No se encontró el folio en los registros.</p>
        )}
      </div>
    </div>
  );
}
