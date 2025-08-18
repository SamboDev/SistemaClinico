const API_BASE = import.meta.env.VITE_API_URL || '/api'
const API = `${API_BASE}/api`

function qs(params = {}) {
    const entries = Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== '')
    if (!entries.length) return ''
    return '?' + entries.map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(v)}`).join('&')
}

async function http(path, { method = 'GET', body, headers } = {}) {
    const res = await fetch(`${API}${path}`, {
        method,
        headers: {
            'Content-Type': 'application/json',
            ...(headers || {})
        },
        body: body ? JSON.stringify(body) : undefined,
    })
    if (!res.ok) {
        let msg = `HTTP ${res.status}`
        try { const j = await res.json(); msg = j.message || j.detail || msg } catch { /* intentionally ignored */ }
        throw new Error(msg)
    }
    // algunos endpoints DELETE/PATCH pueden no retornar JSON
    const text = await res.text()
    return text ? JSON.parse(text) : null
}

/* Catálogos */
export const CatalogosAPI = {
    especialidades: () => http('/catalogos/especialidades'),
    medicos: (especialidadId) => http('/catalogos/medicos' + qs({ especialidadId })),
    consultorios: () => http('/catalogos/consultorios'),
}

/* Agenda */
export const AgendaAPI = {
    slots: (medicoId, fecha) => http('/agenda/slots' + qs({ medicoId, fecha })),
}

/* Citas */
export const CitasAPI = {
    crear: (payload) => http('/citas', { method: 'POST', body: payload }),
    listar: (params) => http('/citas' + qs(params)),
    reprogramar: (id, nuevoInicio) => http(`/citas/${id}` + qs({ nuevoInicio }), { method: 'PATCH' }),
    cancelar: (id, motivo) => http(`/citas/${id}` + qs({ motivo }), { method: 'DELETE' }),
}

/* Notificaciones */
export const NotifAPI = {
    listar: (params) => http('/notificaciones' + qs(params)),
}

/* Health */
export const HealthAPI = {
    catalogos: () => fetch(`${API_BASE}/api/health-catalogos`).then(r => r.json()),
    agenda: () => fetch(`${API_BASE}/api/health-agenda`).then(r => r.json()),
    citas: () => fetch(`${API_BASE}/api/health-citas`).then(r => r.json()),
    notif: () => fetch(`${API_BASE}/api/health-notif`).then(r => r.json()),
}

export { API_BASE }
