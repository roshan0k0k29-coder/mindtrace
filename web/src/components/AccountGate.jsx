import { useState } from 'react'

export default function AccountGate({ onEnter }) {
  const [email, setEmail] = useState('therapist@mindtrace.demo')
  const [error, setError] = useState('')

  function submit(event) {
    event.preventDefault()
    const normalized = email.trim().toLowerCase()
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(normalized)) {
      setError('Enter a valid email address to open its demo workspace.')
      return
    }
    onEnter(normalized)
  }

  return <main className="account-gate"><div className="gate-card"><div className="gate-brand"><span className="brand-mark"><span /></span><span>mindtrace<small>THERAPIST WORKSPACE</small></span></div><div className="eyebrow">YOUR WORKSPACE</div><h1>Pick up where you left off.</h1><p>Enter the therapist email for this demo workspace. Its patient list and sample review history are saved in this browser.</p><form onSubmit={submit}><label htmlFor="therapist-email">Therapist email</label><input id="therapist-email" type="email" autoComplete="email" value={email} onChange={(event) => { setEmail(event.target.value); setError('') }} required /><button className="primary-button">Open workspace <span>→</span></button>{error && <div className="form-error" role="alert">{error}</div>}</form><div className="gate-note"><strong>Demo only:</strong> email is a local workspace label, not a secure login. Do not enter real patient information.</div></div></main>
}
