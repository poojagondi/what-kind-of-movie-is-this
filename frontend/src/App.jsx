import { useState } from 'react'
import { Search, Film, AlertCircle, PlayCircle } from 'lucide-react'
import './App.css'

function App() {
  const [url, setUrl] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')

  const handleIdentify = async () => {
    if (!url) return

    setLoading(true)
    setError('')
    setResult(null)

    // In production (Vercel), we'll use a relative path that Vercel rewrites to Render
    // In development, we'll fall back to localhost
    const isProd = import.meta.env.PROD;
    const backendUrl = isProd ? '/api' : 'http://localhost:8000';

    try {
      const response = await fetch(`${backendUrl}/identify`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'bypass-tunnel-reminder': 'true', // Required by localtunnel to bypass the warning page
        },
        body: JSON.stringify({ url }),
      })

      if (!response.ok) {
        const text = await response.text()
        let msg = `Request failed (${response.status})`
        try {
          const j = JSON.parse(text)
          if (j.detail) msg += `: ${typeof j.detail === 'string' ? j.detail : JSON.stringify(j.detail)}`
        } catch {
          if (text) msg += `: ${text.slice(0, 100)}`
        }
        throw new Error(msg)
      }

      const data = await response.json()
      setResult(data)
    } catch (err) {
      setError(err.message || 'Something went wrong')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="glass-card">
      <header>
        <h1>FilmID</h1>
        <p className="subtitle">Identify movies from clips & links instantly.</p>
      </header>

      <div className="input-container">
        <input
          type="text"
          placeholder="Paste YouTube Short or Instagram link here..."
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleIdentify()}
        />
        <button onClick={handleIdentify} disabled={loading || !url}>
          {loading ? <div className="spinner" /> : <Search size={20} />}
          {loading ? 'Analyzing...' : 'Identify'}
        </button>
      </div>

      {error && (
        <div className="error-message">
          <AlertCircle size={16} inline /> {error}
        </div>
      )}

      {result && (
        <div className="result-card">
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '1rem', color: '#38bdf8' }}>
            <PlayCircle size={20} />
            <span style={{ fontWeight: 600 }}>Detected Clip:</span>
          </div>
          <h2 style={{ fontSize: '1.25rem', marginBottom: '1rem' }}>{result.title}</h2>

          {result.ai_prediction && (
            <div style={{
              background: 'linear-gradient(135deg, rgba(56,189,248,0.1) 0%, rgba(139,92,246,0.1) 100%)',
              border: '1px solid rgba(139,92,246,0.3)',
              borderRadius: '12px',
              padding: '1rem',
              marginBottom: '1.5rem',
              display: 'flex',
              alignItems: 'center',
              gap: '12px'
            }}>
              <div style={{
                background: 'linear-gradient(135deg, #38bdf8, #8b5cf6)',
                WebkitBackgroundClip: 'text',
                WebkitTextFillColor: 'transparent',
                fontWeight: 'bold',
                fontSize: '1.2rem'
              }}>
                ✨ AI Detected Movie:
              </div>
              <div style={{ fontSize: '1.2rem', fontWeight: 600 }}>
                {result.ai_prediction}
              </div>
            </div>
          )}

          {(result.frame_url || result.thumbnail) && (
            <div style={{ marginBottom: '1.5rem', borderRadius: '12px', overflow: 'hidden', border: '1px solid rgba(255,255,255,0.1)' }}>
              <img
                src={result.thumbnail || `${backendUrl}${result.frame_url}`}
                alt="Video Preview"
                style={{ width: '100%', display: 'block' }}
              />
              <div style={{ padding: '0.75rem', background: 'rgba(15,23,42,0.6)', display: 'flex', justifyContent: 'center' }}>
                <button
                  className="secondary-button"
                  onClick={() => {
                    const searchUrl = result.thumbnail
                      ? `https://www.google.com/searchbyimage?image_url=${encodeURIComponent(result.thumbnail)}`
                      : `https://www.google.com/searchbyimage?image_url=${backendUrl}${result.frame_url}`;
                    window.open(searchUrl, '_blank')
                  }}
                  style={{ padding: '0.5rem 1rem', fontSize: '0.875rem' }}
                >
                  Search by Image (AI)
                </button>
              </div>
            </div>
          )}

          {result.metadata_found ? (
            <>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '0.5rem' }}>
                <Film size={18} />
                <span style={{ fontWeight: 600 }}>Possible Films:</span>
              </div>
              <div>
                {result.possible_films.map((film, i) => (
                  <span key={i} className="tag">{film}</span>
                ))}
              </div>
            </>
          ) : (
            <p style={{ color: '#94a3b8' }}>{result.message}</p>
          )}
        </div>
      )}
    </div>
  )
}

export default App
