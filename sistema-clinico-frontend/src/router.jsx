import { createBrowserRouter } from 'react-router-dom'
import App from './App'
import Dashboard from './pages/Dashboard'
import Catalogos from './pages/Catalogos'
import Agenda from './pages/Agenda'
import NuevaCita from './pages/NuevaCita'
import Citas from './pages/Citas'
import Notificaciones from './pages/Notificaciones'
import Health from './pages/Health'

export const router = createBrowserRouter([
  {
    path: '/',
    element: <App />,
    children: [
      { index: true, element: <Dashboard /> },
      { path: 'catalogos', element: <Catalogos /> },
      { path: 'agenda', element: <Agenda /> },
      { path: 'nueva-cita', element: <NuevaCita /> },
      { path: 'citas', element: <Citas /> },
      { path: 'notificaciones', element: <Notificaciones /> },
      { path: 'health', element: <Health /> },
    ]
  }
])
