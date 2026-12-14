import { useState } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import Admin from './components/Admin';
import Biblioteca from './components/Biblioteca';
import Buzon from './components/Buzon';
import Calendario from './components/Calendario';
import ChatWidget from './components/ChatWidget';
import Header from './components/Header';
import Inicio from './components/Inicio';
import Nav from './components/Nav';
import RutaPrivada from './components/RutaPrivada';
import Secretarias from './components/Secretarias';
import Tramites from './components/Tramites';

function readInitialUser() {
  const token = localStorage.getItem('token');
  if (!token) return null;
  try {
    const payload = JSON.parse(atob(token.split('.')[1]));
    if (payload.exp && payload.exp * 1000 < Date.now()) {
      localStorage.removeItem('token');
      return null;
    }
    return {
      username: payload.sub || 'Usuario',
      role: payload.role,
      area_id: payload.area_id ?? null,
    };
  } catch {
    localStorage.removeItem('token');
    return null;
  }
}

export default function App() {
  const [user, setUser] = useState(readInitialUser);
  const [adminDemo, setAdminDemo] = useState(false);
  const [loginOpen, setLoginOpen] = useState(false);

  const handleLogout = () => {
    localStorage.removeItem('token');
    setUser(null);
    setAdminDemo(false);
  };

  return (
    <BrowserRouter>
      <Header
        user={user}
        onLoginSuccess={(u) => setUser(u)}
        onLogout={handleLogout}
        loginOpen={loginOpen}
        setLoginOpen={setLoginOpen}
      />
      <Nav user={user} />
      <main>
        <Routes>
          <Route path="/" element={<Navigate to="/inicio" replace />} />
          <Route path="/inicio" element={<Inicio />} />
          <Route path="/tramites" element={<Tramites />} />
          <Route path="/buzon" element={<Buzon />} />
          <Route path="/biblioteca" element={<Biblioteca />} />
          <Route path="/secretarias" element={<Secretarias />} />
          <Route path="/calendario" element={<Calendario user={user} />} />
          <Route
            path="/admin"
            element={
              <RutaPrivada roles={['admin', 'secretaria', 'comite', 'honor']}>
                <Admin
                  user={user}
                  adminDemo={adminDemo}
                  onEnableDemo={() => setAdminDemo(true)}
                  onOpenLogin={() => setLoginOpen(true)}
                />
              </RutaPrivada>
            }
          />
          <Route path="*" element={<Navigate to="/inicio" replace />} />
        </Routes>

        <div className="footer">
          <strong>SUTERM · Sección 142</strong>
          <br />
          <small>
            Portal de Atención, Gestión y Comunicación Sindical · Boceto funcional v2 (visual) ·
            Datos de demostración
          </small>
        </div>
      </main>
      <ChatWidget />
    </BrowserRouter>
  );
}
