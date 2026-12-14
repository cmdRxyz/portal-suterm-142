import { useEffect, useState } from 'react';
import api from '../api';
import { AREAS_DEFAULT } from '../constants';

const PUBLIC_ROLES = [
  { value: 'secretaria', label: 'Secretaría' },
  { value: 'comite', label: 'Comité' },
  { value: 'honor', label: 'Honor y Justicia' },
];

export default function Header({ user, onLoginSuccess, onLogout, loginOpen, setLoginOpen }) {
  const [notifications, setNotifications] = useState([]);
  const [notifOpen, setNotifOpen] = useState(false);
  const [notifSeen, setNotifSeen] = useState(false);
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [loginError, setLoginError] = useState('');

  const [registerOpen, setRegisterOpen] = useState(false);
  const [regUsername, setRegUsername] = useState('');
  const [regPassword, setRegPassword] = useState('');
  const [regRole, setRegRole] = useState('secretaria');
  const [regAreaId, setRegAreaId] = useState('');
  const [regError, setRegError] = useState('');
  const [regSuccess, setRegSuccess] = useState('');

  useEffect(() => {
    let active = true;
    api
      .get('/notificaciones')
      .then(({ data }) => {
        if (active && Array.isArray(data)) {
          setNotifications(data);
          setNotifSeen(false);
        }
      })
      .catch(() => {
        if (active) setNotifications([]);
      });
    return () => {
      active = false;
    };
  }, [user]);

  const bellCount = notifSeen ? 0 : notifications.length;

  const handleBellClick = () => {
    setNotifSeen(true);
    setNotifOpen(true);
  };

  const handleLoginBtn = () => {
    if (user) {
      if (window.confirm(`¿Cerrar sesión de ${user.username}?`)) {
        onLogout();
      }
    } else {
      setLoginError('');
      setLoginOpen(true);
    }
  };

  const handleOpenRegister = () => {
    setRegError('');
    setRegSuccess('');
    setRegisterOpen(true);
  };

  const handleLoginSubmit = async (e) => {
    e.preventDefault();
    setLoginError('');
    try {
      const { data } = await api.post('/auth/login', { username, password });
      if (data?.access_token) {
        localStorage.setItem('token', data.access_token);
        onLoginSuccess({
          username: username.trim() || 'Usuario',
          role: data.role || 'secretaria',
          area_id: data.area_id ?? null,
        });
        setLoginOpen(false);
        setUsername('');
        setPassword('');
      }
    } catch (err) {
      if (err?.response?.status === 401) {
        setLoginError(err.response.data?.detail || 'Usuario o contraseña incorrectos');
        return;
      }
      setLoginError('No se pudo conectar con el servidor de autenticación.');
    }
  };

  const handleRegisterSubmit = async (e) => {
    e.preventDefault();
    setRegError('');
    setRegSuccess('');
    try {
      await api.post('/auth/registro', {
        username: regUsername.trim(),
        password: regPassword,
        role: regRole,
        area_id: regAreaId ? Number(regAreaId) : null,
      });
      setRegSuccess('Cuenta registrada correctamente. Ya puedes iniciar sesión.');
      setUsername(regUsername.trim());
      setRegUsername('');
      setRegPassword('');
      setRegRole('secretaria');
      setRegAreaId('');
    } catch (err) {
      const detail = err?.response?.data?.detail;
      if (typeof detail === 'string') {
        setRegError(detail);
      } else if (Array.isArray(detail) && detail.length > 0) {
        setRegError(detail[0]?.msg || 'Revisa los datos ingresados.');
      } else {
        setRegError('No se pudo completar el registro.');
      }
    }
  };

  return (
    <>
      <header>
        <div className="brand">
          <div className="emblem">142</div>
          <div>
            <h1>SUTERM · SECCIÓN 142</h1>
            <p>Portal Sindical de Atención, Gestión y Comunicación</p>
          </div>
          <div className="hdr-actions">
            <button className="icon-btn" id="bellBtn" title="Notificaciones" onClick={handleBellClick}>
              🔔
              <span className="bell-dot" id="bellCount">
                {bellCount}
              </span>
            </button>
            {!user && (
              <button className="icon-btn" id="registerBtn" onClick={handleOpenRegister}>
                📝 Registrarse
              </button>
            )}
            <button className="icon-btn" id="loginBtn" onClick={handleLoginBtn}>
              👤 {user ? user.username : 'Iniciar sesión'}
            </button>
          </div>
        </div>
      </header>

      <div className={`modal-back ${loginOpen ? 'open' : ''}`} id="loginModal">
        <div className="modal">
          <h3>👤 Iniciar sesión</h3>
          <p className="hint">
            Ingresa con tu usuario y contraseña registrados para acceder al sistema.
          </p>
          <form id="loginForm" onSubmit={handleLoginSubmit}>
            <label htmlFor="loginUser">Usuario</label>
            <input
              id="loginUser"
              placeholder="Ej. admin"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              required
            />
            <label htmlFor="loginPass">Contraseña</label>
            <input
              id="loginPass"
              type="password"
              placeholder="••••••••"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
            {loginError && <p className="notice">{loginError}</p>}
            <div style={{ display: 'flex', gap: 10 }}>
              <button className="primary" type="submit">
                Entrar
              </button>
              <button
                className="secondary"
                type="button"
                onClick={() => setLoginOpen(false)}
              >
                Cancelar
              </button>
            </div>
          </form>
        </div>
      </div>

      <div className={`modal-back ${notifOpen ? 'open' : ''}`} id="notifModal">
        <div className="modal">
          <h3>🔔 Notificaciones</h3>
          <p className="hint">
            {user
              ? 'Solicitudes activas asignadas a tu ámbito de permisos y próximos eventos.'
              : 'Próximas actividades públicas del calendario sindical.'}
          </p>
          {notifications.length === 0 ? (
            <p className="empty">No hay notificaciones pendientes por el momento.</p>
          ) : (
            <div className="list" style={{ maxHeight: 280, overflowY: 'auto', marginBottom: 12 }}>
              {notifications.map((n) => (
                <div className="item" key={n.id}>
                  <strong>{n.titulo}</strong>
                  <small>
                    {n.detalle} · {new Date(n.fecha).toLocaleString('es-MX')}
                  </small>
                </div>
              ))}
            </div>
          )}
          <div style={{ display: 'flex', gap: 10 }}>
            <button
              className="secondary"
              type="button"
              onClick={() => setNotifOpen(false)}
            >
              Cerrar
            </button>
          </div>
        </div>
      </div>

      <div className={`modal-back ${registerOpen ? 'open' : ''}`} id="registerModal">
        <div className="modal">
          <h3>📝 Registrarse</h3>
          <p className="hint">
            Crea una cuenta para acceder al portal. Los permisos de administrador se asignan
            directamente en la base de datos.
          </p>
          <form id="registerForm" onSubmit={handleRegisterSubmit}>
            <label htmlFor="regUser">Usuario</label>
            <input
              id="regUser"
              placeholder="Mínimo 3 caracteres"
              minLength={3}
              maxLength={80}
              value={regUsername}
              onChange={(e) => setRegUsername(e.target.value)}
              required
            />
            <label htmlFor="regPass">Contraseña</label>
            <input
              id="regPass"
              type="password"
              placeholder="Mínimo 6 caracteres"
              minLength={6}
              value={regPassword}
              onChange={(e) => setRegPassword(e.target.value)}
              required
            />
            <label htmlFor="regRole">Rol</label>
            <select
              id="regRole"
              value={regRole}
              onChange={(e) => setRegRole(e.target.value)}
              required
            >
              {PUBLIC_ROLES.map((r) => (
                <option key={r.value} value={r.value}>
                  {r.label}
                </option>
              ))}
            </select>
            <label htmlFor="regArea">Secretaría / Área</label>
            <select
              id="regArea"
              value={regAreaId}
              onChange={(e) => setRegAreaId(e.target.value)}
            >
              <option value="">General / Sin área específica</option>
              {AREAS_DEFAULT.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.nombre}
                </option>
              ))}
            </select>
            {regError && <p className="notice">{regError}</p>}
            {regSuccess && (
              <p className="notice green">
                {regSuccess}{' '}
                <button
                  type="button"
                  className="secondary"
                  style={{ marginLeft: 8 }}
                  onClick={() => {
                    setRegisterOpen(false);
                    setLoginOpen(true);
                  }}
                >
                  Ir a iniciar sesión
                </button>
              </p>
            )}
            <div style={{ display: 'flex', gap: 10 }}>
              <button className="primary" type="submit">
                Crear cuenta
              </button>
              <button
                className="secondary"
                type="button"
                onClick={() => setRegisterOpen(false)}
              >
                Cerrar
              </button>
            </div>
          </form>
        </div>
      </div>
    </>
  );
}
