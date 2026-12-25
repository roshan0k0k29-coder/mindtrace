import { useEffect, useMemo, useState } from 'react'
import { loadSampleData } from './data/loadSampleData.js'
import { loadWorkspace, makePatient, saveWorkspace } from './data/workspaceStore.js'
import AccountGate from './components/AccountGate.jsx'
import AddPatientDialog from './components/AddPatientDialog.jsx'
import UploadPage from './components/UploadPage.jsx'
import Dashboard from './components/Dashboard.jsx'

export default function App() {
  const [sampleData, setSampleData] = useState(null)
  const [email, setEmail] = useState(() => localStorage.getItem('mindtrace.demo.active-email') || '')
  const [workspace, setWorkspace] = useState(null)
  const [patientId, setPatientId] = useState('')
  const [reviewId, setReviewId] = useState('')
  const [view, setView] = useState('history')
  const [showAddPatient, setShowAddPatient] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => { loadSampleData().then(setSampleData).catch((reason) => setError(reason.message)) }, [])
  useEffect(() => {
    if (!sampleData || !email) return
    const loaded = loadWorkspace(email, sampleData)
    setWorkspace(loaded)
    const firstPatient = loaded.patients[0]
    setPatientId((current) => loaded.patients.some((patient) => patient.id === current) ? current : firstPatient?.id || '')
    setReviewId(firstPatient?.reviews[0]?.id || '')
  }, [sampleData, email])

  const patient = useMemo(() => workspace?.patients.find((item) => item.id === patientId) || null, [workspace, patientId])
  const review = patient?.reviews.find((item) => item.id === reviewId) || patient?.reviews[0] || null

  function enterWorkspace(nextEmail) {
    localStorage.setItem('mindtrace.demo.active-email', nextEmail)
    setEmail(nextEmail)
  }

  function switchAccount() {
    localStorage.removeItem('mindtrace.demo.active-email')
    setEmail('')
    setWorkspace(null)
    setPatientId('')
    setReviewId('')
    setView('history')
  }

  function addPatient(label) {
    const nextPatient = makePatient(label)
    const nextWorkspace = saveWorkspace({ ...workspace, patients: [...workspace.patients, nextPatient] })
    setWorkspace(nextWorkspace)
    setPatientId(nextPatient.id)
    setReviewId('')
    setShowAddPatient(false)
    setView('history')
  }

  if (!sampleData && !error) return <div className="loading">Loading sample workspace…</div>
  if (error) return <div className="load-error" role="alert">Could not load the sample data: {error}</div>
  if (!email || !workspace) return <AccountGate onEnter={enterWorkspace} />

  return <div className="app-shell">
    <aside className="sidebar">
      <a className="brand" href="#workspace" onClick={(event) => { event.preventDefault(); setView('history') }} aria-label="MindTrace home"><span className="brand-mark"><span /></span><span>mindtrace<small>THERAPIST WORKSPACE</small></span></a>
      <div className="nav-label">YOUR WORKSPACE</div>
      <div className="workspace-email" title={email}><span className="email-icon">@</span><span>{email}</span><button onClick={switchAccount} aria-label="Switch therapist email" title="Switch therapist email">⌄</button></div>
      <div className="patient-heading"><span className="nav-label">PATIENTS</span><button className="add-patient-icon" onClick={() => setShowAddPatient(true)} aria-label="Add patient" title="Add patient">+</button></div>
      <nav className="patient-nav" aria-label="Patients">{workspace.patients.map((item) => <button key={item.id} className={item.id === patientId ? 'patient-nav-item active' : 'patient-nav-item'} onClick={() => { setPatientId(item.id); setReviewId(item.reviews[0]?.id || ''); setView('history') }}><span className="patient-avatar">{item.label.slice(0, 1).toUpperCase()}</span><span className="patient-nav-copy"><strong>{item.label}</strong><small>{item.reviews.length} saved {item.reviews.length === 1 ? 'review' : 'reviews'}</small></span></button>)}</nav>
      {workspace.patients.length === 0 && <div className="sidebar-empty">Your patient list is empty. Add a patient to create a workspace for their reviews.</div>}
      <button className="add-patient-button" onClick={() => setShowAddPatient(true)}><span>+</span> Add patient</button>
      <div className="sidebar-bottom"><div className="privacy-card"><span className="privacy-icon">⌑</span><div><strong>Demo data stays local</strong><p>This prototype saves labels and sample history in this browser only.</p></div></div><div className="profile"><div className="avatar">{email.slice(0, 1).toUpperCase()}</div><div className="profile-copy"><strong>Therapist workspace</strong><span>{email}</span></div><button className="profile-menu" onClick={switchAccount} aria-label="Switch therapist email">↗</button></div></div>
    </aside>
    <main className="main-area">
      <header className="topbar"><div className="breadcrumb">Workspace <span>/</span> <strong>{view === 'history' ? patient?.label || 'Patients' : 'New review'}</strong></div><div className="topbar-patients"><select aria-label="Select patient" value={patientId} onChange={(event) => { const next = workspace.patients.find((item) => item.id === event.target.value); setPatientId(event.target.value); setReviewId(next?.reviews[0]?.id || ''); setView('history') }}><option value="">Select patient</option>{workspace.patients.map((item) => <option value={item.id} key={item.id}>{item.label}</option>)}</select><button onClick={() => setShowAddPatient(true)} aria-label="Add patient">+</button></div><div className="topbar-right"><span className="sample-pill"><span /> Local demo workspace</span><button className="help-button" aria-label="Not a diagnostic tool" title="MindTrace is not a diagnostic tool">?</button></div></header>
      {!patient ? <section className="page-content empty-workspace"><div className="eyebrow">YOUR WORKSPACE</div><h1>Start your patient list</h1><p>Add a patient label to create a separate place for their review history.</p><button className="primary-button" onClick={() => setShowAddPatient(true)}>Add patient <span>→</span></button></section> : view === 'upload' ? <UploadPage patient={patient} onBack={() => setView('history')} /> : <Dashboard patient={patient} review={review} onSelectReview={setReviewId} onNewReview={() => setView('upload')} onAddPatient={() => setShowAddPatient(true)} />}
    </main>
    {showAddPatient && <AddPatientDialog onClose={() => setShowAddPatient(false)} onAdd={addPatient} />}
  </div>
}
