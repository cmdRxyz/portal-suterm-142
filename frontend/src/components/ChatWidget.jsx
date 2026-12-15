import { useEffect, useRef, useState } from 'react';
import api from '../api';

const QUICK_CHIPS = [
  '¿Cómo registro un trámite?',
  '¿Qué es un folio?',
  '¿Cómo firmo digitalmente?',
  'Calendario de asambleas',
];

function localBotReply(texto) {
  const q = texto.toLowerCase();
  const year = new Date().getFullYear();
  if (q.includes('folio')) {
    return `Cada solicitud genera un folio único como S142-${year}-00001. Úsalo en la sección Inicio → “Consulta tu folio” para ver su estado.`;
  }
  if (
    q.includes('registrarme') ||
    q.includes('registrarse') ||
    q.includes('crear cuenta') ||
    q.includes('nueva cuenta') ||
    q.includes('mi cuenta') ||
    q.includes('registro en el portal') ||
    q.includes('registrar en el portal') ||
    q.includes('iniciar sesión') ||
    q.includes('iniciar sesion')
  ) {
    return 'Para registrarte en el portal, presiona “📝 Registrarse” en la esquina superior derecha, ingresa tu usuario, contraseña, rol y área, y luego inicia sesión.';
  }
  if (q.includes('trámite') || q.includes('tramite') || q.includes('solicitud')) {
    return 'Entra a Trámites → llena el formulario con tipo, secretaría destino y descripción → presiona “Registrar y generar folio”. Recibirás un folio para dar seguimiento.';
  }
  if (q.includes('firma') || q.includes('firmar')) {
    return 'Al registrar un trámite activa la casilla “requiere mi firma electrónica” y dibuja tu firma en el recuadro.';
  }
  if (q.includes('calendario') || q.includes('asamblea') || q.includes('cita')) {
    return 'La sección Calendario muestra asambleas, citas y eventos del mes.';
  }
  if (q.includes('buzón') || q.includes('buzon') || q.includes('queja') || q.includes('sugerencia')) {
    return 'En “Sugerencias y quejas” puedes enviar mensajes de forma identificada o anónima. Todo mensaje genera folio para seguimiento.';
  }
  if (q.includes('biblioteca') || q.includes('manual') || q.includes('contrato')) {
    return 'En la sección Biblioteca puedes buscar y descargar los manuales y documentos oficiales disponibles.';
  }
  if (q.includes('hola') || q.includes('buenas')) {
    return '¡Hola! ¿En qué puedo ayudarte hoy?';
  }
  return 'Orientación básica (sin conexión con el servidor): puedo orientarte sobre registro de trámites, consulta de folios, firma digital, calendario, biblioteca y buzón.';
}

export default function ChatWidget() {
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState([]);
  const [typing, setTyping] = useState(false);
  const [text, setText] = useState('');
  const [folio, setFolio] = useState('');
  const [showChips, setShowChips] = useState(false);
  const bodyRef = useRef(null);
  const initializedRef = useRef(false);

  useEffect(() => {
    if (bodyRef.current) {
      bodyRef.current.scrollTop = bodyRef.current.scrollHeight;
    }
  }, [messages, typing]);

  const botSay = (reply) => {
    setTyping(true);
    setTimeout(() => {
      setTyping(false);
      setMessages((prev) => [...prev, { cls: 'bot', txt: reply }]);
    }, 350);
  };

  const toggleChat = () => {
    const next = !open;
    setOpen(next);
    if (next && !initializedRef.current) {
      initializedRef.current = true;
      botSay(
        '¡Hola! Soy el asistente virtual de la Sección 142. Puedo responder con base en los manuales oficiales, orientarte sobre el portal o consultar un folio si iniciaste sesión.'
      );
    }
  };

  const sendUser = async (raw) => {
    const clean = raw.trim();
    const folioTrimmed = folio.trim();
    if (!clean || typing) return;
    const label = folioTrimmed ? `[${folioTrimmed}] ${clean}` : clean;
    setMessages((prev) => [...prev, { cls: 'user', txt: label }]);
    setText('');
    setTyping(true);

    try {
      const payload = folioTrimmed ? { texto: clean, folio: folioTrimmed } : { texto: clean };
      const { data } = await api.post('/chat', payload);
      if (data?.respuesta) {
        setMessages((prev) => [...prev, { cls: 'bot', txt: data.respuesta }]);
        return;
      }
      setMessages((prev) => [...prev, { cls: 'bot', txt: localBotReply(clean) }]);
    } catch (err) {
      const status = err?.response?.status;
      const detail = err?.response?.data?.detail;
      if (status && status < 500 && typeof detail === 'string' && detail.trim()) {
        setMessages((prev) => [...prev, { cls: 'bot', txt: detail }]);
        return;
      }
      setMessages((prev) => [...prev, { cls: 'bot', txt: localBotReply(clean) }]);
    } finally {
      setTyping(false);
    }
  };

  return (
    <>
      <button
        className="chat-fab"
        id="chatFab"
        title="Asistente virtual"
        onClick={toggleChat}
      >
        🤖
      </button>
      <div className={`chat-panel ${open ? 'open' : ''}`} id="chatPanel">
        <div className="chat-head">
          <div className="avatar">🤖</div>
          <div>
            <h4>Asistente S142</h4>
            <small>En línea · Manuales y orientación</small>
          </div>
          <button className="x" id="chatClose" onClick={() => setOpen(false)}>
            ✕
          </button>
        </div>
        <div className="chat-body" id="chatBody" ref={bodyRef}>
          {messages.map((m, idx) => (
            <div className={`msg ${m.cls}`} key={idx} style={{ whiteSpace: 'pre-line' }}>
              {m.txt}
            </div>
          ))}
          {typing && <div className="msg bot typing">Escribiendo…</div>}
        </div>
        <div
          style={{
            borderTop: '1px solid var(--line)',
            background: '#fff',
          }}
        >
          <button
            type="button"
            id="toggleQuickChips"
            onClick={() => setShowChips((prev) => !prev)}
            style={{
              width: '100%',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              padding: '6px 12px',
              background: 'transparent',
              border: 0,
              fontSize: 12,
              fontWeight: 600,
              color: 'var(--muted)',
              cursor: 'pointer',
            }}
          >
            <span>💡 Preguntas rápidas</span>
            <span>{showChips ? '▴' : '▾'}</span>
          </button>
          {showChips && (
            <div className="chips" id="chips" style={{ borderTop: 0, paddingTop: 2 }}>
              {QUICK_CHIPS.map((q) => (
                <button
                  className="chip"
                  key={q}
                  type="button"
                  onClick={() => {
                    setShowChips(false);
                    sendUser(q);
                  }}
                >
                  {q}
                </button>
              ))}
            </div>
          )}
        </div>
        <div
          style={{
            padding: '6px 10px 0',
            borderTop: '1px solid var(--line)',
            background: '#fff',
          }}
        >
          <input
            id="chatFolio"
            aria-label="Folio opcional para consulta con sesión"
            placeholder="Folio opcional (requiere sesión, ej. S142-2026-00001)"
            value={folio}
            onChange={(e) => setFolio(e.target.value)}
            style={{ width: '100%', fontSize: 12, padding: '6px 9px' }}
          />
        </div>
        <div className="chat-input" style={{ borderTop: 0 }}>
          <input
            id="chatText"
            placeholder="Escribe tu duda…"
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter') sendUser(text);
            }}
          />
          <button id="chatSend" type="button" onClick={() => sendUser(text)}>
            Enviar
          </button>
        </div>
      </div>
    </>
  );
}
