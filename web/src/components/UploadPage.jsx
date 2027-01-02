import { useRef, useState } from 'react'
import { getJob, startJob, uploadConversation } from '../data/loadSampleData.js'

const wait = (milliseconds) => new Promise((resolve) => setTimeout(resolve, milliseconds))

export default function UploadPage({ patient, token, demoMode, onBack, onComplete }) {
  const [consented, setConsented] = useState(false)
  const [file, setFile] = useState(null)
  const [platform, setPlatform] = useState('chatgpt')
  const [busy, setBusy] = useState(false)
  const [progress, setProgress] = useState(null)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const inputRef = useRef(null)

  async function submit() {
    if (demoMode || !file || !consented) return
    setBusy(true)
    setError('')
    setMessage('Uploading the export…')
    try {
      const upload = await uploadConversation(token, { patientId: patient.id, platform, file })
      setMessage('Upload received. Starting an analysis job…')
      const started = await startJob(token, upload.upload_id)
      setProgress(started)
      setMessage(`Job ${started.job_id} is ${started.status}.`)
      if (started.status === 'failed') throw new Error(started.error || 'The analysis job failed.')
      let current = started
      for (let attempt = 0; current.status !== 'done' && attempt < 60; attempt += 1) {
        await wait(2000)
        current = await getJob(token, started.job_id)
        setProgress(current)
        setMessage(`Job ${current.job_id}: ${current.status} (${current.progress}%).`)
        if (current.status === 'failed') throw new Error(current.error || 'The analysis job failed.')
      }
      if (current.status === 'done') {
        await onComplete()
        setMessage('Job finished. Refreshed the patient insight history.')
      } else {
        setMessage('The job is still processing. You can return to this patient’s history and refresh later.')
      }
    } catch (reason) {
      setError(reason.message)
    } finally {
      setBusy(false)
    }
  }

  return <section className="page-content upload-page">
    <div className="eyebrow">{patient.label.toUpperCase()} / NEW REVIEW</div>
    <div className="page-heading"><div><h1>Prepare a conversation review</h1><p>Upload a ChatGPT, Claude, or Gemini export for {patient.label}.</p></div><button className="text-button" disabled={busy} onClick={onBack}>← Back to patient history</button></div>
    <div className="upload-layout">
      <section className="upload-card">
        <div className="card-topline"><span className="file-icon">↥</span><div><h2>Choose a conversation export</h2><p>Accepted formats: JSON or ZIP. Choose the service the export came from.</p></div></div>
        <label className="platform-field" htmlFor="export-platform">Export platform<select id="export-platform" value={platform} onChange={(event) => setPlatform(event.target.value)} disabled={busy || demoMode}><option value="chatgpt">ChatGPT</option><option value="claude">Claude</option><option value="gemini">Gemini</option></select></label>
        <div className="drop-zone"><div className="upload-cloud">↑</div><strong>{file?.name || 'Choose an export file'}</strong><span>{file ? `${(file.size / (1024 * 1024)).toFixed(2)} MB selected` : 'JSON or ZIP from the selected service'}</span><input ref={inputRef} className="file-input" type="file" accept=".json,.zip,application/json,application/zip" onChange={(event) => { setFile(event.target.files?.[0] || null); setMessage(''); setError('') }} disabled={!consented || busy || demoMode} /><button disabled={!consented || busy || demoMode} onClick={() => inputRef.current?.click()} className="secondary-button">Choose file <span>↗</span></button><small>Maximum file size is 50 MB</small></div>
        <label className="consent-row"><input type="checkbox" checked={consented} onChange={(event) => setConsented(event.target.checked)} disabled={busy || demoMode} /><span className="custom-check" /><span>I have permission to share this conversation for review, and the person has given informed consent.</span></label>
        <div className="upload-actions"><span>{demoMode ? 'The synthetic demo cannot upload or analyze files.' : progress ? `Job status: ${progress.status} · ${progress.progress}%` : 'The API will accept the file and create a processing job.'}</span><button disabled={demoMode || !file || !consented || busy} onClick={submit} className="primary-button">{busy ? 'Processing…' : 'Upload and analyze'} <span>→</span></button></div>
        {message && <p className="upload-status" role="status">{message}</p>}{error && <p className="upload-error" role="alert">{error}</p>}
        <p className="no-upload-note"><span>ⓘ</span> Upload sends this selected file to the configured MindTrace API for the chosen patient. Analysis depends on a worker processing the job.</p>
      </section>
      <aside className="upload-aside"><div className="aside-art"><div className="art-sheet"><span /><span /><span /><span /><b>✳</b></div><div className="art-orbit orbit-one" /><div className="art-orbit orbit-two" /></div><div className="aside-copy"><div className="eyebrow">A THOUGHTFUL REVIEW</div><h3>Context matters.</h3><p>MindTrace organizes conversation themes so a therapist can explore them with care and context.</p><div className="aside-rule" /><p className="aside-small">Always review the original conversation. Summaries are a starting point for discussion.</p></div></aside>
    </div>
    <div className="disclaimer"><span>ⓘ</span><p><strong>MindTrace is not a diagnostic tool.</strong> It offers a supplementary view of conversation themes and does not provide clinical conclusions.</p></div>
  </section>
}
