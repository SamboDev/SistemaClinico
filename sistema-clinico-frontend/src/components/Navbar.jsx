import { NavLink } from 'react-router-dom'

export default function Navbar() {
  const linkClass = ({ isActive }) => 'link' + (isActive ? ' active' : '')
  return (
    <nav>
      <div className="navwrap">
        <div className="brand">🩺 Sistema Clínico</div>
        <NavLink className={linkClass} to="/">Dashboard</NavLink>
        <NavLink className={linkClass} to="/catalogos">Catálogos</NavLink>
        <NavLink className={linkClass} to="/agenda">Agenda</NavLink>
        <NavLink className={linkClass} to="/nueva-cita">Nueva Cita</NavLink>
        <NavLink className={linkClass} to="/citas">Citas</NavLink>
        <NavLink className={linkClass} to="/notificaciones">Notificaciones</NavLink>
        <NavLink className={linkClass} to="/health">Health</NavLink>
      </div>
    </nav>
  )
}
