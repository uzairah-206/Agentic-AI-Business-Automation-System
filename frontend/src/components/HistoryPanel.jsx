// frontend/src/components/HistoryPanel.jsx
import { useState } from 'react'
import { getHistory, clearHistory } from '../utils/api.js'

function RoleIcon({ role }) {
    const cfg = {
        user: { symbol: 'U', bg: 'var(--bg-overlay)', color: 'var(--text-secondary)' },
        assistant: { symbol: 'A', bg: 'var(--cyan)', color: 'var(--bg-void)' },
        tool: { symbol: '⬡', bg: 'var(--amber-dim)', color: 'var(--amber)' },
    }[role] || { symbol: '?', bg: 'var(--bg-overlay)', color: 'var(--text-muted)' }
    return (
        <div style={{
            width: 28, height: 28, borderRadius: 6, flexShrink: 0,
            background: cfg.bg, color: cfg.color,
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            fontSize: '0.65rem', fontWeight: 700,
            alignSelf: 'flex-start', marginTop: 2,
        }}>{cfg.symbol}</div>
    )
}

export default function HistoryPanel({ sessionId }) {
    const [sid, setSid] = useState(sessionId || '')
    const [messages, setMessages] = useState([])
    const [loading, setLoading] = useState(false)
    const [loaded, setLoaded] = useState(false)
    const [error, setError] = useState(null)
    const [clearing, setClearing] = useState(false)

    const load = async () => {
        if (!sid.trim()) return
        setLoading(true); setError(null)
        try {
            const data = await getHistory(sid.trim(), 100)
            setMessages(data.messages || [])
            setLoaded(true)
        } catch (err) { setError(err.message) }
        finally { setLoading(false) }
    }

    const clear = async () => {
        if (!sid.trim() || !window.confirm(`Clear all history for session "${sid.trim()}"?`)) return
        setClearing(true)
        try {
            await clearHistory(sid.trim())
            setMessages([]); setLoaded(false)
        } catch (err) { setError(err.message) }
        finally { setClearing(false) }
    }

    return (
        <div style={{ padding: 28, overflowY: 'auto', height: '100%' }}>
            <div style={{ maxWidth: 720, margin: '0 auto' }}>
                <div style={{ marginBottom: 24 }}>
                    <h2 style={{ fontFamily: 'var(--font-display)', fontSize: '1.4rem', marginBottom: 4 }}>Conversation History</h2>
                    <p style={{ color: 'var(--text-muted)', fontSize: '0.78rem' }}>Retrieve messages stored in Redis for any session ID.</p>
                </div>

                <div style={{ display: 'flex', gap: 10, marginBottom: 24, background: 'var(--bg-surface)', border: '1px solid var(--border-bright)', borderRadius: 'var(--radius-lg)', padding: 10 }}>
                    <input value={sid} onChange={e => setSid(e.target.value)} onKeyDown={e => e.key === 'Enter' && load()} placeholder="Enter session ID…"
                        style={{ flex: 1, background: 'transparent', border: 'none', outline: 'none', color: 'var(--text-primary)', fontFamily: 'var(--font-mono)', fontSize: '0.78rem', padding: '0 8px' }} />
                    {loaded && (
                        <button onClick={clear} disabled={clearing} style={{ padding: '6px 14px', borderRadius: 8, background: 'var(--coral-dim)', border: '1px solid rgba(255,92,92,0.2)', color: 'var(--coral)', cursor: 'pointer', fontSize: '0.68rem', fontFamily: 'var(--font-mono)', fontWeight: 700 }}>
                            {clearing ? 'Clearing…' : '✕ Clear'}
                        </button>
                    )}
                    <button onClick={load} disabled={loading || !sid.trim()} style={{ padding: '6px 18px', borderRadius: 8, background: sid.trim() ? 'var(--cyan)' : 'var(--bg-overlay)', border: 'none', cursor: sid.trim() ? 'pointer' : 'default', color: sid.trim() ? 'var(--bg-void)' : 'var(--text-muted)', fontFamily: 'var(--font-mono)', fontSize: '0.72rem', fontWeight: 700, letterSpacing: '0.05em', transition: 'all 0.2s' }}>
                        {loading ? 'Loading…' : 'Fetch →'}
                    </button>
                </div>

                {sessionId && sessionId !== sid && (
                    <div style={{ marginBottom: 16, padding: '8px 14px', background: 'var(--amber-dim)', border: '1px solid rgba(255,184,0,0.2)', borderRadius: 'var(--radius-md)', display: 'flex', alignItems: 'center', gap: 10 }}>
                        <span style={{ fontSize: '0.72rem', color: 'var(--amber)' }}>Active session:</span>
                        <code style={{ fontSize: '0.68rem', color: 'var(--text-primary)' }}>{sessionId}</code>
                        <button onClick={() => setSid(sessionId)} style={{ marginLeft: 'auto', padding: '2px 10px', background: 'var(--amber-dim)', border: '1px solid rgba(255,184,0,0.3)', borderRadius: 4, cursor: 'pointer', color: 'var(--amber)', fontSize: '0.65rem', fontFamily: 'var(--font-mono)' }}>Use this →</button>
                    </div>
                )}

                {error && (
                    <div style={{ marginBottom: 16, padding: '10px 14px', background: 'var(--coral-dim)', border: '1px solid rgba(255,92,92,0.2)', borderRadius: 'var(--radius-md)', fontSize: '0.74rem', color: 'var(--coral)', fontFamily: 'var(--font-mono)', animation: 'fadeSlideIn 0.2s ease' }}>⚠ {error}</div>
                )}

                {loaded && (
                    <div>
                        <div style={{ fontSize: '0.62rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)', textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: 16 }}>
                            {messages.length} message{messages.length !== 1 ? 's' : ''} · session: {sid}
                        </div>
                        {messages.length === 0 ? (
                            <div style={{ textAlign: 'center', padding: '48px 24px', color: 'var(--text-muted)', fontSize: '0.8rem', background: 'var(--bg-surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius-lg)' }}>
                                No messages found for this session.
                            </div>
                        ) : (
                            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                                {messages.map((msg, i) => (
                                    <div key={i} style={{ display: 'flex', gap: 12, padding: '14px 16px', background: 'var(--bg-surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius-md)', animation: `fadeSlideIn 0.3s ${i * 0.03}s ease both` }}>
                                        <RoleIcon role={msg.role} />
                                        <div style={{ flex: 1, minWidth: 0 }}>
                                            <div style={{ fontSize: '0.6rem', fontFamily: 'var(--font-mono)', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.08em', marginBottom: 6 }}>{msg.role}</div>
                                            <p style={{ fontSize: '0.8rem', lineHeight: 1.65, color: 'var(--text-secondary)', whiteSpace: 'pre-wrap', wordBreak: 'break-word', margin: 0 }}>{msg.content}</p>
                                        </div>
                                        <div style={{ fontSize: '0.6rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)', flexShrink: 0 }}>#{i + 1}</div>
                                    </div>
                                ))}
                            </div>
                        )}
                    </div>
                )}
            </div>
        </div>
    )
}
