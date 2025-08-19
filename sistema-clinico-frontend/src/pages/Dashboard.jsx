import { useEffect, useState } from 'react'
import Container from '../components/Container'
import Card from '../components/Card'
import Loading from '../components/Loading'
import Empty from '../components/Empty'
import { CitasAPI, NotifAPI } from '../lib/api'
import { nice } from '../lib/date'

export default function Dashboard() {
  const [citas, setCitas] = useState(null)
  const [notifs, setNotifs] = useState(null)
  const [err, setErr] = useState(null)

  useEffect(() => {
    (async () => {
      try {
        const [c, n] = await Promise.all([
          CitasAPI.listar({ limit: 10, estado: 'AGENDADA' }),
          NotifAPI.listar({ limit: 10 }),
        ])
        setCitas(c || [])
        setNotifs(n || [])
      } catch (e) {
        setErr(e.message)
      }
    })()
  }, [])

  if (err) return <Container><Card title="Error"><div className="bad">{err}</div></Card></Container>
  if (!citas || !notifs) return <Container><Loading /></Container>

  return (
    <Container>
      <div className="grid cols-2">
        <Card title="Próximas citas" subtitle="Últimas 10 AGENDADAS">
          {citas.length === 0 ? <Empty /> : (
            <table className="table">
              <thead><tr><th>Paciente</th><th>Médico</th><th>Inicio</th><th>Estado</th></tr></thead>
              <tbody>
                {citas.map(c => (
                  <tr key={c.id}>
                    <td>{c.pacienteNombre}</td>
                    <td>{c.medicoId}</td>
                    <td>{nice(c.inicio)}</td>
                    <td><span className="badge ok">{c.estado}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Card>
        <Card title="Notificaciones recientes" subtitle="Últimas 10">
          {notifs.length === 0 ? <Empty /> : (
            <table className="table">
              <thead><tr><th>Tipo</th><th>Mensaje</th><th>Fecha</th></tr></thead>
              <tbody>
                {notifs.map((n, i) => (
                  <tr key={i}>
                    <td><span className="badge">{n.tipo}</span></td>
                    <td>{n.mensaje || n.detalle || '-'}</td>
                    <td>{nice(n.createdAt || n.fecha || n.ts)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Card>
      </div>
    </Container>
  )
}
