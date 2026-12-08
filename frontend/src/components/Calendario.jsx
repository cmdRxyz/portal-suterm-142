import { useEffect, useMemo, useState } from 'react';
import FullCalendar from '@fullcalendar/react';
import dayGridPlugin from '@fullcalendar/daygrid';
import interactionPlugin from '@fullcalendar/interaction';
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
    },
    {
      id: 'sample-2',
      title: 'Cita: revisión de folio',
      start: `${y}-${m}-15`,
      backgroundColor: '#ddf3e9',
      borderColor: '#ddf3e9',
      textColor: '#0d5c3a',
    },
    {
      id: 'sample-3',
      title: 'Taller de capacitación',
      start: `${y}-${m}-15`,
      backgroundColor: '#fbeed7',
      borderColor: '#fbeed7',
      textColor: '#7a4a08',
    },
    {
      id: 'sample-4',
      title: 'Comité de Honor y Justicia (privado)',
      start: `${y}-${m}-22`,
      backgroundColor: '#fde8e8',
      borderColor: '#fde8e8',
      textColor: '#8f1d1d',
    },
    {
      id: 'sample-5',
      title: 'Evento social: convivio',
      start: `${y}-${m}-28`,
      backgroundColor: '#fbeed7',
      borderColor: '#fbeed7',
      textColor: '#7a4a08',
    },
  ];
}

export default function Calendario() {
  const fallbackEvents = useMemo(() => buildSampleEvents(), []);
  const [events, setEvents] = useState(fallbackEvents);

  useEffect(() => {
    let active = true;
    api
      .get('/calendario')
      .then(({ data }) => {
        if (active && Array.isArray(data)) {
          setEvents(
            data.map((ev) => ({
              id: String(ev.id),
              title: ev.titulo,
              start: ev.fecha_inicio,
              end: ev.fecha_fin || undefined,
              backgroundColor:
                ev.tipo === 'cita' ? '#ddf3e9' : ev.tipo === 'social' ? '#fbeed7' : '#fde8e8',
              borderColor: 'transparent',
              textColor:
                ev.tipo === 'cita' ? '#0d5c3a' : ev.tipo === 'social' ? '#7a4a08' : '#8f1d1d',
            }))
          );
        }
      })
      .catch(() => {
        // Conserva eventos de ejemplo hasta implementar Fase 9
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <section id="calendario" className="section active">
      <div className="panel">
        <h2>Calendario de actividades</h2>
        <p>
          Vista mensual de ejemplo. En la versión real se conectará con un calendario compartido y
          las citas se podrán ligar a folios de trámite.
        </p>
        <FullCalendar
          plugins={[dayGridPlugin, interactionPlugin]}
          initialView="dayGridMonth"
          locale="es"
          headerToolbar={{
            left: 'prev,today,next',
            center: 'title',
            right: '',
          }}
          buttonText={{
            today: 'Hoy',
          }}
          events={events}
          height="auto"
        />
        <div style={{ marginTop: 14, display: 'flex', gap: 16, flexWrap: 'wrap' }}>
          <span className="badge">Asamblea</span>
          <span className="badge green">Cita / trámite</span>
          <span className="badge amber">Evento social</span>
        </div>
      </div>
    </section>
  );
}
