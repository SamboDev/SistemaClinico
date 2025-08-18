import { useState } from 'react'
import Container from '../components/Container'
import Card from '../components/Card'
import Empty from '../components/Empty'
import { AgendaAPI } from '../lib/api'

export default function Agenda() {
  const [medicoId, setMedicoId] = useState('')
  const [fecha, setFecha] = useState('')
  const [slots, setSlots] = useState([])
  const [loading, setLoading] = useState(false)
  const [err, setErr] = useState(null)

  async function buscar() {
    setLoading(true); setErr(null)
    try {
      const data = await AgendaAPI.slots(medicoId, fecha)
      setSlots(data || [])
    } catch (e) {
      setErr(e.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <Container>
      <Card title="Disponibilidad">
        <div className="grid cols-3">
          <input className="input" placeholder="medicoId (p.ej. med-1)" value={medicoId} onChange={e=>setMedicoId(e.target.value)} />
          <input className="input" type="date" value={fecha} onChange={e=>setFecha(e.target.value)} />
          <button className="btn primary" onClick={buscar} disabled={!medicoId || !fecha || loading}>
            {loading ? 'Buscando...' : 'Buscar'}
          </button>
        </div>
        <div className="hr" />
        {err && <div className="badge bad">Error: {err}</div>}
        {(!slots || slots.length === 0) ? <Empty /> : (
          <table className="table">
            <thead><tr><th>Inicio</th><th>Estado</th></tr></thead>
            <tbody>
              {slots.map((s, i) => (
                <tr key={i}>
                  <td>{s.inicio || s.slot || '-'}</td>
                  <td>
                    {s.libre
                      ? <span className="badge ok">LIBRE</span>
                      : <span className="badge warn">OCUPADO</span>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
    </Container>
  )
}
