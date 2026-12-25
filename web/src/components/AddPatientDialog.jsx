import { useState } from 'react'

export default function AddPatientDialog({ onClose, onAdd }) {
  const [label, setLabel] = useState('')
  const [error, setError] = useState('')

  function submit(event) {
    event.preventDefault()
    if (!label.trim()) { setError('Enter a patient label or code.'); return }
    onAdd(label.trim())
  }

  return <div className="modal-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose() }}><section className="patient-modal" role="dialog" aria-modal="true" aria-labelledby="add-patient-title"><button className="modal-close" aria-label="Close" onClick={onClose}>×</button><div className="eyebrow">PATIENT LIST</div><h2 id="add-patient-title">Add a patient</h2><p>Create a separate space for this patient's saved reviews.</p><form onSubmit={submit}><label htmlFor="patient-label">Patient label or code</label><input autoFocus id="patient-label" value={label} onChange={(event) => { setLabel(event.target.value); setError('') }} placeholder="For example, Patient 02" maxLength={60} /><small>For this browser demo, use a fictional label. Avoid real names or personal details.</small>{error && <div className="form-error">{error}</div>}<div className="modal-actions"><button type="button" className="secondary-button" onClick={onClose}>Cancel</button><button className="primary-button">Add patient <span>→</span></button></div></form></section></div>
}
