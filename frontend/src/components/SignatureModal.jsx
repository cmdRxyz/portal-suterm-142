import { useEffect, useRef, useState } from 'react';

export default function SignatureModal({ open, onSave, onCancel }) {
  const canvasRef = useRef(null);
  const drawingRef = useRef(false);
  const hasStrokeRef = useRef(false);
  const [warning, setWarning] = useState('');

  useEffect(() => {
    if (!open) return;
    hasStrokeRef.current = false;
    setWarning('');
    const timer = setTimeout(() => {
      const cvs = canvasRef.current;
      if (!cvs) return;
      const ctx = cvs.getContext('2d');
      cvs.width = cvs.offsetWidth * 2;
      cvs.height = 320;
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.scale(2, 2);
      ctx.lineWidth = 2.5;
      ctx.lineCap = 'round';
      ctx.strokeStyle = '#1d2939';
    }, 50);
    return () => clearTimeout(timer);
  }, [open]);

  const getPos = (e) => {
    const cvs = canvasRef.current;
    const r = cvs.getBoundingClientRect();
    const t = e.touches ? e.touches[0] : e;
    return { x: t.clientX - r.left, y: t.clientY - r.top };
  };

  const handleStart = (e) => {
    const cvs = canvasRef.current;
    const ctx = cvs.getContext('2d');
    const p = getPos(e);
    drawingRef.current = true;
    hasStrokeRef.current = true;
    if (warning) setWarning('');
    ctx.beginPath();
    ctx.moveTo(p.x, p.y);
    e.preventDefault();
  };

  const handleMove = (e) => {
    if (!drawingRef.current) return;
    const cvs = canvasRef.current;
    const ctx = cvs.getContext('2d');
    const p = getPos(e);
    ctx.lineTo(p.x, p.y);
    ctx.stroke();
    e.preventDefault();
  };

  const handleStop = () => {
    drawingRef.current = false;
  };

  const handleClear = () => {
    const cvs = canvasRef.current;
    if (!cvs) return;
    const ctx = cvs.getContext('2d');
    ctx.clearRect(0, 0, cvs.width, cvs.height);
    hasStrokeRef.current = false;
    setWarning('');
  };

  const handleSave = () => {
    const cvs = canvasRef.current;
    if (!cvs) return;
    if (!hasStrokeRef.current) {
      setWarning('Dibuja tu firma dentro del recuadro antes de aceptar.');
      return;
    }
    onSave(cvs.toDataURL('image/png'));
  };

  return (
    <div className={`modal-back ${open ? 'open' : ''}`} id="sigModal">
      <div className="modal">
        <h3>✍️ Firma electrónica</h3>
        <p className="hint">
          Dibuja tu firma dentro del recuadro. Al registrar tu trámite se cifra en el servidor y se
          vincula al folio con huella SHA-256, fecha/hora e IP de registro.
        </p>
        {warning && (
          <p style={{ color: '#b42318', fontSize: 13, marginBottom: 8 }}>{warning}</p>
        )}
        <canvas
          id="sigCanvas"
          ref={canvasRef}
          onMouseDown={handleStart}
          onMouseMove={handleMove}
          onMouseUp={handleStop}
          onMouseLeave={handleStop}
          onTouchStart={handleStart}
          onTouchMove={handleMove}
          onTouchEnd={handleStop}
        />
        <div style={{ display: 'flex', gap: 10, marginTop: 12 }}>
          <button className="primary" id="sigSave" type="button" onClick={handleSave}>
            Aceptar firma
          </button>
          <button className="secondary" id="sigClear" type="button" onClick={handleClear}>
            Limpiar
          </button>
          <button className="secondary" id="sigCancel" type="button" onClick={onCancel}>
            Cancelar
          </button>
        </div>
      </div>
    </div>
  );
}
