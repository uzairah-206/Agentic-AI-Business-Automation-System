// frontend/src/components/Header.jsx

const PAGE_LABELS = {
    chat: { title: 'Agent Chat', icon: '◈', sub: 'Multi-step AI reasoning with tools and memory' },
    upload: { title: 'Data Upload', icon: '⊞', sub: 'Upload datasets for analysis' },
    history: { title: 'History', icon: '◷', sub: 'Browse conversation sessions from Redis memory' },
    predict: { title: 'ML Predict', icon: '⬡', sub: 'Run registered scikit-learn models directly' },
    health: { title: 'System', icon: '◉', sub: 'Backend health, services and pipeline control' },
}

export default function Header({ page, sessionId }) {
    const info = PAGE_LABELS[page] || PAGE_LABELS.chat
    const now = new Date()

    return (
        <header style={{
            height: 56,
            background: 'var(--bg-surface)',
            borderBottom: '1px solid var(--border)',
            display: 'flex',
            alignItems: 'center',
            padding: '0 24px',
            gap: 16,
            flexShrink: 0,
        }}>
            {/* Page info */}
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                <span style={{
                    fontSize: '1rem',
                    background: 'linear-gradient(135deg, var(--cyan), var(--violet))',
                    WebkitBackgroundClip: 'text',
                    WebkitTextFillColor: 'transparent',
                }}>{info.icon}</span>
                <div>
                    <div style={{
                        fontFamily: 'var(--font-display)',
                        fontWeight: 700, fontSize: '0.88rem',
                        lineHeight: 1.2,
                    }}>{info.title}</div>
                    <div style={{
                        fontSize: '0.6rem',
                        color: 'var(--text-muted)',
                        fontFamily: 'var(--font-mono)',
                    }}>{info.sub}</div>
                </div>
            </div>

            {/* Spacer */}
            <div style={{ flex: 1 }} />

            {/* Session pill */}
            {sessionId && (
                <div style={{
                    display: 'flex', alignItems: 'center', gap: 8,
                    padding: '4px 10px',
                    background: 'var(--bg-raised)',
                    border: '1px solid var(--border)',
                    borderRadius: 100,
                }}>
                    <span style={{ width: 6, height: 6, borderRadius: '50%', background: 'var(--emerald)', boxShadow: '0 0 5px var(--emerald)', flexShrink: 0 }} />
                    <code style={{ fontSize: '0.62rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
                        {sessionId.slice(0, 12)}…
                    </code>
                </div>
            )}

            {/* Clock */}
            <div style={{
                fontSize: '0.65rem',
                color: 'var(--text-muted)',
                fontFamily: 'var(--font-mono)',
            }}>
                {now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
            </div>
        </header>
    )
}
