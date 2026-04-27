// frontend/src/components/HealthPanel.jsx
import { useState, useEffect } from 'react'
import { getHealth, runPipeline } from '../utils/api.js'

function ServiceCard({ name, status, delay }) {
    const ok = status === 'healthy'
    return (
        <div style={{
            padding: '16px 18px', background: 'var(--bg-raised)',
            border: `1px solid ${ok ? 'rgba(0,230,118,0.15)' : 'rgba(255,92,92,0.15)'}`,
            borderRadius: 'var(--radius-md)', display: 'flex', alignItems: 'center', gap: 14,
            animation: `fadeSlideIn 0.35s ${delay}s ease both`,
        }}>
            <div style={{ width: 10, height: 10, borderRadius: '50%', flexShrink: 0, background: ok ? 'var(--emerald)' : 'var(--coral)', boxShadow: ok ? '0 0 8px var(--emerald)' : '0 0 8px var(--coral)', animation: ok ? 'pulse-cyan 2s infinite' : 'none' }} />
            <div style={{ flex: 1 }}>
                <div style={{ fontWeight: 600, fontSize: '0.8rem', textTransform: 'capitalize' }}>{name}</div>
                <div style={{ fontSize: '0.65rem', fontFamily: 'var(--font-mono)', color: ok ? 'var(--emerald)' : 'var(--coral)', marginTop: 2 }}>{status}</div>
            </div>
            <span className={ok ? 'tag tag-emerald' : 'tag tag-coral'}>{ok ? '✓ UP' : '✕ DOWN'}</span>
        </div>
    )
}

export default function HealthPanel() {
    const [health, setHealth] = useState(null)
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState(null)
    const [lastRefresh, setLastRefresh] = useState(null)
    const [pipeForm, setPipeForm] = useState({ source_path: './data/sample/iris.csv', target_column: 'species', dataset_name: 'iris', model_type: 'gradient_boosting' })
    const [pipeStatus, setPipeStatus] = useState(null)
    const [pipeLoading, setPipeLoading] = useState(false)
    const [pipeError, setPipeError] = useState(null)

    const fetchHealth = async () => {
        setLoading(true); setError(null)
        try { const data = await getHealth(); setHealth(data); setLastRefresh(new Date()) }
        catch (err) { setError(err.message) }
        finally { setLoading(false) }
    }

    useEffect(() => { fetchHealth(); const t = setInterval(fetchHealth, 30000); return () => clearInterval(t) }, [])

    const triggerPipeline = async () => {
        setPipeLoading(true); setPipeError(null); setPipeStatus(null)
        try { const res = await runPipeline(pipeForm); setPipeStatus(res) }
        catch (err) { setPipeError(err.message) }
        finally { setPipeLoading(false) }
    }

    const overall = health?.status
    const isHealthy = overall === 'healthy'

    return (
        <div style={{ padding: 28, overflowY: 'auto', height: '100%' }}>
            <div style={{ maxWidth: 720, margin: '0 auto' }}>
                {/* Header */}
                <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', marginBottom: 28 }}>
                    <div>
                        <h2 style={{ fontFamily: 'var(--font-display)', fontSize: '1.4rem', marginBottom: 4 }}>System Health</h2>
                        <p style={{ color: 'var(--text-muted)', fontSize: '0.78rem' }}>Live status of all backend services. Auto-refreshes every 30 seconds.</p>
                    </div>
                    <button onClick={fetchHealth} disabled={loading} style={{ padding: '7px 14px', borderRadius: 'var(--radius-md)', background: 'var(--bg-raised)', border: '1px solid var(--border)', color: 'var(--text-secondary)', cursor: 'pointer', fontSize: '0.72rem', fontFamily: 'var(--font-mono)', display: 'flex', alignItems: 'center', gap: 7, transition: 'all 0.2s' }}
                        onMouseEnter={e => e.currentTarget.style.borderColor = 'var(--border-bright)'} onMouseLeave={e => e.currentTarget.style.borderColor = 'var(--border)'}>
                        <span style={{ display: 'inline-block', animation: loading ? 'spin 0.8s linear infinite' : 'none' }}>↻</span>
                        {loading ? 'Checking…' : 'Refresh'}
                    </button>
                </div>

                {/* Overall status */}
                {health && (
                    <div style={{
                        padding: '20px 24px',
                        background: isHealthy ? 'linear-gradient(135deg, rgba(0,230,118,0.06), rgba(0,230,118,0.02))' : 'linear-gradient(135deg, rgba(255,92,92,0.08), rgba(255,92,92,0.02))',
                        border: `1px solid ${isHealthy ? 'rgba(0,230,118,0.2)' : 'rgba(255,92,92,0.2)'}`,
                        borderRadius: 'var(--radius-xl)', display: 'flex', alignItems: 'center', gap: 20, marginBottom: 24, animation: 'fadeSlideIn 0.4s ease',
                    }}>
                        <div style={{ width: 56, height: 56, borderRadius: 14, flexShrink: 0, background: isHealthy ? 'var(--emerald-dim)' : 'var(--coral-dim)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '1.6rem' }}>
                            {isHealthy ? '✓' : '⚠'}
                        </div>
                        <div>
                            <div style={{ fontFamily: 'var(--font-display)', fontWeight: 800, fontSize: '1.15rem', marginBottom: 4, color: isHealthy ? 'var(--emerald)' : 'var(--coral)' }}>
                                {isHealthy ? 'All Systems Operational' : 'System Degraded'}
                            </div>
                            <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
                                {health.app_name} v{health.version} · {health.environment?.toUpperCase()}
                                {lastRefresh && ` · Updated ${lastRefresh.toLocaleTimeString()}`}
                            </div>
                        </div>
                    </div>
                )}

                {error && <div style={{ marginBottom: 20, padding: '10px 14px', background: 'var(--coral-dim)', border: '1px solid rgba(255,92,92,0.2)', borderRadius: 'var(--radius-md)', color: 'var(--coral)', fontSize: '0.74rem', fontFamily: 'var(--font-mono)' }}>⚠ {error}</div>}

                {/* Services grid */}
                {health?.services && (
                    <div style={{ marginBottom: 28 }}>
                        <div style={{ fontSize: '0.62rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)', textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: 12 }}>Services</div>
                        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
                            {Object.entries(health.services).map(([name, status], i) => (
                                <ServiceCard key={name} name={name} status={status} delay={i * 0.06} />
                            ))}
                        </div>
                    </div>
                )}

                {/* ML Pipeline trigger */}
                <div style={{ background: 'var(--bg-surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius-xl)', overflow: 'hidden' }}>
                    <div style={{ padding: '14px 20px', borderBottom: '1px solid var(--border)', display: 'flex', alignItems: 'center', gap: 10 }}>
                        <span style={{ fontSize: '1rem' }}>⬡</span>
                        <span style={{ fontFamily: 'var(--font-display)', fontWeight: 700, fontSize: '0.9rem' }}>Trigger ML Pipeline</span>
                        <span className="tag tag-amber" style={{ marginLeft: 'auto' }}>Prefect</span>
                    </div>
                    <div style={{ padding: '18px 20px', display: 'flex', flexDirection: 'column', gap: 12 }}>
                        {[
                            { key: 'source_path', label: 'Source Path', placeholder: './data/raw/dataset.csv' },
                            { key: 'target_column', label: 'Target Column', placeholder: 'label' },
                            { key: 'dataset_name', label: 'Dataset Name', placeholder: 'my_dataset' },
                        ].map(({ key, label, placeholder }) => (
                            <div key={key}>
                                <label style={{ fontSize: '0.6rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)', textTransform: 'uppercase', letterSpacing: '0.1em', display: 'block', marginBottom: 5 }}>{label}</label>
                                <input value={pipeForm[key]} onChange={e => setPipeForm(p => ({ ...p, [key]: e.target.value }))} placeholder={placeholder}
                                    style={{ width: '100%', padding: '8px 12px', background: 'var(--bg-raised)', border: '1px solid var(--border)', borderRadius: 'var(--radius-md)', color: 'var(--text-primary)', fontFamily: 'var(--font-mono)', fontSize: '0.76rem', outline: 'none' }} />
                            </div>
                        ))}
                        <div>
                            <label style={{ fontSize: '0.6rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)', textTransform: 'uppercase', letterSpacing: '0.1em', display: 'block', marginBottom: 5 }}>Model Type</label>
                            <div style={{ display: 'flex', gap: 8 }}>
                                {['gradient_boosting', 'logistic_regression', 'svm'].map(mt => (
                                    <button key={mt} onClick={() => setPipeForm(p => ({ ...p, model_type: mt }))} style={{
                                        padding: '5px 12px', borderRadius: 100,
                                        background: pipeForm.model_type === mt ? 'var(--violet)' : 'var(--bg-raised)',
                                        border: `1px solid ${pipeForm.model_type === mt ? 'rgba(189,147,249,0.4)' : 'var(--border)'}`,
                                        color: pipeForm.model_type === mt ? 'white' : 'var(--text-muted)',
                                        cursor: 'pointer', fontSize: '0.65rem', fontFamily: 'var(--font-mono)', fontWeight: 700, transition: 'all 0.15s',
                                    }}>{mt.replace(/_/g, ' ')}</button>
                                ))}
                            </div>
                        </div>
                        <button onClick={triggerPipeline} disabled={pipeLoading} style={{
                            padding: '11px', background: pipeLoading ? 'var(--bg-overlay)' : 'linear-gradient(90deg, var(--violet), var(--cyan))',
                            border: 'none', borderRadius: 'var(--radius-md)', color: pipeLoading ? 'var(--text-muted)' : 'var(--bg-void)',
                            fontFamily: 'var(--font-display)', fontWeight: 700, fontSize: '0.82rem', cursor: pipeLoading ? 'default' : 'pointer',
                            transition: 'all 0.2s', marginTop: 4, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 8,
                        }}>
                            {pipeLoading ? <><span style={{ width: 14, height: 14, border: '2px solid currentColor', borderTopColor: 'transparent', borderRadius: '50%', display: 'inline-block', animation: 'spin 0.8s linear infinite' }} /> Triggering…</> : '▶ Run Pipeline'}
                        </button>
                        {pipeError && <div style={{ padding: '8px 12px', background: 'var(--coral-dim)', border: '1px solid rgba(255,92,92,0.2)', borderRadius: 'var(--radius-md)', fontSize: '0.72rem', color: 'var(--coral)', fontFamily: 'var(--font-mono)' }}>⚠ {pipeError}</div>}
                        {pipeStatus && (
                            <div style={{ padding: '12px 14px', background: 'var(--emerald-dim)', border: '1px solid rgba(0,230,118,0.2)', borderRadius: 'var(--radius-md)', animation: 'fadeSlideIn 0.3s ease' }}>
                                <div style={{ fontSize: '0.7rem', color: 'var(--emerald)', fontFamily: 'var(--font-mono)', marginBottom: 4, fontWeight: 700 }}>✓ Pipeline Triggered</div>
                                <div style={{ fontSize: '0.65rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>Flow Run ID: {pipeStatus.flow_run_id}</div>
                                <div style={{ fontSize: '0.65rem', color: 'var(--text-muted)', marginTop: 4 }}>{pipeStatus.message}</div>
                            </div>
                        )}
                    </div>
                </div>
            </div>
        </div>
    )
}
