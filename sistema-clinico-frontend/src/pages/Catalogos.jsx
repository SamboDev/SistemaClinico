import { useEffect, useState } from 'react'
import Container from '../components/Container'
import Card from '../components/Card'
import Loading from '../components/Loading'
import Empty from '../components/Empty'
import { CatalogosAPI } from '../lib/api'

export default function Catalogos() {
  const [especialidades, setEspecialidades] = useState(null)
  const [medicos, setMedicos] = useState([])
  const [esp, setEsp] = useState('')
  const [err, setErr] = useState(null)

  useEffect(() => {
    CatalogosAPI.especialidades()
      .then(setEspecialidades)
      .catch(e => setErr(e.message))
  }, [])

  useEffect(() => {
    if (!esp) { setMedicos([]); return }
    CatalogosAPI.medicos(esp)
      .then(setMedicos)
      .catch(e => setErr(e.message))
  }, [esp])

  if (err) return <Container><Card title="Error"><div className="bad">{err}</div></Card></Container>
  if (!especialidades) return <Container><Loading /></Container>

  return (
    <Container>
      <div className="grid cols-2">
        <Card title="Especialidades">
          <select className="select" value={esp} onChange={e=>setEsp(e.target.value)}>
            <option value="">Seleccione especialidad</option>
            {especialidades.map(e => (
              <option key={e.id} value={e.id}>{e.nombre || e.id}</option>
            ))}
          </select>
          <div className="hr" />
          <div className="muted">Total: {especialidades.length}</div>
        </Card>

        <Card title="Médicos" subtitle={esp ? `de ${esp}` : 'Seleccione una especialidad'}>
          {medicos.length === 0 ? <Empty /> : (
            <table className="table">
              <thead><tr><th>ID</th><th>Nombre</th><th>Activo</th></tr></thead>
              <tbody>
                {medicos.map(m => (
                  <tr key={m.id}>
                    <td>{m.id}</td>
                    <td>{m.nombre || '-'}</td>
                    <td>{m.activo ? <span className="badge ok">Sí</span> : <span className="badge bad">No</span>}</td>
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
