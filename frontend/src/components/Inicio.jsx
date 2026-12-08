import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../api';
import ConsultaFolio from './ConsultaFolio';

export default function Inicio() {
  const navigate = useNavigate();
  const [stats, setStats] = useState({ total: 0, pendientes: 0, resueltas: 0 });

  useEffect(() => {
    let active = true;
    async function loadStats() {
      try {
        const { data } = await api.get('/solicitudes/estadisticas');
        if (active && data && typeof data.total === 'number') {
          setStats({
            total: data.total,
            pendientes: data.pendientes ?? 0,
            resueltas: data.resueltas ?? 0,
          });
          return;
        }
      } catch {
        // Fallback a GET /api/solicitudes (Fase 3)
      }
      try {
        const { data } = await api.get('/solicitudes');
        if (active && Array.isArray(data)) {
          const done = data.filter((r) => ['Resuelto', 'Archivado'].includes(r.status)).length;
          setStats({
            total: data.length,
            pendientes: data.length - done,
            resueltas: done,
          });
        }
      } catch {
        // Si la API no está arriba aún, conserva 0
      }
    }
    loadStats();
    return () => {
      active = false;
    };
  }, []);

  return (
    <section id="inicio" className="section active">
      <div className="hero">
        <div>
          <span className="new-tag">Nuevo: chatbot de ayuda, calendario y firma digital</span>
          <h2>Un espacio sindical cercano a ti</h2>
          <p>
            Consulta información, descarga manuales, presenta solicitudes con firma digital, revisa
            el calendario de actividades y resuelve dudas con el asistente virtual, todo en un solo
            lugar.
          </p>
        </div>
        <div className="hero-mark">142</div>
      </div>

      <div className="grid">
        <div className="tile" onClick={() => navigate('/biblioteca')}>
          <div className="ico">📚</div>
          <h3>Manuales y guías</h3>
          <p>Consulta documentos de referencia y formatos.</p>
        </div>
        <div className="tile" onClick={() => navigate('/tramites')}>
          <span className="flag">NUEVO</span>
          <div className="ico">📝</div>
          <h3>Trámites en línea</h3>
          <p>Registra solicitudes con folio y firma digital.</p>
        </div>
        <div className="tile" onClick={() => navigate('/buzon')}>
          <div className="ico">💬</div>
          <h3>Buzón de atención</h3>
          <p>Comparte sugerencias, quejas y reportes.</p>
        </div>
        <div className="tile" onClick={() => navigate('/calendario')}>
          <span className="flag">NUEVO</span>
          <div className="ico">📅</div>
          <h3>Calendario</h3>
          <p>Asambleas, citas y fechas importantes.</p>
        </div>
      </div>

      <div className="stats">
        <div className="stat">
          <strong id="countAll">{stats.total}</strong>
          <span>Solicitudes registradas en este prototipo</span>
        </div>
        <div className="stat">
          <strong id="countPending">{stats.pendientes}</strong>
          <span>En seguimiento</span>
        </div>
        <div className="stat">
          <strong id="countDone">{stats.resueltas}</strong>
          <span>Resueltas</span>
        </div>
        <div className="stat">
          <strong>8</strong>
          <span>Áreas sindicales</span>
        </div>
      </div>

      <div className="cols">
        <div className="panel">
          <h2>📢 Avisos y comunicados</h2>
          <div className="notice green">
            <strong>Actualización visual v2:</strong> esta versión incorpora el asistente virtual
            (botón rojo abajo a la derecha), la sección de calendario y la firma electrónica simple
            en el registro de trámites. El panel de trabajo ahora simula el acceso con contraseña.
          </div>
          <div className="item">
            <strong>Portal en etapa de prototipo</strong>
            <small>Sección 142 · Aviso demostrativo</small>
            <p>
              La plataforma está diseñada para concentrar información y facilitar la atención
              digital.
            </p>
          </div>
        </div>
        <ConsultaFolio />
      </div>
    </section>
  );
}
