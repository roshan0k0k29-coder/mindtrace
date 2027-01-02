import { useState } from 'react'

export default function AccountGate({ onAuthenticate, onUseDemo }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [register, setRegister] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event) {
    event.preventDefault()
    setError('')
    setBusy(true)
    try {
      await onAuthenticate(email.trim().toLowerCase(), password, register)
    } catch (reason) {
      setError(reason.message)
    } finally {
      setBusy(false)
    }
  }

  return <main className="account-gate"><div className="gate-card"><div className="gate-brand"><span className="brand-mark"><span /></span><span>mindtrace<small>THERAPIST WORKSPACE</small></span></div><div className="eyebrow">{register ? 'CREATE A THERAPIST ACCOUNT' : 'THERAPIST SIGN IN'}</div><h1>{register ? 'Create your workspace.' : 'Welcome back.'}</h1><p>Sign in to load your patients and saved insight history from the MindTrace API.</p><form onSubmit={submit}><label htmlFor="therapist-email">Therapist email</label><input id="therapist-email" type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} required /><label htmlFor="therapist-password">Password</label><input id="therapist-password" type="password" autoComplete={register ? 'new-password' : 'current-password'} minLength={register ? 12 : undefined} value={password} onChange={(event) => setPassword(event.target.value)} required />{register && <small className="password-hint">Use at least 12 characters.</small>}<button disabled={busy} className="primary-button">{busy ? 'Connecting…' : register ? 'Create account' : 'Sign in'} <span>→</span></button>{error && <div className="form-error" role="alert">{error}</div>}</form><button className="auth-switch" onClick={() => { setRegister(!register); setError('') }}>{register ? 'Already registered? Sign in' : 'Need an account? Register'}</button><div className="gate-divider"><span>or</span></div><button className="secondary-button demo-button" onClick={onUseDemo}>Open synthetic sample demo</button><div className="gate-note"><strong>Sample demo only:</strong> patient labels and the sample review stay in this browser. Don’t enter real patient data in demo mode.</div></div></main>
}
