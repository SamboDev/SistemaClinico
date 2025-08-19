import { useEffect, useState } from 'react'
import Container from '../components/Container'
import Card from '../components/Card'
import Loading from '../components/Loading'
import Empty from '../components/Empty'
import { CitasAPI } from '../lib/api'
import { nice, toIso } from '../lib/date'

export default function Citas() {
  const [filtros, setFiltros] = useState({ medicoId: '', estado: '' })
  const [citas, setCitas] = useState(null)
  const [err, setErr] = useState(null)
  const [act, setAct] = useState({ id: null, fecha: '', hora: '', motivo: '' })
  const [busy, setBusy] = useState(false)

  async function cargar() {
    setErr(null)
    try {
      const res = await CitasAPI.listar({ ...filtros, limit: 50 })
      setCitas(res || [])
    } catch (e) { setErr(e.message) }
  }

  useEffect(() => { cargar() }, [])

  function changeFiltro(k, v) {
    setFiltros(f => ({...f, [k]: v}))
  }

  async function reprogramar(id) {
    const iso = toIso(act.fecha, act.hora)
    if (!iso) { setErr('Fecha/hora inválida'); return }
    setBusy(true)
    try {
      await CitasAPI.reprogramar(id, iso)
      setAct({ id: null, fecha: '', hora: '', motivo: '' })
      await cargar()
    } catch (e) { setErr(e.message) } finally { setBusy(false) }
  }

  async function cancelar(id) {
    setBusy(true)
    try {
      await CitasAPI.cancelar(id, act.motivo || 'Sin detalle')
      setAct({ id: null, fecha: '', hora: '', motivo: '' })
      await cargar()
    } catch (e) { setErr(e.message) } finally { setBusy(false) }
  }

  if (err) return <Container><Card title="Error"><div className="bad">{err}</div></Card></Container>
  if (!citas) return <Container><Loading /></Container>

  return (
    <Container>
      <Card title="Listado de Citas" right={<button className="btn" onClick={cargar}>Refrescar</button>}>
        <div className="inline">
          <input className="input" placeholder="medicoId (opcional)" value={filtros.medicoId} onChange={e=>changeFiltro('medicoId', e.target.value)} />
          <select className="select" value={filtros.estado} onChange={e=>changeFiltro('estado', e.target.value)}>
            <option value="">(todos)</option>
            <option>AGENDADA</option>
            <option>REPROGRAMADA</option>
            <option>CANCELADA</option>
            <option>ERROR_ANALISIS</option>
          </select>
          <button className="btn primary" onClick={cargar}>Filtrar</button>
        </div>

        <div className="hr" />

        {citas.length === 0 ? <Empty /> : (
          <table className="table">
            <thead><tr>
              <th>ID</th><th>Paciente</th><th>Médico</th><th>Inicio</th><th>Estado</th><th>Acciones</th>
            </tr></thead>
            <tbody>
              {citas.map(c => (
                <tr key={c.id}>
                  <td>{c.id}</td>
                  <td>{c.pacienteNombre}</td>
                  <td>{c.medicoId}</td>
                  <td>{nice(c.inicio)}</td>
                  <td><span className="badge">{c.estado}</span></td>
                  <td>
                    <div className="inline">
                      {act.id === c.id ? (
                        <>
                          <input className="input" type="date" value={act.fecha} onChange={e=>setAct(a=>({...a, fecha: e.target.value}))} />
                          <input className="input" type="time" value={act.hora} onChange={e=>setAct(a=>({...a, hora: e.target.value}))} />
                          <button className="btn" disabled={busy} onClick={()=>reprogramar(c.id)}>Guardar</button>
                          <button className="btn ghost" onClick={()=>setAct({ id:null, fecha:'', hora:'', motivo:'' })}>Cancelar</button>
                        </>
                      ) : (
                        <button className="btn" onClick={()=>setAct({ id: c.id, fecha: '', hora: '', motivo:'' })}>Reprogramar</button>
                      )}
                      {act.id === 'cancel-'+c.id ? (
                        <>
                          <input className="input" placeholder="Motivo" value={act.motivo} onChange={e=>setAct(a=>({...a, motivo: e.target.value}))} />
                          <button className="btn bad" disabled={busy} onClick={()=>cancelar(c.id)}>Confirmar</button>
                          <button className="btn ghost" onClick={()=>setAct({ id:null, fecha:'', hora:'', motivo:'' })}>Cerrar</button>
                        </>
                      ) : (
                        <button className="btn" onClick={()=>setAct({ id: 'cancel-'+c.id, fecha:'', hora:'', motivo:'' })}>Cancelar</button>
                      )}
                    </div>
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
