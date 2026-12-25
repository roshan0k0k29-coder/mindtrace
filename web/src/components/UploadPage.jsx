import { useRef, useState } from 'react'

export default function UploadPage({ patient, onBack }) {
  const [consented, setConsented] = useState(false)
  const [fileName, setFileName] = useState('')
  const inputRef = useRef(null)
  return <section className="page-content upload-page">
    <div className="eyebrow">{patient.label.toUpperCase()} / NEW REVIEW</div>
    <div className="page-heading"><div><h1>Prepare a conversation review</h1><p>This review would be added to {patient.label}’s history after analysis is connected.</p></div><button className="text-button" onClick={onBack}>← Back to patient history</button></div>
    <div className="upload-layout">
      <section className="upload-card">
        <div className="card-topline"><span className="file-icon">↥</span><div><h2>Choose a conversation export</h2><p>Files can be selected locally for this demo; they are not sent anywhere.</p></div></div>
        <div className="drop-zone"><div className="upload-cloud">↑</div><strong>{fileName || 'Your file will go here'}</strong><span>Choose an export from your device</span><input ref={inputRef} className="file-input" type="file" accept=".json,.html,.txt,application/json,text/plain,text/html" onChange={(event) => setFileName(event.target.files?.[0]?.name || '')} disabled={!consented} /><button disabled={!consented} onClick={() => inputRef.current?.click()} className="secondary-button">Choose file <span>↗</span></button><small>Supported exports: JSON, HTML, TXT</small></div>
        <label className="consent-row"><input type="checkbox" checked={consented} onChange={(event) => setConsented(event.target.checked)} /><span className="custom-check" /><span>I have permission to share this conversation for review, and the person has given informed consent.</span></label>
        <div className="upload-actions"><span>ML scoring and saving this review are not connected.</span><button disabled className="primary-button">Analyze conversation <span>→</span></button></div>
        <p className="no-upload-note"><span>ⓘ</span> Choosing a file only displays its name in this browser. No content is uploaded, analyzed, or saved.</p>
      </section>
      <aside className="upload-aside"><div className="aside-art"><div className="art-sheet"><span /><span /><span /><span /><b>✳</b></div><div className="art-orbit orbit-one" /><div className="art-orbit orbit-two" /></div><div className="aside-copy"><div className="eyebrow">A THOUGHTFUL REVIEW</div><h3>Context matters.</h3><p>MindTrace organizes conversation themes so a therapist can explore them with care and context.</p><div className="aside-rule" /><p className="aside-small">Always review the original conversation. Summaries are a starting point for discussion.</p></div></aside>
    </div>
    <div className="disclaimer"><span>ⓘ</span><p><strong>MindTrace is not a diagnostic tool.</strong> It offers a supplementary view of conversation themes and does not provide clinical conclusions.</p></div>
  </section>
}
