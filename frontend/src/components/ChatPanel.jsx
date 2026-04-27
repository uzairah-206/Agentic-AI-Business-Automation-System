// frontend/src/components/ChatPanel.jsx
import { useState, useRef, useEffect } from 'react'
import { askAgent } from '../utils/api.js'

const SUGGESTED = [
    'Analyse the uploaded CSV and show me key statistics',
    'What are the top correlations in my dataset?',
    'Run a prediction using the iris_gradient_boosting model',
    'Fetch the latest EUR/USD exchange rate from an external API',
    'What patterns can you find in the conversation history?',
]

function ToolBadge({ name }) {
    const icons = {
        data_analysis_tool: '📊',
        csv_reader_tool: '📄',
        ml_prediction_tool: '⬡',
        external_api_tool: '🌐',
        vector_search_tool: '◈',
    }
    return (
        <span style={{
            display: 'inline-flex', alignItems: 'center', gap: 4,
            padding: '1px 7px', borderRadius: 100,
            background: 'var(--cyan-dim)', color: 'var(--cyan)',
            border: '1px solid rgba(0,229,255,0.15)',
            fontSize: '0.62rem', fontFamily: 'var(--font-mono)',
            fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.05em',
        }}>
            {icons[name] || '🔧'} {name.replace(/_tool$/, '').replace(/_/g, ' ')}
        </span>
    )
}

function Message({ msg }) {
    const isUser = msg.role === 'user'

    return (
        <div style={{
            display: 'flex',
            flexDirection: isUser ? 'row-reverse' : 'row',
            gap: 12,
            animation: 'fadeSlideIn 0.3s ease both',
            marginBottom: 20,
        }}>
            {/* Avatar */}
            <div style={{
                width: 34, height: 34, borderRadius: 8,
                flexShrink: 0,
                display: 'flex', alignItems: 'center', justifyContent: 'center',
                fontSize: '0.8rem', fontWeight: 700,
                background: isUser
                    ? 'linear-gradient(135deg, #2a3a5c, #1e2d47)'
                    : 'linear-gradient(135deg, var(--cyan), var(--violet))',
                border: isUser ? '1px solid var(--border)' : 'none',
                boxShadow: isUser ? 'none' : 'var(--shadow-cyan)',
                color: isUser ? 'var(--text-secondary)' : 'var(--bg-void)',
                alignSelf: 'flex-start',
                marginTop: 2,
            }}>
                {isUser ? 'U' : 'A'}
            </div>

            {/* Bubble */}
            <div style={{ maxWidth: '72%', minWidth: 0 }}>
                <div style={{
                    padding: '12px 16px',
                    borderRadius: isUser ? '14px 4px 14px 14px' : '4px 14px 14px 14px',
                    background: isUser ? 'var(--bg-raised)' : 'var(--bg-surface)',
                    border: `1px solid ${isUser ? 'var(--border)' : 'var(--border-bright)'}`,
                    boxShadow: isUser ? 'none' : '0 2px 12px rgba(0,0,0,0.3)',
                    position: 'relative',
                }}>
                    {/* Loading dots */}
                    {msg.loading ? (
                        <div style={{ display: 'flex', gap: 5, padding: '4px 0' }}>
                            {[0, 1, 2].map(i => (
                                <div key={i} style={{
                                    width: 7, height: 7, borderRadius: '50%',
                                    background: 'var(--cyan)',
                                    animation: `blink 1.2s ${i * 0.2}s infinite`,
                                }} />
                            ))}
                        </div>
                    ) : (
                        <p style={{
                            fontSize: '0.82rem', lineHeight: 1.65,
                            color: isUser ? 'var(--text-secondary)' : 'var(--text-primary)',
                            fontFamily: 'var(--font-body)',
                            whiteSpace: 'pre-wrap', wordBreak: 'break-word',
                            margin: 0,
                        }}>
                            {msg.content}
                        </p>
                    )}
                </div>

                {/* Metadata row */}
                {msg.meta && !msg.loading && (
                    <div style={{
                        display: 'flex', flexWrap: 'wrap',
                        gap: 6, marginTop: 7, paddingLeft: 4,
                        alignItems: 'center',
                    }}>
                        {msg.meta.tools_used?.map(t => <ToolBadge key={t} name={t} />)}
                        {msg.meta.steps > 0 && (
                            <span style={{
                                fontSize: '0.6rem', color: 'var(--text-muted)',
                                fontFamily: 'var(--font-mono)',
                            }}>{msg.meta.steps} steps · {Math.round(msg.meta.latency_ms)}ms</span>
                        )}
                    </div>
                )}
            </div>
        </div>
    )
}

export default function ChatPanel({ sessionId, onSessionChange }) {
    const [messages, setMessages] = useState([])
    const [input, setInput] = useState('')
    const [loading, setLoading] = useState(false)
    const [error, setError] = useState(null)
    const bottomRef = useRef(null)
    const inputRef = useRef(null)

    useEffect(() => {
        bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
    }, [messages])

    const send = async (text) => {
        const query = (text || input).trim()
        if (!query || loading) return
        setInput('')
        setError(null)

        const userMsg = { id: Date.now(), role: 'user', content: query }
        const thinkMsg = { id: Date.now() + 1, role: 'assistant', content: '', loading: true }
        setMessages(prev => [...prev, userMsg, thinkMsg])
        setLoading(true)

        try {
            const res = await askAgent({ query, session_id: sessionId })
            if (!sessionId) onSessionChange(res.session_id)
            setMessages(prev => prev.map(m =>
                m.id === thinkMsg.id
                    ? { ...m, content: res.response, loading: false, meta: res }
                    : m
            ))
        } catch (err) {
            setMessages(prev => prev.map(m =>
                m.id === thinkMsg.id
                    ? { ...m, content: `Error: ${err.message}`, loading: false }
                    : m
            ))
            setError(err.message)
        } finally {
            setLoading(false)
            setTimeout(() => inputRef.current?.focus(), 50)
        }
    }

    const handleKey = e => {
        if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send() }
    }

    return (
        <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>

            {/* Session bar */}
            <div style={{
                padding: '10px 20px',
                borderBottom: '1px solid var(--border)',
                display: 'flex', alignItems: 'center', gap: 12,
                background: 'var(--bg-surface)',
            }}>
                <span style={{ fontSize: '0.62rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
                    SESSION
                </span>
                <code style={{
                    fontSize: '0.68rem', color: 'var(--cyan)',
                    background: 'var(--cyan-dim)', padding: '2px 8px', borderRadius: 4,
                }}>
                    {sessionId || 'new session'}
                </code>
                {sessionId && (
                    <button
                        onClick={() => { setMessages([]); onSessionChange(null) }}
                        style={{
                            marginLeft: 'auto', padding: '3px 10px',
                            background: 'transparent', border: '1px solid var(--border)',
                            borderRadius: 'var(--radius-sm)', cursor: 'pointer',
                            color: 'var(--text-muted)', fontSize: '0.65rem',
                            fontFamily: 'var(--font-mono)',
                            transition: 'all 0.15s',
                        }}
                        onMouseEnter={e => e.currentTarget.style.color = 'var(--coral)'}
                        onMouseLeave={e => e.currentTarget.style.color = 'var(--text-muted)'}
                    >
                        ✕ Clear
                    </button>
                )}
            </div>

            {/* Messages */}
            <div style={{
                flex: 1, overflowY: 'auto',
                padding: '24px 24px 0',
            }}>
                {messages.length === 0 && (
                    <div style={{ textAlign: 'center', paddingTop: 60, animation: 'fadeIn 0.5s ease' }}>
                        <div style={{
                            fontSize: '2.5rem', marginBottom: 12,
                            background: 'linear-gradient(135deg, var(--cyan), var(--violet))',
                            WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent',
                            fontFamily: 'var(--font-display)', fontWeight: 800,
                        }}>◈</div>
                        <h2 style={{
                            fontFamily: 'var(--font-display)', fontWeight: 700,
                            fontSize: '1.1rem', color: 'var(--text-primary)', marginBottom: 8,
                        }}>Ask the Agent</h2>
                        <p style={{ color: 'var(--text-muted)', fontSize: '0.78rem', marginBottom: 28 }}>
                            Analyse data · predict outcomes · query APIs · search memory
                        </p>
                        {/* Suggestions */}
                        <div style={{ display: 'flex', flexDirection: 'column', gap: 8, maxWidth: 520, margin: '0 auto' }}>
                            {SUGGESTED.map((s, i) => (
                                <button
                                    key={i}
                                    onClick={() => send(s)}
                                    style={{
                                        textAlign: 'left',
                                        padding: '10px 14px',
                                        background: 'var(--bg-raised)',
                                        border: '1px solid var(--border)',
                                        borderRadius: 'var(--radius-md)',
                                        cursor: 'pointer',
                                        color: 'var(--text-secondary)',
                                        fontSize: '0.75rem',
                                        transition: 'all 0.18s ease',
                                        animation: `fadeSlideIn 0.4s ${i * 0.06}s ease both`,
                                    }}
                                    onMouseEnter={e => {
                                        e.currentTarget.style.borderColor = 'var(--border-bright)'
                                        e.currentTarget.style.color = 'var(--text-primary)'
                                        e.currentTarget.style.background = 'var(--bg-hover)'
                                    }}
                                    onMouseLeave={e => {
                                        e.currentTarget.style.borderColor = 'var(--border)'
                                        e.currentTarget.style.color = 'var(--text-secondary)'
                                        e.currentTarget.style.background = 'var(--bg-raised)'
                                    }}
                                >
                                    <span style={{ color: 'var(--cyan)', marginRight: 8 }}>→</span>
                                    {s}
                                </button>
                            ))}
                        </div>
                    </div>
                )}

                {messages.map((msg) => (
                    <Message key={msg.id} msg={msg} />
                ))}
                <div ref={bottomRef} style={{ height: 24 }} />
            </div>

            {/* Error bar */}
            {error && (
                <div style={{
                    margin: '0 20px',
                    padding: '8px 12px',
                    background: 'var(--coral-dim)',
                    border: '1px solid rgba(255,92,92,0.2)',
                    borderRadius: 'var(--radius-md)',
                    fontSize: '0.72rem', color: 'var(--coral)',
                    fontFamily: 'var(--font-mono)',
                }}>
                    ⚠ {error}
                </div>
            )}

            {/* Input */}
            <div style={{
                padding: '14px 20px',
                borderTop: '1px solid var(--border)',
                background: 'var(--bg-surface)',
            }}>
                <div style={{
                    display: 'flex', gap: 10, alignItems: 'flex-end',
                    background: 'var(--bg-raised)',
                    border: '1px solid var(--border-bright)',
                    borderRadius: 'var(--radius-lg)',
                    padding: '10px 10px 10px 16px',
                    transition: 'box-shadow 0.2s',
                    boxShadow: loading ? 'var(--shadow-cyan)' : 'none',
                }}>
                    <textarea
                        ref={inputRef}
                        value={input}
                        onChange={e => setInput(e.target.value)}
                        onKeyDown={handleKey}
                        placeholder="Ask the agent anything…   (Enter to send, Shift+Enter for new line)"
                        disabled={loading}
                        rows={1}
                        style={{
                            flex: 1, background: 'transparent',
                            border: 'none', outline: 'none',
                            color: 'var(--text-primary)',
                            fontSize: '0.82rem', lineHeight: 1.6,
                            resize: 'none', fontFamily: 'var(--font-body)',
                            maxHeight: 120, overflowY: 'auto',
                        }}
                        onInput={e => {
                            e.target.style.height = 'auto'
                            e.target.style.height = Math.min(e.target.scrollHeight, 120) + 'px'
                        }}
                    />
                    <button
                        onClick={() => send()}
                        disabled={!input.trim() || loading}
                        style={{
                            width: 36, height: 36, borderRadius: 10,
                            background: input.trim() && !loading
                                ? 'linear-gradient(135deg, var(--cyan), var(--violet))'
                                : 'var(--bg-overlay)',
                            border: 'none', cursor: input.trim() && !loading ? 'pointer' : 'default',
                            color: input.trim() && !loading ? 'var(--bg-void)' : 'var(--text-muted)',
                            fontSize: '1rem',
                            display: 'flex', alignItems: 'center', justifyContent: 'center',
                            flexShrink: 0,
                            transition: 'all 0.2s ease',
                            boxShadow: input.trim() && !loading ? 'var(--shadow-cyan)' : 'none',
                        }}
                    >
                        {loading
                            ? <span style={{ width: 14, height: 14, border: '2px solid currentColor', borderTopColor: 'transparent', borderRadius: '50%', display: 'block', animation: 'spin 0.8s linear infinite' }} />
                            : '↑'
                        }
                    </button>
                </div>
                <div style={{ textAlign: 'center', marginTop: 8, fontSize: '0.6rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
                    ENTER TO SEND · SHIFT+ENTER FOR NEWLINE
                </div>
            </div>
        </div>
    )
}
