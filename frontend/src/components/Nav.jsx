import { NavLink } from 'react-router-dom';

const PUBLIC_ITEMS = [
  { to: '/inicio', label: 'Inicio' },
  { to: '/tramites', label: 'Trámites' },
  { to: '/buzon', label: 'Sugerencias y quejas' },
  { to: '/biblioteca', label: 'Biblioteca' },
  { to: '/secretarias', label: 'Secretarías' },
  { to: '/calendario', label: 'Calendario' },
];

export default function Nav({ user }) {
  const items =
    user?.role === 'admin'
      ? [...PUBLIC_ITEMS, { to: '/admin', label: 'Panel de trabajo' }]
      : PUBLIC_ITEMS;

  return (
    <nav id="nav">
      {items.map((item) => (
        <NavLink
          key={item.to}
          to={item.to}
          className={({ isActive }) => (isActive ? 'active' : '')}
        >
          {item.label}
        </NavLink>
      ))}
    </nav>
  );
}
