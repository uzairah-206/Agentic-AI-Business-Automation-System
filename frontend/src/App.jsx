// frontend/src/App.jsx
import { useState, useEffect } from 'react'
import Sidebar from './components/Sidebar.jsx'
import Header from './components/Header.jsx'
import ChatPanel from './components/ChatPanel.jsx'
import UploadPanel from './components/UploadPanel.jsx'
import HistoryPanel from './components/HistoryPanel.jsx'
import PredictPanel from './components/PredictPanel.jsx'
import HealthPanel from './components/HealthPanel.jsx'
import { getHealth } from './utils/api.js'

export default function App() {
    const [page, setPage] = useState('chat')
    const [sessionId, setSessionId] = useState(null)
    const [health, setHealth] = useState(null)

    // Poll health every 30s for the sidebar indicator
    useEffect(() => {
        const check = async () => {
            try { setHealth(await getHealth()) } catch { setHealth({ status: 'unreachable' }) }
        }
        check()
        const t = setInterval(check, 30000)
        return () => clearInterval(t)
    }, [])

    return (
        <div style={{
            display: 'flex',
            height: '100vh',
            overflow: 'hidden',
            background: 'var(--bg-void)',
        }}>
            {/* Sidebar */}
            <Sidebar active={page} onNav={setPage} health={health} />

            {/* Main content */}
            <div style={{ flex: 1, display: 'flex', flexDirection: 'column', minWidth: 0, overflow: 'hidden' }}>
                <Header page={page} sessionId={sessionId} />

                <main style={{ flex: 1, overflow: 'hidden' }}>
                    {/* Wrap in key so each panel mounts fresh */}
                    <div key={page} style={{ height: '100%', animation: 'fadeSlideIn 0.25s ease' }}>
                        {page === 'chat' ? (
                            <ChatPanel
                                sessionId={sessionId}
                                onSessionChange={setSessionId}
                            />
                        ) : page === 'upload' ? (
                            <UploadPanel sessionId={sessionId} />
                        ) : page === 'history' ? (
                            <HistoryPanel sessionId={sessionId} />
                        ) : page === 'predict' ? (
                            <PredictPanel />
                        ) : (
                            <HealthPanel />
                        )}
                    </div>
                </main>
            </div>
        </div>
    )
}
