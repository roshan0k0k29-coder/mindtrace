import { useEffect, useMemo, useState } from 'react'
import { authenticate, createPatient, listPatients, loadPatientReviews, loadSampleData } from './data/loadSampleData.js'
import { loadWorkspace, makePatient, saveWorkspace, DEFAULT_EMAIL } from './data/workspaceStore.js'
import AccountGate from './components/AccountGate.jsx'
import AddPatientDialog from './components/AddPatientDialog.jsx'
import UploadPage from './components/UploadPage.jsx'
import Dashboard from './components/Dashboard.jsx'

const TOKEN_KEY = 'mindtrace.session.token'
const EMAIL_KEY = 'mindtrace.session.email'
const patientForUi = (item, source) => ({ ...item, id: String(item.id), label: item.label || item.alias, source })

export default function App() {
  const [sampleData, setSampleData] = useState(null)
  const [mode, setMode] = useState(() => sessionStorage.getItem(TOKEN_KEY) ? 'api' : '')
  const [token, setToken] = useState(() => sessionStorage.getItem(TOKEN_KEY) || '')
  const [email, setEmail] = useState(() => sessionStorage.getItem(EMAIL_KEY) || '')
  const [demoEmail, setDemoEmail] = useState(() => localStorage.getItem('mindtrace.demo.active-email') || DEFAULT_EMAIL)
  const [patients, setPatients] = useState([])
  const [demoWorkspace, setDemoWorkspace] = useState(null)
  const [patientId, setPatientId] = useState('')
  const [reviews, setReviews] = useState([])
  const [reviewId, setReviewId] = useState('')
  const [view, setView] = useState('history')
  const [showAddPatient, setShowAddPatient] = useState(false)
  const [loadingPatients, setLoadingPatients] = useState(false)
  const [loadingReviews, setLoadingReviews] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => { loadSampleData().then(setSampleData).catch((reason) => setError(reason.message)) }, [])

  useEffect(() => {
    if (!sampleData || !mode) return
    let cancelled = false
    setError('')
    if (mode === 'api') {
      setLoadingPatients(true)
      listPatients(token).then((items) => {
        if (cancelled) return
        const next = items.map((item) => patientForUi(item, 'api'))
        setPatients(next)
        setPatientId((current) => next.some((item) => item.id === current) ? current : next[0]?.id || '')
      }).catch((reason) => {
        if (!cancelled) setError(reason.message)
      }).finally(() => { if (!cancelled) setLoadingPatients(false) })
    } else {
      const loaded = loadWorkspace(demoEmail, sampleData)
      if (!cancelled) {
        setDemoWorkspace(loaded)
        const next = loaded.patients.map((item) => patientForUi(item, 'demo'))
        setPatients(next)
        setPatientId((current) => next.some((item) => item.id === current) ? current : next[0]?.id || '')
      }
    }
    return () => { cancelled = true }
  }, [mode, token, email, demoEmail, sampleData])

  const patient = useMemo(() => patients.find((item) => item.id === patientId) || null, [patients, patientId])

  useEffect(() => {
    if (!patient || !mode) { setReviews([]); setReviewId(''); return }
    let cancelled = false
    if (mode === 'api') {
      setLoadingReviews(true)
      loadPatientReviews(token, patient.id).then((items) => {
        if (cancelled) return
        setReviews(items)
        setReviewId((current) => items.some((item) => item.id === current) ? current : items[0]?.id || '')
      }).catch((reason) => { if (!cancelled) setError(reason.message) }).finally(() => { if (!cancelled) setLoadingReviews(false) })
    } else {
      const saved = demoWorkspace?.patients.find((item) => String(item.id) === patient.id)?.reviews || []
      setReviews(saved)
      setReviewId((current) => saved.some((item) => item.id === current) ? current : saved[0]?.id || '')
    }
    return () => { cancelled = true }
  }, [mode, token, patient?.id, demoWorkspace])

  const review = reviews.find((item) => item.id === reviewId) || reviews[0] || null

  async function handleAuthenticate(nextEmail, password, register) {
    const accessToken = await authenticate(nextEmail, password, register)
    sessionStorage.setItem(TOKEN_KEY, accessToken)
    sessionStorage.setItem(EMAIL_KEY, nextEmail)
    setToken(accessToken)
    setEmail(nextEmail)
    setMode('api')
    setPatientId('')
    setView('history')
  }

  function useDemo() {
    const nextEmail = DEFAULT_EMAIL
    localStorage.setItem('mindtrace.demo.active-email', nextEmail)
    setDemoEmail(nextEmail)
    setMode('demo')
    setPatientId('')
    setView('history')
  }

  function logout() {
    sessionStorage.removeItem(TOKEN_KEY)
    sessionStorage.removeItem(EMAIL_KEY)
    localStorage.removeItem('mindtrace.demo.active-email')
    setMode('')
    setToken('')
    setEmail('')
    setDemoWorkspace(null)
    setPatients([])
    setPatientId('')
    setReviews([])
    setError('')
    setView('history')
  }

  async function addPatient(alias) {
    if (mode === 'api') {
      const created = patientForUi(await createPatient(token, alias), 'api')
      setPatients((current) => [created, ...current])
      setPatientId(created.id)
      setReviews([])
      setReviewId('')
    } else {
      const created = makePatient(alias)
      const saved = saveWorkspace({ ...demoWorkspace, patients: [...demoWorkspace.patients, created] })
      setDemoWorkspace(saved)
      setPatients(saved.patients.map((item) => patientForUi(item, 'demo')))
      setPatientId(String(created.id))
      setReviews([])
      setReviewId('')
    }
    setShowAddPatient(false)
    setView('history')
  }

  async function refreshReviews() {
    if (!patient || mode !== 'api') return
    const items = await loadPatientReviews(token, patient.id)
    setReviews(items)
    setReviewId(items[0]?.id || '')
    setView('history')
  }

  if (!sampleData && !error) return <div className="loading">Loading sample workspace…</div>
  if (!mode) return <AccountGate onAuthenticate={handleAuthenticate} onUseDemo={useDemo} />

  return <div className="app-shell">
    <aside className="sidebar">
      <a className="brand" href="#workspace" onClick={(event) => { event.preventDefault(); setView('history') }} aria-label="MindTrace home"><span className="brand-mark"><span /></span><span>mindtrace<small>THERAPIST WORKSPACE</small></span></a>
      <div className="nav-label">YOUR WORKSPACE</div>
      <div className="workspace-email" title={mode === 'api' ? email : demoEmail}><span className="email-icon">@</span><span>{mode === 'api' ? email : demoEmail}</span><button onClick={logout} aria-label="Sign out or switch workspace" title="Sign out or switch workspace">↗</button></div>
      <div className="patient-heading"><span className="nav-label">PATIENTS</span><button className="add-patient-icon" onClick={() => setShowAddPatient(true)} aria-label="Add patient" title="Add patient">+</button></div>
      <nav className="patient-nav" aria-label="Patients">{patients.map((item) => <button key={item.id} className={item.id === patientId ? 'patient-nav-item active' : 'patient-nav-item'} onClick={() => { setPatientId(item.id); setReviewId(''); setView('history') }}><span className="patient-avatar">{item.label.slice(0, 1).toUpperCase()}</span><span className="patient-nav-copy"><strong>{item.label}</strong><small>{mode === 'demo' ? `${item.reviews.length} sample ${item.reviews.length === 1 ? 'review' : 'reviews'}` : 'Open patient history'}</small></span></button>)}</nav>
      {!loadingPatients && patients.length === 0 && <div className="sidebar-empty">Your patient list is empty. Add a patient to create a workspace for their reviews.</div>}
      <button className="add-patient-button" onClick={() => setShowAddPatient(true)}><span>+</span> Add patient</button>
      <div className="sidebar-bottom"><div className="privacy-card"><span className="privacy-icon">⌑</span><div><strong>{mode === 'api' ? 'Account data' : 'Demo data stays local'}</strong><p>{mode === 'api' ? 'Patient data is loaded from the authenticated API.' : 'Sample patient history is stored in this browser only.'}</p></div></div><div className="profile"><div className="avatar">{(mode === 'api' ? email : demoEmail).slice(0, 1).toUpperCase()}</div><div className="profile-copy"><strong>{mode === 'api' ? 'Therapist account' : 'Demo workspace'}</strong><span>{mode === 'api' ? email : demoEmail}</span></div><button className="profile-menu" onClick={logout} aria-label="Sign out">↗</button></div></div>
    </aside>
    <main className="main-area">
      <header className="topbar"><div className="breadcrumb">Workspace <span>/</span> <strong>{view === 'history' ? patient?.label || 'Patients' : 'New review'}</strong></div><div className="topbar-patients"><select aria-label="Select patient" value={patientId} onChange={(event) => { setPatientId(event.target.value); setReviewId(''); setView('history') }}><option value="">Select patient</option>{patients.map((item) => <option value={item.id} key={item.id}>{item.label}</option>)}</select><button onClick={() => setShowAddPatient(true)} aria-label="Add patient">+</button></div><div className="topbar-right"><span className="sample-pill"><span /> {mode === 'api' ? 'API connected' : 'Synthetic sample'}</span><button className="help-button" aria-label="Not a diagnostic tool" title="MindTrace is not a diagnostic tool">?</button></div></header>
      {error && <div className="app-error" role="alert">{error}</div>}
      {loadingPatients ? <div className="loading">Loading patients…</div> : !patient ? <section className="page-content empty-workspace"><div className="eyebrow">YOUR WORKSPACE</div><h1>{patients.length ? 'Choose a patient' : 'Start your patient list'}</h1><p>{patients.length ? 'Select a patient from the list to review their saved insights.' : 'Add a patient to create a separate place for their review history.'}</p><button className="primary-button" onClick={() => setShowAddPatient(true)}>Add patient <span>→</span></button></section> : view === 'upload' ? <UploadPage patient={patient} token={token} demoMode={mode === 'demo'} onBack={() => setView('history')} onComplete={refreshReviews} /> : loadingReviews ? <div className="loading">Loading saved insights…</div> : <Dashboard patient={{ ...patient, reviews }} review={review} onSelectReview={setReviewId} onNewReview={() => setView('upload')} />}
    </main>
    {showAddPatient && <AddPatientDialog onClose={() => setShowAddPatient(false)} onAdd={addPatient} />}
  </div>
}
