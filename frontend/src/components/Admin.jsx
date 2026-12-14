import { useEffect, useRef, useState } from 'react';
import api from '../api';
import { AREAS_DEFAULT, STATE_NAMES } from '../constants';

export default function Admin({ user, adminDemo, onEnableDemo, onOpenLogin }) {
  const [filterArea, setFilterArea] = useState('');
  const [filterStatus, setFilterStatus] = useState('');
  const [records, setRecords] = useState([]);
  const [responsables, setResponsables] = useState({});
  const [loading, setLoading] = useState(false);
  const [firmasBySolicitud, setFirmasBySolicitud] = useState({});
  const objectUrlsRef = useRef([]);

  const unlocked = Boolean(user || adminDemo);

  useEffect(() => {
    const urls = objectUrlsRef.current;
    return () => {
      urls.forEach((url) => URL.revokeObjectURL(url));
    };
  }, []);

  const areaNombre = (areaId) =>
    AREAS_DEFAULT.find((a) => a.id === areaId)?.nombre || `Área ${areaId}`;

  const fetchRecords = async () => {
    try {
      const params = {};
      if (filterArea) params.area_id = Number(filterArea);
      if (filterStatus) params.status = filterStatus;
      const { data } = await api.get('/solicitudes', { params });
      setRecords(Array.isArray(data) ? data : []);
    } catch {
      setRecords([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (!unlocked) return;
    let active = true;
    const params = {};
    if (filterArea) params.area_id = Number(filterArea);
    if (filterStatus) params.status = filterStatus;

    api
      .get('/solicitudes', { params })
      .then(({ data }) => {
        if (active) setRecords(Array.isArray(data) ? data : []);
      })
      .catch(() => {
        if (active) setRecords([]);
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [unlocked, filterArea, filterStatus]);

  const handleStatusChange = async (solicitudId, nuevoEstado) => {
    try {
      await api.patch(`/solicitudes/${solicitudId}/estado`, {
        estado: nuevoEstado,
        responsable: responsables[solicitudId] || user?.username || 'Comité',
        comentario: 'Actualizado desde el panel de trabajo',
      });
      await fetchRecords();
    } catch {
      alert('No se pudo actualizar el estado de la solicitud.');
    }
  };

  const handleLoadFirmas = async (solicitudId) => {
    if (!user) {
      alert('Inicia sesión con tu cuenta autorizada para consultar y verificar firmas.');
      return;
    }
    setFirmasBySolicitud((prev) => ({
      ...prev,
      [solicitudId]: { ...(prev[solicitudId] || {}), loading: true, error: '' },
    }));
    try {
      const { data: firmas } = await api.get(`/firma/solicitud/${solicitudId}`);
      const enriched = await Promise.all(
        (Array.isArray(firmas) ? firmas : []).map(async (f) => {
          let verificacion = null;
          let imageUrl = null;
          try {
            const verRes = await api.get(`/firma/${f.id}/verificar`);
            verificacion = verRes.data;
          } catch {
            verificacion = { integra: false, detalle: 'No se pudo verificar la integridad.' };
          }
          if (verificacion?.integra) {
            try {
              const imgRes = await api.get(`/firma/${f.id}/imagen`, { responseType: 'blob' });
              imageUrl = URL.createObjectURL(imgRes.data);
              objectUrlsRef.current.push(imageUrl);
            } catch {
              imageUrl = null;
            }
          }
          return { ...f, verificacion, imageUrl };
        })
      );
      setFirmasBySolicitud((prev) => ({
        ...prev,
        [solicitudId]: { loading: false, items: enriched, loaded: true, error: '' },
      }));
    } catch (err) {
      const detail =
        err?.response?.data?.detail || 'No se pudieron consultar las firmas de esta solicitud.';
      setFirmasBySolicitud((prev) => ({
        ...prev,
        [solicitudId]: { loading: false, items: [], loaded: true, error: detail },
      }));
    }
  };

  return (
    <section id="admin" className="section active">
      <div className="panel">
        <h2>Panel de trabajo</h2>
        <p className="notice">
          Esta vista requiere inicio de sesión con permisos por secretaría (versión real: Keycloak o
          JWT con roles).
        </p>

        {!unlocked ? (
          <div className="gate" id="adminGate">
            <div className="lock">🔐</div>
            <h3>Acceso restringido</h3>
            <p>
              Inicia sesión para gestionar solicitudes. Puedes usar el modo demostración para
              revisar la interfaz de trabajo.
            </p>
            <button className="primary" id="gateLogin" type="button" onClick={onOpenLogin}>
              Iniciar sesión
            </button>{' '}
            <button className="secondary" id="gateDemo" type="button" onClick={onEnableDemo}>
              Vista demostrativa
            </button>
          </div>
        ) : (
          <div id="adminContent">
            <div className="toolbar">
              <select
                id="filterArea"
                value={filterArea}
                onChange={(e) => setFilterArea(e.target.value)}
              >
                <option value="">Todas las áreas</option>
                {AREAS_DEFAULT.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.nombre}
                  </option>
                ))}
              </select>
              <select
                id="filterStatus"
                value={filterStatus}
                onChange={(e) => setFilterStatus(e.target.value)}
              >
                <option value="">Todos los estados</option>
                {STATE_NAMES.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </div>
            <div id="adminList" className="list">
              {loading && <p className="empty">Cargando solicitudes…</p>}
              {!loading && records.length === 0 && (
                <p className="empty">
                  Todavía no hay solicitudes. Los registros creados aparecerán aquí.
                </p>
              )}
              {!loading &&
                records.map((r) => (
                  <div className="item" key={r.id}>
                    <strong>
                      {r.folio} · {r.tipo}
                    </strong>
                    <small>
                      {new Date(r.created_at).toLocaleString('es-MX')} · {areaNombre(r.area_id)} ·{' '}
                      {r.anonima ? 'Anónima' : r.contacto || 'No proporcionado'}
                    </small>
                    <p>{r.descripcion}</p>
                    <div className="formrow">
                      <div>
                        <label>Actualizar estado</label>
                        <select
                          value={r.status}
                          onChange={(e) => handleStatusChange(r.id, e.target.value)}
                        >
                          {STATE_NAMES.map((s) => (
                            <option key={s} value={s}>
                              {s}
                            </option>
                          ))}
                        </select>
                      </div>
                      <div>
                        <label>Responsable (demostración)</label>
                        <input
                          placeholder="Nombre del responsable"
                          value={responsables[r.id] || ''}
                          onChange={(e) =>
                            setResponsables((prev) => ({ ...prev, [r.id]: e.target.value }))
                          }
                        />
                      </div>
                    </div>
                    <p style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
                      <span className="badge">{r.status}</span>
                      {user && (
                        <button
                          className="secondary"
                          type="button"
                          onClick={() => handleLoadFirmas(r.id)}
                          disabled={Boolean(firmasBySolicitud[r.id]?.loading)}
                        >
                          {firmasBySolicitud[r.id]?.loading
                            ? 'Verificando firma…'
                            : '✍️ Ver / verificar firma'}
                        </button>
                      )}
                    </p>
                    {firmasBySolicitud[r.id]?.error && (
                      <p style={{ color: '#b42318', fontSize: 13 }}>
                        {firmasBySolicitud[r.id].error}
                      </p>
                    )}
                    {firmasBySolicitud[r.id]?.loaded &&
                      !firmasBySolicitud[r.id]?.error &&
                      firmasBySolicitud[r.id].items.length === 0 && (
                        <p style={{ color: 'var(--muted)', fontSize: 13 }}>
                          Esta solicitud no tiene firma electrónica registrada.
                        </p>
                      )}
                    {firmasBySolicitud[r.id]?.items?.map((f) => (
                      <div
                        key={f.id}
                        className="sig-preview"
                        style={{ marginTop: 8, alignItems: 'flex-start' }}
                      >
                        {f.imageUrl && (
                          <img src={f.imageUrl} alt={`Firma electrónica #${f.id}`} />
                        )}
                        <div style={{ fontSize: 13 }}>
                          <strong>
                            {f.verificacion?.integra
                              ? '✅ Firma íntegra (SHA-256 verificado)'
                              : '⚠️ Alerta de integridad'}
                          </strong>
                          <br />
                          <small style={{ color: 'var(--muted)' }}>
                            Fecha: {new Date(f.firmado_en).toLocaleString('es-MX')} · IP:{' '}
                            {f.ip || 'N/D'}
                          </small>
                          <br />
                          <small style={{ color: 'var(--muted)', wordBreak: 'break-all' }}>
                            SHA-256: <code>{f.hash_sha256}</code>
                          </small>
                          {f.imageUrl && (
                            <div style={{ marginTop: 6 }}>
                              <a
                                href={f.imageUrl}
                                download={`firma-${r.folio}-${f.id}.png`}
                                className="secondary"
                                style={{
                                  display: 'inline-block',
                                  padding: '4px 10px',
                                  textDecoration: 'none',
                                  fontSize: 12,
                                }}
                              >
                                Descargar PNG
                              </a>
                            </div>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                ))}
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
