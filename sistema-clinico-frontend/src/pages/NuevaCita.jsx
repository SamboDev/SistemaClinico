import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Container from '../components/Container'
import Card from '../components/Card'
import { CatalogosAPI, CitasAPI } from '../lib/api'
import { toIso } from '../lib/date'

export default function NuevaCita() {
  const navigate = useNavigate()
  const [especialidades, setEspecialidades] = useState([])
  const [medicos, setMedicos] = useState([])
  const [form, setForm] = useState({
    pacienteNombre: '',
    especialidadId: '',
    medicoId: '',
    fecha: '',
    hora: '',
  })
  const [err, setErr] = useState(null)
  const [ok, setOk] = useState(null)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    CatalogosAPI.especialidades().then(setEspecialidades).catch(e=>setErr(e.message))
  }, [])

  useEffect(() => {
    if (!form.especialidadId) { setMedicos([]); return }
    CatalogosAPI.medicos(form.especialidadId).then(setMedicos).catch(e=>setErr(e.message))
  }, [form.especialidadId])

  function change(k, v) { setForm(f => ({...f, [k]: v})) }

  async function onSubmit(e) {
    e.preventDefault()
    setErr(null); setOk(null); setLoading(true)
    try {
      const inicio = toIso(form.fecha, form.hora)
      if (!inicio) throw new Error('Fecha y hora inválidas')
      const payload = {
        pacienteNombre: form.pacienteNombre,
        especialidadId: form.especialidadId,
        medicoId: form.medicoId,
        inicio,
      }
      const cita = await CitasAPI.crear(payload)
      setOk(`Cita creada (id: ${cita.id || 'N/A'})`)
      setTimeout(() => navigate('/citas'), 800)
    } catch (e) {
      setErr(e.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <Container>
      <Card title="Agendar nueva cita">
        <form onSubmit={onSubmit} className="grid" style={{gap:12}}>
          <input className="input" placeholder="Nombre del paciente" value={form.pacienteNombre} onChange={e=>change('pacienteNombre', e.target.value)} required />

          <div className="inline">
            <select className="select" value={form.especialidadId} onChange={e=>change('especialidadId', e.target.value)} required>
              <option value="">Especialidad</option>
              {especialidades.map(e => <option key={e.id} value={e.id}>{e.nombre || e.id}</option>)}
            </select>

            <select className="select" value={form.medicoId} onChange={e=>change('medicoId', e.target.value)} required disabled={!form.especialidadId}>
              <option value="">Médico</option>
              {medicos.map(m => <option key={m.id} value={m.id}>{m.nombre || m.id}</option>)}
            </select>
          </div>

          <div className="inline">
            <input className="input" type="date" value={form.fecha} onChange={e=>change('fecha', e.target.value)} required />
            <input className="input" type="time" value={form.hora} onChange={e=>change('hora', e.target.value)} required />
          </div>

          <div className="inline" style={{justifyContent:'flex-end'}}>
            <button className="btn" type="button" onClick={()=>window.history.back()}>Cancelar</button>
            <button className="btn primary" disabled={loading} type="submit">{loading ? 'Agendando...' : 'Agendar'}</button>
          </div>

          {err && <div className="badge bad">Error: {err}</div>}
          {ok && <div className="badge ok">{ok}</div>}
        </form>
      </Card>
    </Container>
  )
}
