import { useEffect, useMemo, useState } from 'react'

const FALLBACK_TEMPLATES = [
  { id: 'fullstack', title: 'Full Stack Engineer', summary: 'React, APIs, testing, shipping.', job_description: 'Looking for a Full Stack Engineer with React, TypeScript, Node.js, REST APIs, SQL, testing, Git, Docker, and cloud deployment experience.' },
  { id: 'analyst', title: 'Product Analyst', summary: 'Metrics, dashboards, and communication.', job_description: 'We are hiring a Product Analyst with SQL, Excel, dashboarding, stakeholder communication, experimentation, and strong problem solving.' },
  { id: 'datascience', title: 'Data Scientist', summary: 'Python, ML, statistics, and storytelling.', job_description: 'Seeking a Data Scientist skilled in Python, pandas, NumPy, machine learning, statistics, SQL, model evaluation, and communicating insights.' }
]

const API_BASES = ['http://127.0.0.1:8000', 'http://localhost:8000']

async function apiFetch(path, options = {}) {
  let lastError
  for (const base of API_BASES) {
    try {
      const response = await fetch(`${base}${path}`, options)
      if (!response.ok) throw new Error(await response.text())
      return response
    } catch (error) {
      lastError = error
    }
  }
  throw lastError || new Error('API unreachable')
}

function Bar({ label, value }) {
  return (
    <div className="bar">
      <div className="bar__head">
        <span>{label}</span>
        <span>{Math.round(value)}%</span>
      </div>
      <div className="bar__track"><div className="bar__fill" style={{ width: `${value}%` }} /></div>
    </div>
  )
}

export default function App() {
  const [templates, setTemplates] = useState(FALLBACK_TEMPLATES)
  const [selectedTemplate, setSelectedTemplate] = useState(FALLBACK_TEMPLATES[0])
  const [candidateName, setCandidateName] = useState('')
  const [jobTitle, setJobTitle] = useState(FALLBACK_TEMPLATES[0].title)
  const [jobDescription, setJobDescription] = useState(FALLBACK_TEMPLATES[0].job_description)
  const [resumeMode, setResumeMode] = useState('file')
  const [resumeFile, setResumeFile] = useState(null)
  const [resumeText, setResumeText] = useState('')
  const [analysis, setAnalysis] = useState(null)
  const [history, setHistory] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    ;(async () => {
      try {
        const response = await apiFetch('/templates')
        const data = await response.json()
        if (Array.isArray(data) && data.length > 0) {
          setTemplates(data)
          setSelectedTemplate(data[0])
          setJobTitle(data[0].title)
          setJobDescription(data[0].job_description)
        }
      } catch {}
      try {
        const response = await apiFetch('/history?limit=6')
        setHistory(await response.json())
      } catch {}
    })()
  }, [])

  const score = analysis?.score || 0
  const matched = analysis?.matched_skills || []
  const missing = analysis?.missing_skills || []

  const loadTemplate = (item) => {
    setSelectedTemplate(item)
    setJobTitle(item.title)
    setJobDescription(item.job_description)
  }

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    setLoading(true)
    try {
      const form = new FormData()
      form.append('job_description', jobDescription)
      form.append('job_title', jobTitle)
      form.append('candidate_name', candidateName)
      if (resumeMode === 'file' && resumeFile) form.append('file', resumeFile)
      if (resumeMode === 'paste' && resumeText.trim()) form.append('resume_text', resumeText.trim())
      const response = await apiFetch('/analyze', { method: 'POST', body: form })
      setAnalysis(await response.json())
      const historyResponse = await apiFetch('/history?limit=6')
      setHistory(await historyResponse.json())
    } catch (err) {
      setError('Could not analyze the resume. Make sure the backend is running on port 8000.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="shell">
      <main className="app">
        <section className="hero card">
          <div>
            <p className="eyebrow">Recruiter-grade AI screening</p>
            <h1>Resume Screener</h1>
            <p className="lede">Turn resumes into shortlist-ready signals in seconds.</p>
          </div>
          <div className="score">
            <span>{Math.round(score)}</span>
            <small>Match score</small>
          </div>
        </section>

        <section className="grid">
          <form className="card form" onSubmit={submit}>
            <label>
              Candidate name
              <input value={candidateName} onChange={(e) => setCandidateName(e.target.value)} />
            </label>

            <div className="chips">
              {templates.map((item) => (
                <button type="button" key={item.id} className={selectedTemplate?.id === item.id ? 'chip active' : 'chip'} onClick={() => loadTemplate(item)}>
                  {item.title}
                </button>
              ))}
            </div>

            <label>
              Role title
              <input value={jobTitle} onChange={(e) => setJobTitle(e.target.value)} />
            </label>

            <label>
              Job description
              <textarea rows="7" value={jobDescription} onChange={(e) => setJobDescription(e.target.value)} />
            </label>

            <div className="toggle">
              <button type="button" className={resumeMode === 'file' ? 'toggle-btn active' : 'toggle-btn'} onClick={() => setResumeMode('file')}>Upload file</button>
              <button type="button" className={resumeMode === 'paste' ? 'toggle-btn active' : 'toggle-btn'} onClick={() => setResumeMode('paste')}>Paste text</button>
            </div>

            {resumeMode === 'file' ? (
              <input type="file" accept=".pdf,.docx,.txt,.md" onChange={(e) => setResumeFile(e.target.files?.[0] || null)} />
            ) : (
              <textarea rows="10" value={resumeText} onChange={(e) => setResumeText(e.target.value)} placeholder="Paste resume text here" />
            )}

            {error && <p className="error">{error}</p>}
            <button className="primary" disabled={loading}>{loading ? 'Analyzing...' : 'Run screener'}</button>
          </form>

          <aside className="card analysis">
            {analysis ? (
              <>
                <h2>{analysis.verdict}</h2>
                <p>{analysis.summary}</p>
                <Bar label="Contact" value={analysis.section_scores.contact || 0} />
                <Bar label="Structure" value={analysis.section_scores.structure || 0} />
                <Bar label="Metrics" value={analysis.section_scores.metrics || 0} />
                <Bar label="Impact" value={analysis.section_scores.impact || 0} />
                <div className="lists">
                  <div>
                    <h3>Matched</h3>
                    <p>{matched.join(', ') || 'None yet'}</p>
                  </div>
                  <div>
                    <h3>Missing</h3>
                    <p>{missing.join(', ') || 'No major gaps'}</p>
                  </div>
                </div>
              </>
            ) : (
              <p>Upload a resume and job description to see the recruiter view.</p>
            )}
          </aside>
        </section>

        <section className="card history">
          <h2>Recent screenings</h2>
          <div className="history-list">
            {history.map((item) => (
              <article key={item.id} className="history-item">
                <strong>{item.candidate_name}</strong>
                <span>{item.job_title}</span>
                <em>{Math.round(item.score)}%</em>
              </article>
            ))}
          </div>
        </section>
      </main>
    </div>
  )
}
