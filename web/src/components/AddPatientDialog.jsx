import { useState } from 'react'

export default function AddPatientDialog({ onClose, onAdd }) {
  const [label, setLabel] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event) {
    event.preventDefault()
    if (!label.trim()) { setError('Enter a patient label or code.'); return }
    setBusy(true)
    setError('')
    try { await onAdd(label.trim()) } catch (reason) { setError(reason.message) } finally { setBusy(false) }
  }

  return <div className="modal-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget && !busy) onClose() }}><section className="patient-modal" role="dialog" aria-modal="true" aria-labelledby="add-patient-title"><button className="modal-close" aria-label="Close" disabled={busy} onClick={onClose}>×</button><div className="eyebrow">PATIENT LIST</div><h2 id="add-patient-title">Add a patient</h2><p>Create a separate space for this patient's saved reviews.</p><form onSubmit={submit}><label htmlFor="patient-label">Patient alias</label><input autoFocus id="patient-label" value={label} onChange={(event) => { setLabel(event.target.value); setError('') }} placeholder="For example, Patient 02" maxLength={60} /><small>Use a project alias and avoid unnecessary identifying details.</small>{error && <div className="form-error" role="alert">{error}</div>}<div className="modal-actions"><button type="button" className="secondary-button" disabled={busy} onClick={onClose}>Cancel</button><button disabled={busy} className="primary-button">{busy ? 'Saving…' : 'Add patient'} <span>→</span></button></div></form></section></div>
}
