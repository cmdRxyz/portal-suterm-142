import { useCallback, useEffect, useMemo, useState } from 'react';
import FullCalendar from '@fullcalendar/react';
import dayGridPlugin from '@fullcalendar/react/daygrid';
import interactionPlugin from '@fullcalendar/react/interaction';
import '@fullcalendar/react/skeleton.css';
import '@fullcalendar/react/themes/classic/theme.css';
import '@fullcalendar/react/themes/classic/palette.css';
import api from '../api';

function buildSampleEvents() {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, '0');
  return [
    {
      id: 'sample-1',
      title: 'Asamblea general 10:00 h',
      start: `${y}-${m}-10`,
      backgroundColor: '#fde8e8',
      borderColor: '#fde8e8',
      textColor: '#8f1d1d',
      extendedProps: { tipo: 'asamblea', publico: true, folio: null, isSample: true },
    },
    {
      id: 'sample-2',
      title: 'Cita: revisión de folio',
      start: `${y}-${m}-15`,
      backgroundColor: '#ddf3e9',
      borderColor: '#ddf3e9',
      textColor: '#0d5c3a',
      extendedProps: { tipo: 'cita', publico: false, folio: null, isSample: true },
    },
    {
      id: 'sample-3',
      title: 'Taller de capacitación',
      start: `${y}-${m}-15`,
      backgroundColor: '#fbeed7',
      borderColor: '#fbeed7',
      textColor: '#7a4a08',
      extendedProps: { tipo: 'social', publico: true, folio: null, isSample: true },
    },
  ];
}

function mapApiEvent(ev) {
  const tipo = (ev.tipo || 'asamblea').toLowerCase();
  const bg = tipo === 'cita' ? '#ddf3e9' : tipo === 'social' ? '#fbeed7' : '#fde8e8';
  const fg = tipo === 'cita' ? '#0d5c3a' : tipo === 'social' ? '#7a4a08' : '#8f1d1d';
  const suffix = ev.folio ? ` · ${ev.folio}` : '';
  const privPrefix = ev.publico ? '' : '🔒 ';
  return {
    id: String(ev.id),
    title: `${privPrefix}${ev.titulo}${suffix}`,
    start: ev.fecha_inicio,
    end: ev.fecha_fin || undefined,
    backgroundColor: bg,
    borderColor: 'transparent',
    textColor: fg,
    extendedProps: {
      rawId: ev.id,
      rawTitle: ev.titulo,
      tipo: ev.tipo,
      folio: ev.folio || null,
      solicitud_id: ev.solicitud_id || null,
      publico: ev.publico,
      isSample: false,
    },
  };
}

export default function Calendario({ user }) {
  const fallbackEvents = useMemo(() => buildSampleEvents(), []);
  const [events, setEvents] = useState([]);
  const [offlineFallback, setOfflineFallback] = useState(false);
  const [selectedEvent, setSelectedEvent] = useState(null);

  const [titulo, setTitulo] = useState('');
  const [tipo, setTipo] = useState('cita');
  const [fechaInicio, setFechaInicio] = useState('');
  const [fechaFin, setFechaFin] = useState('');
  const [folio, setFolio] = useState('');
  const [publico, setPublico] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState('');
  const [error, setError] = useState('');

  const loadEvents = useCallback(async () => {
    try {
      const { data } = await api.get('/calendario');
      if (Array.isArray(data)) {
        setEvents(data.map(mapApiEvent));
        setOfflineFallback(false);
      }
    } catch {
      setEvents(fallbackEvents);
      setOfflineFallback(true);
    }
  }, [fallbackEvents]);

  useEffect(() => {
    loadEvents();
  }, [loadEvents, user]);

  const handleCreate = async (e) => {
    e.preventDefault();
    setError('');
    setFeedback('');
    setSubmitting(true);
    try {
      const payload = {
        titulo: titulo.trim(),
        tipo,
        fecha_inicio: new Date(fechaInicio).toISOString(),
        fecha_fin: fechaFin ? new Date(fechaFin).toISOString() : null,
        folio: folio.trim() || null,
        publico,
      };
      const { data } = await api.post('/calendario', payload);
      setFeedback(
        data.folio
          ? `Evento "${data.titulo}" agendado y vinculado al folio ${data.folio}.`
          : `Evento "${data.titulo}" agendado correctamente.`
      );
      setTitulo('');
      setFechaInicio('');
      setFechaFin('');
      setFolio('');
      setPublico(true);
      await loadEvents();
    } catch (err) {
      setError(
        err?.response?.data?.detail ||
          'No se pudo agendar el evento. Verifica los datos e intenta de nuevo.'
      );
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (rawId) => {
    setError('');
    setFeedback('');
    try {
      await api.delete(`/calendario/${rawId}`);
      setSelectedEvent(null);
      setFeedback('Evento eliminado del calendario.');
      await loadEvents();
    } catch (err) {
      setError(err?.response?.data?.detail || 'No se pudo eliminar el evento.');
    }
  };

  return (
    <section id="calendario" className="section active">
      <div className="panel">
        <h2>Calendario de actividades y citas</h2>
        <p>
          Consulta las asambleas y actividades públicas del sindicato.
          {user
            ? ' Como usuario autenticado también puedes ver eventos privados y agendar citas ligadas a folios.'
            : ' Inicia sesión para ver sesiones privadas y agendar citas vinculadas a folios.'}
        </p>
        {offlineFallback && (
          <p className="notice" style={{ marginBottom: 12 }}>
            Sin conexión con el servidor: se muestran eventos de ejemplo.
          </p>
        )}

        <FullCalendar
          plugins={[dayGridPlugin, interactionPlugin]}
          initialView="dayGridMonth"
          locale="es"
          headerToolbar={{
            left: 'prev,today,next',
            center: 'title',
            right: '',
          }}
          events={events}
          eventClick={(info) => {
            setSelectedEvent({
              id: info.event.id,
              title: info.event.extendedProps?.rawTitle || info.event.title,
              start: info.event.start,
              end: info.event.end,
              ...info.event.extendedProps,
            });
          }}
          height="auto"
        />

        <div style={{ marginTop: 14, display: 'flex', gap: 16, flexWrap: 'wrap' }}>
          <span className="badge">Asamblea</span>
          <span className="badge green">Cita / trámite</span>
          <span className="badge amber">Evento social</span>
        </div>

        {selectedEvent && (
          <div className="notice" style={{ marginTop: 14 }}>
            <strong>{selectedEvent.title}</strong>
            <br />
            <small>
              Tipo: {selectedEvent.tipo || 'N/D'} · Visibilidad:{' '}
              {selectedEvent.publico ? 'Público' : 'Privado'}
              {selectedEvent.folio ? ` · Folio vinculado: ${selectedEvent.folio}` : ''}
            </small>
            {selectedEvent.start && (
              <>
                <br />
                <small>
                  Inicio: {selectedEvent.start.toLocaleString('es-MX')}
                  {selectedEvent.end ? ` · Fin: ${selectedEvent.end.toLocaleString('es-MX')}` : ''}
                </small>
              </>
            )}
            <div style={{ display: 'flex', gap: 8, marginTop: 8 }}>
              {user && !selectedEvent.isSample && selectedEvent.rawId && (
                <button
                  className="secondary"
                  type="button"
                  onClick={() => handleDelete(selectedEvent.rawId)}
                >
                  Eliminar evento
                </button>
              )}
              <button
                className="secondary"
                type="button"
                onClick={() => setSelectedEvent(null)}
              >
                Cerrar
              </button>
            </div>
          </div>
        )}

        {user && (
          <form onSubmit={handleCreate} style={{ marginTop: 22 }}>
            <h3>Agendar evento o cita por folio</h3>
            <div className="formrow">
              <div>
                <label>Título del evento o cita</label>
                <input
                  required
                  maxLength={200}
                  placeholder="Ej. Cita de revisión de expediente"
                  value={titulo}
                  onChange={(e) => setTitulo(e.target.value)}
                />
              </div>
              <div>
                <label>Tipo</label>
                <select value={tipo} onChange={(e) => setTipo(e.target.value)}>
                  <option value="cita">Cita / trámite</option>
                  <option value="asamblea">Asamblea</option>
                  <option value="social">Evento social</option>
                </select>
              </div>
            </div>
            <div className="formrow">
              <div>
                <label>Fecha y hora de inicio</label>
                <input
                  type="datetime-local"
                  required
                  value={fechaInicio}
                  onChange={(e) => setFechaInicio(e.target.value)}
                />
              </div>
              <div>
                <label>Fecha y hora de fin (opcional)</label>
                <input
                  type="datetime-local"
                  value={fechaFin}
                  onChange={(e) => setFechaFin(e.target.value)}
                />
              </div>
            </div>
            <div className="formrow">
              <div>
                <label>Folio vinculado (opcional)</label>
                <input
                  placeholder="Ej. S142-2026-00001"
                  value={folio}
                  onChange={(e) => setFolio(e.target.value)}
                />
              </div>
              <div className="checkrow" style={{ alignSelf: 'end', paddingBottom: 8 }}>
                <input
                  type="checkbox"
                  id="evPublico"
                  checked={publico}
                  onChange={(e) => setPublico(e.target.checked)}
                />
                <label htmlFor="evPublico" style={{ fontWeight: 500 }}>
                  Evento visible para todos (público)
                </label>
              </div>
            </div>
            <button className="primary" type="submit" disabled={submitting}>
              {submitting ? 'Guardando…' : 'Agendar en calendario'}
            </button>
            {feedback && (
              <div className="notice" style={{ marginTop: 12 }}>
                {feedback}
              </div>
            )}
            {error && (
              <div className="notice" style={{ marginTop: 12, color: '#b42318' }}>
                {error}
              </div>
            )}
          </form>
        )}
      </div>
    </section>
  );
}
