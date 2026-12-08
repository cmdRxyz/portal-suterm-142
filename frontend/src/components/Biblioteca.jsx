import { useEffect, useState } from 'react';
import api from '../api';
import { SAMPLE_DOCS } from '../constants';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

export default function Biblioteca() {
  const [search, setSearch] = useState('');
  const [docs, setDocs] = useState(SAMPLE_DOCS);

  useEffect(() => {
    let active = true;
    api
      .get('/archivos', { params: { tipo: 'manual' } })
      .then(({ data }) => {
        if (active && Array.isArray(data) && data.length > 0) {
          setDocs(
            data.map((d) => ({
              id: d.id,
              nombre: d.nombre,
              categoria: 'Manual oficial · Disponible para descarga',
              search: d.nombre.toLowerCase(),
              downloadable: true,
            }))
          );
        }
      })
      .catch(() => {
        // Conserva catálogo demostrativo si no hay conexión con la API
      });
    return () => {
      active = false;
    };
  }, []);

  const q = search.trim().toLowerCase();
  const filtered = docs.filter(
    (d) =>
      !q ||
      d.search.includes(q) ||
      d.nombre.toLowerCase().includes(q) ||
      d.categoria.toLowerCase().includes(q)
  );

  return (
    <section id="biblioteca" className="section active">
      <div className="panel">
        <h2>Biblioteca digital</h2>
        <p>
          Consulta y descarga de documentos y manuales disponibles en el portal.
        </p>
        <div className="toolbar">
          <input
            id="docSearch"
            placeholder="Buscar documento o categoría…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <div className="list" id="docs">
          {filtered.map((doc) => (
            <div
              className="item doc"
              key={doc.id}
              style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12 }}
            >
              <div>
                <strong>📄 {doc.nombre}</strong>
                <small>{doc.categoria}</small>
              </div>
              {doc.downloadable && (
                <a
                  className="secondary"
                  style={{ textDecoration: 'none', color: 'inherit', whiteSpace: 'nowrap', padding: '8px 12px', border: '1px solid var(--line)', borderRadius: 9 }}
                  href={`${API_BASE}/archivos/${doc.id}/descargar`}
                  target="_blank"
                  rel="noreferrer"
                >
                  Descargar
                </a>
              )}
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
