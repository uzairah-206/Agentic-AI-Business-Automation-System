// frontend/src/components/PredictPanel.jsx
import { useState } from 'react'
import { predict } from '../utils/api.js'

const PRESETS = {
    'iris_gradient_boosting': {
        features: { 'sepal length (cm)': 5.1, 'sepal width (cm)': 3.5, 'petal length (cm)': 1.4, 'petal width (cm)': 0.2 },
    },
    'custom': { features: {} },
}

function ConfidenceBar({ value }) {
    const pct = Math.round(value * 100)
    const color = pct >= 80 ? 'var(--emerald)' : pct >= 60 ? 'var(--cyan)' : pct >= 40 ? 'var(--amber)' : 'var(--coral)'
    return (
        <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
                <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>Confidence</span>
                <span style={{ fontSize: '0.8rem', fontFamily: 'var(--font-mono)', fontWeight: 700, color }}>{pct}%</span>
            </div>
            <div style={{ height: 6, background: 'var(--bg-overlay)', borderRadius: 3, overflow: 'hidden' }}>
                <div style={{ height: '100%', width: `${pct}%`, background: `linear-gradient(90deg, ${color}, ${color}88)`, borderRadius: 3, transition: 'width 0.8s cubic-bezier(0.4,0,0.2,1)', boxShadow: `0 0 8px ${color}` }} />
            </div>
        </div>
    )
}

export default function PredictPanel() {
    const [modelName, setModelName] = useState('iris_gradient_boosting')
    const [modelVersion, setModelVersion] = useState('latest')
    const [features, setFeatures] = useState(PRESETS['iris_gradient_boosting'].features)
    const [returnProba, setReturnProba] = useState(true)
    const [newKey, setNewKey] = useState('')
    const [newVal, setNewVal] = useState('')
    const [result, setResult] = useState(null)
    const [loading, setLoading] = useState(false)
    const [error, setError] = useState(null)

    const loadPreset = (name) => { setModelName(name === 'custom' ? '' : name); setFeatures(PRESETS[name]?.features || {}); setResult(null) }
    const updateFeature = (k, v) => setFeatures(prev => ({ ...prev, [k]: parseFloat(v) || v }))
    const removeFeature = (k) => setFeatures(prev => { const n = { ...prev }; delete n[k]; return n })
    const addFeature = () => { if (!newKey.trim()) return; setFeatures(prev => ({ ...prev, [newKey.trim()]: parseFloat(newVal) || newVal })); setNewKey(''); setNewVal('') }

    const run = async () => {
        if (!modelName.trim() || Object.keys(features).length === 0) return
        setLoading(true); setError(null); setResult(null)
        try {
            const res = await predict({ model_name: modelName, model_version: modelVersion, features, return_proba: returnProba })
            setResult(res)
        } catch (err) { setError(err.message) }
        finally { setLoading(false) }
    }

    const inputStyle = { width: '100%', padding: '9px 12px', background: 'var(--bg-raised)', border: '1px solid var(--border)', borderRadius: 'var(--radius-md)', color: 'var(--text-primary)', fontFamily: 'var(--font-mono)', fontSize: '0.78rem', outline: 'none' }

    return (
        <div style={{ padding: 28, overflowY: 'auto', height: '100%' }}>
            <div style={{ maxWidth: 700, margin: '0 auto' }}>
                <div style={{ marginBottom: 24 }}>
                    <h2 style={{ fontFamily: 'var(--font-display)', fontSize: '1.4rem', marginBottom: 4 }}>ML Prediction</h2>
                    <p style={{ color: 'var(--text-muted)', fontSize: '0.78rem' }}>Call a registered scikit-learn model with custom feature values.</p>
                </div>

                {/* Preset selector */}
                <div style={{ marginBottom: 20 }}>
                    <div style={{ fontSize: '0.62rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)', textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: 8 }}>Quick Presets</div>
                    <div style={{ display: 'flex', gap: 8 }}>
                        {Object.keys(PRESETS).map(name => (
                            <button key={name} onClick={() => loadPreset(name)} style={{
                                padding: '5px 14px', borderRadius: 100,
                                background: modelName === name || (name === 'custom' && !PRESETS[modelName]) ? 'var(--cyan-dim)' : 'var(--bg-raised)',
                                border: `1px solid ${modelName === name ? 'var(--border-bright)' : 'var(--border)'}`,
                                color: modelName === name ? 'var(--cyan)' : 'var(--text-secondary)',
                                cursor: 'pointer', fontSize: '0.7rem', fontFamily: 'var(--font-mono)', fontWeight: 700, transition: 'all 0.15s',
                            }}>{name}</button>
                        ))}
                    </div>
                </div>

                {/* Model config */}
                <div style={{ display: 'grid', gridTemplateColumns: '1fr auto', gap: 10, marginBottom: 20 }}>
                    <div>
                        <label style={{ fontSize: '0.6rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)', textTransform: 'uppercase', letterSpacing: '0.1em', display: 'block', marginBottom: 6 }}>Model Name</label>
                        <input value={modelName} onChange={e => setModelName(e.target.value)} placeholder="iris_gradient_boosting" style={inputStyle} />
                    </div>
                    <div>
                        <label style={{ fontSize: '0.6rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)', textTransform: 'uppercase', letterSpacing: '0.1em', display: 'block', marginBottom: 6 }}>Version</label>
                        <input value={modelVersion} onChange={e => setModelVersion(e.target.value)} style={{ ...inputStyle, width: 90 }} />
                    </div>
                </div>

                {/* Features editor */}
                <div style={{ background: 'var(--bg-surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius-lg)', overflow: 'hidden', marginBottom: 20 }}>
                    <div style={{ padding: '10px 16px', borderBottom: '1px solid var(--border)', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                        <span style={{ fontSize: '0.62rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)', textTransform: 'uppercase', letterSpacing: '0.1em' }}>Features ({Object.keys(features).length})</span>
                        <label style={{ display: 'flex', alignItems: 'center', gap: 8, cursor: 'pointer' }}>
                            <span style={{ fontSize: '0.65rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>Return probabilities</span>
                            <div onClick={() => setReturnProba(v => !v)} style={{ width: 32, height: 18, borderRadius: 9, background: returnProba ? 'var(--cyan)' : 'var(--bg-overlay)', position: 'relative', cursor: 'pointer', transition: 'background 0.2s', flexShrink: 0 }}>
                                <div style={{ position: 'absolute', top: 3, left: returnProba ? 17 : 3, width: 12, height: 12, borderRadius: '50%', background: 'white', transition: 'left 0.2s' }} />
                            </div>
                        </label>
                    </div>
                    <div style={{ maxHeight: 240, overflowY: 'auto' }}>
                        {Object.entries(features).map(([key, val]) => (
                            <div key={key} style={{ display: 'flex', alignItems: 'center', gap: 0, borderBottom: '1px solid var(--border)' }}>
                                <div style={{ flex: 1, padding: '8px 16px', fontFamily: 'var(--font-mono)', fontSize: '0.74rem', color: 'var(--text-secondary)', borderRight: '1px solid var(--border)' }}>{key}</div>
                                <input type="number" value={val} onChange={e => updateFeature(key, e.target.value)} style={{ width: 100, padding: '8px 12px', background: 'transparent', border: 'none', outline: 'none', color: 'var(--cyan)', fontFamily: 'var(--font-mono)', fontSize: '0.78rem', textAlign: 'right' }} />
                                <button onClick={() => removeFeature(key)} style={{ padding: '0 12px', height: '100%', minHeight: 36, background: 'transparent', border: 'none', color: 'var(--text-muted)', cursor: 'pointer', fontSize: '0.7rem', transition: 'color 0.15s' }}
                                    onMouseEnter={e => e.currentTarget.style.color = 'var(--coral)'} onMouseLeave={e => e.currentTarget.style.color = 'var(--text-muted)'}>✕</button>
                            </div>
                        ))}
                    </div>
                    <div style={{ display: 'flex', gap: 0, borderTop: Object.keys(features).length > 0 ? '1px solid var(--border)' : 'none' }}>
                        <input value={newKey} onChange={e => setNewKey(e.target.value)} onKeyDown={e => e.key === 'Enter' && addFeature()} placeholder="feature_name" style={{ flex: 1, padding: '8px 16px', background: 'transparent', border: 'none', borderRight: '1px solid var(--border)', outline: 'none', color: 'var(--text-primary)', fontFamily: 'var(--font-mono)', fontSize: '0.74rem' }} />
                        <input value={newVal} onChange={e => setNewVal(e.target.value)} onKeyDown={e => e.key === 'Enter' && addFeature()} placeholder="value" type="number" style={{ width: 100, padding: '8px 12px', background: 'transparent', border: 'none', borderRight: '1px solid var(--border)', outline: 'none', color: 'var(--cyan)', fontFamily: 'var(--font-mono)', fontSize: '0.78rem', textAlign: 'right' }} />
                        <button onClick={addFeature} style={{ padding: '0 16px', background: 'transparent', border: 'none', cursor: 'pointer', color: 'var(--text-muted)', fontSize: '0.8rem', transition: 'color 0.15s' }}
                            onMouseEnter={e => e.currentTarget.style.color = 'var(--cyan)'} onMouseLeave={e => e.currentTarget.style.color = 'var(--text-muted)'}>+ Add</button>
                    </div>
                </div>

                {/* Run button */}
                <button onClick={run} disabled={loading || !modelName.trim()} style={{
                    width: '100%', padding: '13px',
                    background: modelName.trim() && !loading ? 'linear-gradient(90deg, var(--cyan) 0%, var(--violet) 100%)' : 'var(--bg-raised)',
                    border: 'none', borderRadius: 'var(--radius-lg)',
                    color: modelName.trim() && !loading ? 'var(--bg-void)' : 'var(--text-muted)',
                    fontFamily: 'var(--font-display)', fontWeight: 700, fontSize: '0.9rem', letterSpacing: '0.05em',
                    cursor: modelName.trim() && !loading ? 'pointer' : 'default', transition: 'all 0.2s',
                    boxShadow: modelName.trim() && !loading ? 'var(--shadow-cyan)' : 'none',
                    display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 10, marginBottom: 20,
                }}>
                    {loading ? <><span style={{ width: 16, height: 16, border: '2px solid currentColor', borderTopColor: 'transparent', borderRadius: '50%', display: 'inline-block', animation: 'spin 0.8s linear infinite' }} /> Running…</> : '⬡ Run Prediction'}
                </button>

                {error && <div style={{ marginBottom: 16, padding: '10px 14px', background: 'var(--coral-dim)', border: '1px solid rgba(255,92,92,0.2)', borderRadius: 'var(--radius-md)', fontSize: '0.74rem', color: 'var(--coral)', fontFamily: 'var(--font-mono)', animation: 'fadeSlideIn 0.2s ease' }}>⚠ {error}</div>}

                {result && (
                    <div style={{ background: 'var(--bg-surface)', border: '1px solid var(--border-bright)', borderRadius: 'var(--radius-lg)', overflow: 'hidden', animation: 'fadeSlideIn 0.35s ease' }}>
                        <div style={{ padding: '12px 18px', borderBottom: '1px solid var(--border)', display: 'flex', alignItems: 'center', gap: 10 }}>
                            <span className="tag tag-emerald">✓ Prediction Complete</span>
                            <span style={{ fontSize: '0.62rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)', marginLeft: 'auto' }}>{result.latency_ms?.toFixed(0)}ms</span>
                        </div>
                        <div style={{ padding: '20px 18px', display: 'flex', flexDirection: 'column', gap: 16 }}>
                            <div>
                                <div style={{ fontSize: '0.6rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)', textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: 8 }}>Prediction</div>
                                <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                                    {result.prediction?.map((p, i) => (
                                        <span key={i} style={{ padding: '8px 16px', background: 'var(--cyan-dim)', border: '1px solid var(--border-bright)', borderRadius: 'var(--radius-md)', fontFamily: 'var(--font-mono)', fontSize: '1.1rem', fontWeight: 700, color: 'var(--cyan)' }}>{String(p)}</span>
                                    ))}
                                </div>
                            </div>
                            {result.confidence != null && <ConfidenceBar value={result.confidence} />}
                            {result.probabilities && (
                                <div>
                                    <div style={{ fontSize: '0.6rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)', textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: 8 }}>Class Probabilities</div>
                                    <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                                        {result.probabilities[0]?.map((p, i) => (
                                            <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                                                <span style={{ fontSize: '0.7rem', fontFamily: 'var(--font-mono)', color: 'var(--text-muted)', width: 50 }}>Class {i}</span>
                                                <div style={{ flex: 1, height: 5, background: 'var(--bg-overlay)', borderRadius: 3, overflow: 'hidden' }}>
                                                    <div style={{ height: '100%', width: `${Math.round(p * 100)}%`, background: 'linear-gradient(90deg, var(--cyan), var(--violet))', borderRadius: 3, transition: 'width 0.8s ease' }} />
                                                </div>
                                                <span style={{ fontSize: '0.7rem', fontFamily: 'var(--font-mono)', color: 'var(--text-secondary)', width: 42, textAlign: 'right' }}>{(p * 100).toFixed(1)}%</span>
                                            </div>
                                        ))}
                                    </div>
                                </div>
                            )}
                        </div>
                    </div>
                )}
            </div>
        </div>
    )
}
