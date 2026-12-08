import { Navigate } from 'react-router-dom';

function parseJwtPayload(token) {
  try {
    return JSON.parse(atob(token.split('.')[1]));
  } catch {
    return null;
  }
}

export default function RutaPrivada({ children, roles, allowGate = false }) {
  const token = localStorage.getItem('token');
  const payload = token ? parseJwtPayload(token) : null;

  if (!token) {
    if (allowGate) return children;
    return <Navigate to="/inicio" replace />;
  }

  if (roles && (!payload || !roles.includes(payload.role))) {
    return <Navigate to="/inicio" replace />;
  }

  return children;
}
