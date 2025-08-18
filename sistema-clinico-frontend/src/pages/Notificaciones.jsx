import { useEffect, useState } from 'react'
import Container from '../components/Container'
import Card from '../components/Card'
import Loading from '../components/Loading'
import Empty from '../components/Empty'
import { NotifAPI } from '../lib/api'
import { nice } from '../lib/date'

export default function Notificaciones() {
  const [items, setItems] = useState(null)
  const [limit, setLimit] = useState(20)
  const [tipo, setTipo] = useState('')
  const [err, setErr] = useState(null)

  async function cargar() {
    setErr(null)
    try {
      const data = await NotifAPI.listar({ limit, tipo })
      setItems(data || [])
    } catch (e) { setErr(e.message) }
  }

  useEffect(()=>{ cargar() }, [])

  if (err) return <Container><Card title="Error"><div className="bad">{err}</div></Card></Container>
  if (!items) return <Container><Loading /></Container>

  return (
    <Container>
      <Card title="Notificaciones" right={<button className="btn" onClick={cargar}>Refrescar</button>}>
        <div className="inline">
          <select className="select" value={tipo} onChange={e=>setTipo(e.target.value)}>
            <option value="">(todas)</option>
            <option value="cita.agendada">cita.agendada</option>
            <option value="cita.reprogramada">cita.reprogramada</option>
            <option value="cita.cancelada">cita.cancelada</option>
          </select>
          <select className="select" value={limit} onChange={e=>setLimit(e.target.value)}>
            <option value="10">10</option>
            <option value="20">20</option>
            <option value="50">50</option>
          </select>
          <button className="btn primary" onClick={cargar}>Filtrar</button>
        </div>
        <div className="hr" />
        {items.length === 0 ? <Empty /> : (
          <table className="table">
            <thead><tr><th>Tipo</th><th>Mensaje</th><th>Fecha</th></tr></thead>
            <tbody>
              {items.map((n, i) => (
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
    </Container>
  )
}
