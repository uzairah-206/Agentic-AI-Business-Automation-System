// frontend/src/components/Sidebar.jsx
import { useState } from 'react'

const NAV_ITEMS = [
    { id: 'chat', icon: '◈', label: 'Agent Chat', sub: 'Ask anything' },
    { id: 'upload', icon: '⊞', label: 'Data Upload', sub: 'CSV / Excel' },
    { id: 'history', icon: '◷', label: 'History', sub: 'Past sessions' },
    { id: 'predict', icon: '⬡', label: 'ML Predict', sub: 'Run models' },
    { id: 'health', icon: '◉', label: 'System', sub: 'Health & status' },
]

export default function Sidebar({ active, onNav, health }) {
    const [collapsed, setCollapsed] = useState(false)
    const isHealthy = health?.status === 'healthy'

    return (
        <aside style={{
            width: collapsed ? 64 : 220,
            minHeight: '100vh',
            background: 'linear-gradient(180deg, var(--bg-surface) 0%, var(--bg-base) 100%)',
            borderRight: '1px solid var(--border)',
            display: 'flex',
            flexDirection: 'column',
            transition: 'width 0.28s cubic-bezier(0.4,0,0.2,1)',
            flexShrink: 0,
            position: 'relative',
            zIndex: 10,
        }}>

            {/* Logo */}
            <div style={{
                padding: collapsed ? '20px 0' : '20px 18px',
                borderBottom: '1px solid var(--border)',
                display: 'flex',
                alignItems: 'center',
                gap: 10,
                justifyContent: collapsed ? 'center' : 'flex-start',
                minHeight: 72,
            }}>
                <div style={{
                    width: 32, height: 32, flexShrink: 0,
                    background: 'linear-gradient(135deg, var(--cyan) 0%, var(--violet) 100%)',
                    borderRadius: 6,
                    display: 'flex', alignItems: 'center', justifyContent: 'center',
                    fontSize: '0.9rem', fontWeight: 700,
                    boxShadow: 'var(--shadow-cyan)',
                }}>A</div>
                {!collapsed && (
                    <div style={{ overflow: 'hidden' }}>
                        <div style={{
                            fontFamily: 'var(--font-display)',
                            fontWeight: 800, fontSize: '0.85rem',
                            letterSpacing: '0.08em', color: 'var(--text-primary)',
                            textTransform: 'uppercase', lineHeight: 1.2,
                            whiteSpace: 'nowrap',
                        }}>Agentic AI</div>
                        <div style={{
                            fontSize: '0.6rem', color: 'var(--text-muted)',
                            fontFamily: 'var(--font-mono)',
                            letterSpacing: '0.1em', textTransform: 'uppercase',
                        }}>Business Suite</div>
                    </div>
                )}
            </div>

            {/* Navigation */}
            <nav style={{ flex: 1, padding: '12px 8px' }}>
                {NAV_ITEMS.map((item, i) => {
                    const isActive = active === item.id
                    return (
                        <button
                            key={item.id}
                            onClick={() => onNav(item.id)}
                            title={collapsed ? item.label : undefined}
                            style={{
                                width: '100%',
                                display: 'flex',
                                alignItems: 'center',
                                gap: collapsed ? 0 : 10,
                                padding: collapsed ? '10px 0' : '10px 12px',
                                justifyContent: collapsed ? 'center' : 'flex-start',
                                background: isActive ? 'var(--cyan-dim)' : 'transparent',
                                border: isActive ? '1px solid var(--border-bright)' : '1px solid transparent',
                                borderRadius: 'var(--radius-md)',
                                cursor: 'pointer',
                                color: isActive ? 'var(--cyan)' : 'var(--text-secondary)',
                                transition: 'all 0.18s ease',
                                marginBottom: 2,
                                animation: `fadeSlideIn 0.3s ${i * 0.05}s ease both`,
                            }}
                            onMouseEnter={e => {
                                if (!isActive) {
                                    e.currentTarget.style.background = 'var(--bg-hover)'
                                    e.currentTarget.style.color = 'var(--text-primary)'
                                }
                            }}
                            onMouseLeave={e => {
                                if (!isActive) {
                                    e.currentTarget.style.background = 'transparent'
                                    e.currentTarget.style.color = 'var(--text-secondary)'
                                }
                            }}
                        >
                            <span style={{
                                fontSize: '1.1rem',
                                width: 20, textAlign: 'center',
                                flexShrink: 0,
                                color: isActive ? 'var(--cyan)' : 'inherit',
                            }}>{item.icon}</span>
                            {!collapsed && (
                                <div style={{ textAlign: 'left', overflow: 'hidden' }}>
                                    <div style={{
                                        fontSize: '0.78rem', fontWeight: 600,
                                        fontFamily: 'var(--font-display)',
                                        whiteSpace: 'nowrap',
                                    }}>{item.label}</div>
                                    <div style={{
                                        fontSize: '0.62rem', color: isActive ? 'rgba(0,229,255,0.6)' : 'var(--text-muted)',
                                        fontFamily: 'var(--font-mono)',
                                    }}>{item.sub}</div>
                                </div>
                            )}
                        </button>
                    )
                })}
            </nav>

            {/* Status badge */}
            {!collapsed && (
                <div style={{
                    padding: '12px 16px',
                    borderTop: '1px solid var(--border)',
                }}>
                    <div style={{
                        display: 'flex', alignItems: 'center', gap: 8,
                        padding: '8px 10px',
                        background: isHealthy ? 'var(--emerald-dim)' : 'var(--coral-dim)',
                        borderRadius: 'var(--radius-md)',
                        border: `1px solid ${isHealthy ? 'rgba(0,230,118,0.2)' : 'rgba(255,92,92,0.2)'}`,
                    }}>
                        <span style={{
                            width: 7, height: 7, borderRadius: '50%',
                            background: isHealthy ? 'var(--emerald)' : 'var(--coral)',
                            flexShrink: 0,
                            boxShadow: isHealthy ? '0 0 6px var(--emerald)' : '0 0 6px var(--coral)',
                            animation: isHealthy ? 'pulse-cyan 2s infinite' : 'none',
                        }} />
                        <span style={{
                            fontFamily: 'var(--font-mono)',
                            fontSize: '0.62rem', fontWeight: 700,
                            color: isHealthy ? 'var(--emerald)' : 'var(--coral)',
                            textTransform: 'uppercase', letterSpacing: '0.08em',
                        }}>
                            {health ? (isHealthy ? 'All Systems Go' : 'Degraded') : 'Checking...'}
                        </span>
                    </div>
                </div>
            )}

            {/* Collapse toggle */}
            <button
                onClick={() => setCollapsed(c => !c)}
                style={{
                    position: 'absolute', right: -12, top: 82,
                    width: 24, height: 24,
                    background: 'var(--bg-raised)',
                    border: '1px solid var(--border-bright)',
                    borderRadius: '50%',
                    cursor: 'pointer',
                    color: 'var(--text-secondary)',
                    fontSize: '0.6rem',
                    display: 'flex', alignItems: 'center', justifyContent: 'center',
                    zIndex: 20,
                    transition: 'all 0.2s ease',
                }}
                onMouseEnter={e => { e.currentTarget.style.color = 'var(--cyan)'; e.currentTarget.style.borderColor = 'var(--cyan)' }}
                onMouseLeave={e => { e.currentTarget.style.color = 'var(--text-secondary)'; e.currentTarget.style.borderColor = 'var(--border-bright)' }}
            >
                {collapsed ? '▶' : '◀'}
            </button>
        </aside>
    )
}
