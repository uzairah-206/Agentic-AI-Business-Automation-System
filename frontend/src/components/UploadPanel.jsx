// frontend/src/components/UploadPanel.jsx
import { useState, useRef } from 'react'
import { uploadFile } from '../utils/api.js'

function fileIcon(type) {
    if (type?.includes('csv') || type?.includes('text')) return '📄'
    if (type?.includes('excel') || type?.includes('sheet')) return '📊'
    return '📁'
}

function StatCard({ label, value, accent }) {
    return (
        <div style={{
            padding: '14px 16px',
            background: 'var(--bg-raised)',
            border: '1px solid var(--border)',
            borderRadius: 'var(--radius-md)',
            flex: '1 1 140px',
            animation: 'fadeSlideIn 0.3s ease both',
        }}>
            <div style={{ fontSize: '0.6rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)', textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: 6 }}>
                {label}
            </div>
            <div style={{
                fontSize: '1.3rem', fontWeight: 700,
                fontFamily: 'var(--font-mono)',
                color: accent || 'var(--text-primary)',
            }}>
                {value ?? '—'}
            </div>
        </div>
    )
}

export default function UploadPanel({ sessionId }) {
    const [dragging, setDragging] = useState(false)
    const [uploading, setUploading] = useState(false)
    const [uploads, setUploads] = useState([])
    const [error, setError] = useState(null)
    const fileInputRef = useRef(null)

    const handleFile = async (file) => {
        if (!file) return
        const allowed = ['.csv', '.xlsx', '.xls', '.txt']
        const ext = '.' + file.name.split('.').pop().toLowerCase()
        if (!allowed.includes(ext)) {
            setError(`File type "${ext}" not supported. Use: ${allowed.join(', ')}`)
            return
        }
        setError(null)
        setUploading(true)
        try {
            const result = await uploadFile(file, sessionId)
            setUploads(prev => [result, ...prev])
        } catch (err) {
            setError(err.message)
        } finally {
            setUploading(false)
        }
    }

    const onDrop = e => {
        e.preventDefault(); setDragging(false)
        handleFile(e.dataTransfer.files[0])
    }

    return (
        <div style={{ padding: '28px', overflowY: 'auto', height: '100%' }}>
            <div style={{ maxWidth: 700, margin: '0 auto' }}>

                {/* Header */}
                <div style={{ marginBottom: 28 }}>
                    <h2 style={{ fontFamily: 'var(--font-display)', fontSize: '1.4rem', marginBottom: 4 }}>
                        Data Upload
                    </h2>
                    <p style={{ color: 'var(--text-muted)', fontSize: '0.78rem' }}>
                        Upload CSV or Excel files. Once uploaded, reference them in the Agent Chat.
                    </p>
                </div>

                {/* Drop zone */}
                <div
                    onDragOver={e => { e.preventDefault(); setDragging(true) }}
                    onDragLeave={() => setDragging(false)}
                    onDrop={onDrop}
                    onClick={() => fileInputRef.current?.click()}
                    style={{
                        border: `2px dashed ${dragging ? 'var(--cyan)' : 'var(--border-bright)'}`,
                        borderRadius: 'var(--radius-xl)',
                        padding: '52px 24px',
                        textAlign: 'center',
                        cursor: uploading ? 'wait' : 'pointer',
                        background: dragging ? 'var(--cyan-glow)' : 'var(--bg-surface)',
                        transition: 'all 0.2s ease',
                        boxShadow: dragging ? 'var(--shadow-cyan)' : 'none',
                        marginBottom: 24,
                        position: 'relative',
                        overflow: 'hidden',
                    }}
                >
                    {/* Animated corner decorations */}
                    {['top-left', 'top-right', 'bottom-left', 'bottom-right'].map(pos => (
                        <div key={pos} style={{
                            position: 'absolute',
                            width: 18, height: 18,
                            borderColor: dragging ? 'var(--cyan)' : 'var(--border-bright)',
                            borderStyle: 'solid',
                            borderWidth: 0,
                            ...(pos.includes('top') ? { top: 12, borderTopWidth: 2 } : { bottom: 12, borderBottomWidth: 2 }),
                            ...(pos.includes('left') ? { left: 12, borderLeftWidth: 2 } : { right: 12, borderRightWidth: 2 }),
                            transition: 'border-color 0.2s',
                        }} />
                    ))}

                    {uploading ? (
                        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 14 }}>
                            <div style={{
                                width: 40, height: 40,
                                border: '3px solid var(--border)',
                                borderTopColor: 'var(--cyan)',
                                borderRadius: '50%',
                                animation: 'spin 0.8s linear infinite',
                            }} />
                            <span style={{ color: 'var(--text-secondary)', fontSize: '0.8rem', fontFamily: 'var(--font-mono)' }}>
                                Uploading…
                            </span>
                        </div>
                    ) : (
                        <>
                            <div style={{
                                fontSize: '2.4rem', marginBottom: 14,
                                filter: dragging ? 'drop-shadow(0 0 12px var(--cyan))' : 'none',
                                transition: 'filter 0.2s',
                            }}>⊞</div>
                            <div style={{
                                fontFamily: 'var(--font-display)',
                                fontSize: '1rem', fontWeight: 700, marginBottom: 8,
                                color: dragging ? 'var(--cyan)' : 'var(--text-primary)',
                            }}>
                                {dragging ? 'Release to upload' : 'Drop your file here'}
                            </div>
                            <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                                or click to browse · CSV, XLSX, XLS, TXT · max 50 MB
                            </div>
                        </>
                    )}
                </div>

                <input
                    ref={fileInputRef}
                    type="file"
                    accept=".csv,.xlsx,.xls,.txt"
                    style={{ display: 'none' }}
                    onChange={e => handleFile(e.target.files[0])}
                />

                {/* Error */}
                {error && (
                    <div style={{
                        marginBottom: 20, padding: '10px 14px',
                        background: 'var(--coral-dim)',
                        border: '1px solid rgba(255,92,92,0.2)',
                        borderRadius: 'var(--radius-md)',
                        fontSize: '0.74rem', color: 'var(--coral)',
                        fontFamily: 'var(--font-mono)',
                        animation: 'fadeSlideIn 0.2s ease',
                    }}>
                        ⚠ {error}
                    </div>
                )}

                {/* Upload history */}
                {uploads.length > 0 && (
                    <div>
                        <div style={{
                            fontSize: '0.62rem', color: 'var(--text-muted)',
                            fontFamily: 'var(--font-mono)', textTransform: 'uppercase',
                            letterSpacing: '0.1em', marginBottom: 14,
                        }}>
                            {uploads.length} uploaded file{uploads.length > 1 ? 's' : ''}
                        </div>

                        {uploads.map((u) => (
                            <div key={u.file_id} style={{
                                marginBottom: 16,
                                background: 'var(--bg-surface)',
                                border: '1px solid var(--border-bright)',
                                borderRadius: 'var(--radius-lg)',
                                overflow: 'hidden',
                                animation: 'fadeSlideIn 0.35s ease both',
                            }}>
                                {/* File header */}
                                <div style={{
                                    padding: '14px 18px',
                                    borderBottom: '1px solid var(--border)',
                                    display: 'flex', alignItems: 'center', gap: 12,
                                }}>
                                    <span style={{ fontSize: '1.4rem' }}>
                                        {fileIcon(u.content_type)}
                                    </span>
                                    <div style={{ flex: 1, minWidth: 0 }}>
                                        <div style={{
                                            fontWeight: 600, fontSize: '0.84rem',
                                            color: 'var(--text-primary)',
                                            overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap',
                                        }}>{u.original_filename}</div>
                                        <div style={{ fontSize: '0.65rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
                                            {(u.file_size_bytes / 1024).toFixed(1)} KB · {u.content_type}
                                        </div>
                                    </div>
                                    <span className="tag tag-emerald">✓ Uploaded</span>
                                </div>

                                {/* Stats */}
                                {(u.row_count != null || u.column_count != null) && (
                                    <div style={{ padding: '14px 18px' }}>
                                        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', marginBottom: 14 }}>
                                            <StatCard label="Rows" value={u.row_count?.toLocaleString()} accent="var(--cyan)" />
                                            <StatCard label="Columns" value={u.column_count} accent="var(--amber)" />
                                            <StatCard label="File ID" value={u.file_id?.slice(0, 8) + '…'} />
                                        </div>

                                        {/* Column pills */}
                                        {u.columns?.length > 0 && (
                                            <div>
                                                <div style={{ fontSize: '0.6rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)', textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: 8 }}>
                                                    Columns
                                                </div>
                                                <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                                                    {u.columns.map(col => (
                                                        <span key={col} style={{
                                                            padding: '3px 9px',
                                                            background: 'var(--bg-raised)',
                                                            border: '1px solid var(--border)',
                                                            borderRadius: 100,
                                                            fontSize: '0.66rem',
                                                            fontFamily: 'var(--font-mono)',
                                                            color: 'var(--text-secondary)',
                                                        }}>{col}</span>
                                                    ))}
                                                </div>
                                            </div>
                                        )}

                                        {/* Hint */}
                                        <div style={{
                                            marginTop: 14, padding: '8px 12px',
                                            background: 'var(--cyan-glow)',
                                            border: '1px solid var(--border-bright)',
                                            borderRadius: 'var(--radius-md)',
                                            fontSize: '0.7rem', color: 'var(--text-secondary)',
                                        }}>
                                            💡 Now go to <strong style={{ color: 'var(--cyan)' }}>Agent Chat</strong> and ask:{' '}
                                            <em style={{ color: 'var(--text-muted)' }}>
                                                "Analyse {u.original_filename} and give me a summary"
                                            </em>
                                        </div>
                                    </div>
                                )}
                            </div>
                        ))}
                    </div>
                )}
            </div>
        </div>
    )
}
