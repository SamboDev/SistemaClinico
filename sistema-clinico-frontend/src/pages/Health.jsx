import { useEffect, useState } from 'react'
import Container from '../components/Container'
import Card from '../components/Card'
import { HealthAPI } from '../lib/api'

function Status({ label, data }) {
  const ok = data && (data.ok === true || data.status === 'ok')
  return (
    <div className="card">
      <div style={{display:'flex', justifyContent:'space-between'}}>
        <div className="h">{label}</div>
        <div className={'badge ' + (ok ? 'ok' : 'bad')}>
          {ok ? 'OK' : 'ERROR'}
        </div>
      </div>
      <div className="muted" style={{marginTop:8, whiteSpace:'pre-wrap'}}>
        {JSON.stringify(data || {}, null, 2)}
      </div>
    </div>
  )
}

export default function Health() {
  const [cat, setCat] = useState(null)
  const [ag, setAg] = useState(null)
  const [ci, setCi] = useState(null)
  const [no, setNo] = useState(null)

  useEffect(() => {
    (async () => {
      try {
        const [a,b,c,d] = await Promise.all([
          HealthAPI.catalogos(),
          HealthAPI.agenda(),
          HealthAPI.citas(),
          HealthAPI.notif()
        ])
        setCat(a); setAg(b); setCi(c); setNo(d)
      } catch (e) { 
        console.error('Health check failed:', e);
      }
    })()
  }, [])

  return (
    <Container>
      <div className="grid cols-2">
        <Status label="ms-catalogos" data={cat} />
        <Status label="ms-agenda" data={ag} />
        <Status label="ms-citas" data={ci} />
        <Status label="ms-notificaciones" data={no} />
      </div>
    </Container>
  )
}
