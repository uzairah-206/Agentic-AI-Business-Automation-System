// frontend/src/utils/api.js
// Central API client for the Agentic AI backend.

const BASE = import.meta.env.VITE_API_URL || '/api/v1'

async function request(path, options = {}) {
    const res = await fetch(`${BASE}${path}`, {
        headers: { 'Content-Type': 'application/json', ...options.headers },
        ...options,
    })
    const data = await res.json().catch(() => ({}))
    if (!res.ok) {
        const msg = data?.message || data?.detail || `HTTP ${res.status}`
        throw new Error(msg)
    }
    return data
}

// POST /ask — run the agent
export async function askAgent({ query, session_id }) {
    return request('/ask', {
        method: 'POST',
        body: JSON.stringify({ query, session_id }),
    })
}

// GET /history — conversation history
export async function getHistory(session_id, limit = 50) {
    return request(`/history?session_id=${encodeURIComponent(session_id)}&limit=${limit}`)
}

// DELETE /history — clear session
export async function clearHistory(session_id) {
    return fetch(`${BASE}/history?session_id=${encodeURIComponent(session_id)}`, {
        method: 'DELETE',
    })
}

// POST /upload — file upload
export async function uploadFile(file, session_id) {
    const form = new FormData()
    form.append('file', file)
    if (session_id) form.append('session_id', session_id)
    const res = await fetch(`${BASE}/upload`, { method: 'POST', body: form })
    const data = await res.json().catch(() => ({}))
    if (!res.ok) throw new Error(data?.message || `HTTP ${res.status}`)
    return data
}

// POST /predict — direct ML prediction
export async function predict({ model_name, model_version, features, return_proba }) {
    return request('/predict', {
        method: 'POST',
        body: JSON.stringify({ model_name, model_version, features, return_proba }),
    })
}

// GET /health — system health check
export async function getHealth() {
    return request('/health')
}

// POST /pipeline/run — trigger ML pipeline
export async function runPipeline({ source_path, target_column, dataset_name, model_type }) {
    const params = new URLSearchParams({ source_path, target_column, dataset_name, model_type })
    return request(`/pipeline/run?${params}`, { method: 'POST' })
}
