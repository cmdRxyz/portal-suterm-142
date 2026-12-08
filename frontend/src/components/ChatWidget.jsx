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
  if (q.includes('trámite') || q.includes('solicitud') || q.includes('registro')) {
    return 'Entra a Trámites → llena el formulario con tipo, secretaría destino y descripción → presiona “Registrar y generar folio”. Recibirás un folio para dar seguimiento.';
  }
  if (q.includes('firma') || q.includes('firmar')) {
    return 'Al registrar un trámite activa la casilla “requiere mi firma electrónica” y dibuja tu firma en el recuadro. En producción se cifra y se vincula a tu identidad y fecha.';
  }
  if (q.includes('calendario') || q.includes('asamblea') || q.includes('cita')) {
    return 'La sección Calendario muestra asambleas, citas y eventos del mes. En la versión real podrás agendar citas ligadas a tus folios.';
  }
  if (q.includes('buzón') || q.includes('queja') || q.includes('sugerencia')) {
    return 'En “Sugerencias y quejas” puedes enviar mensajes de forma identificada o anónima. Todo mensaje genera folio para seguimiento.';
  }
  if (q.includes('hola') || q.includes('buenas')) {
    return '¡Hola! ¿En qué puedo ayudarte hoy?';
  }
  return 'Puedo orientarte sobre: registro de trámites, consulta de folios, firma digital, calendario y buzón. En producción me conectaré a los manuales y expedientes para darte respuestas con datos reales.';
}

export default function ChatWidget() {
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState([]);
  const [typing, setTyping] = useState(false);
  const [text, setText] = useState('');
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
    }, 550);
  };

  const toggleChat = () => {
    const next = !open;
    setOpen(next);
    if (next && !initializedRef.current) {
      initializedRef.current = true;
      botSay(
        '¡Hola! Soy el asistente virtual de la Sección 142. Puedo orientarte sobre trámites, folios, calendario y biblioteca (respuestas de demostración).'
      );
    }
  };

  const sendUser = async (raw) => {
    const clean = raw.trim();
    if (!clean) return;
    setMessages((prev) => [...prev, { cls: 'user', txt: clean }]);
    setText('');

    try {
      const { data } = await api.post('/chat', { texto: clean });
      if (data?.respuesta) {
        botSay(data.respuesta);
        return;
      }
    } catch {
      // Fallback al motor de reglas local mientras se implementa Fase 7
    }
    botSay(localBotReply(clean));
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
            <small>En línea · respuestas de demostración</small>
          </div>
          <button className="x" id="chatClose" onClick={() => setOpen(false)}>
            ✕
          </button>
        </div>
        <div className="chat-body" id="chatBody" ref={bodyRef}>
          {messages.map((m, idx) => (
            <div className={`msg ${m.cls}`} key={idx}>
              {m.txt}
            </div>
          ))}
          {typing && <div className="msg bot typing">Escribiendo…</div>}
        </div>
        <div className="chips" id="chips">
          {QUICK_CHIPS.map((q) => (
            <button className="chip" key={q} type="button" onClick={() => sendUser(q)}>
              {q}
            </button>
          ))}
        </div>
        <div className="chat-input">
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
