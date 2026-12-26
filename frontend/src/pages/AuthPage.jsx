import { useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { motion, useReducedMotion } from 'motion/react'
import {
  Activity, ArrowRight, Eye, EyeOff, LockKeyhole, Mail, ShieldCheck, Sparkles,
} from 'lucide-react'
import { useAuth } from '../context/useAuth'
import { mockDataNotice } from '../data/mockData'

function Brand() {
  return <><span className="brand-mark"><Activity size={19} strokeWidth={2.5} /></span><span className="brand-name">MindTrace<span>.</span></span></>
}

export default function AuthPage({ mode = 'login' }) {
  const isRegister = mode === 'register'
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [error, setError] = useState('')
  const [isEntering, setIsEntering] = useState(false)
  const [pendingUser, setPendingUser] = useState(null)
  const reduceMotion = useReducedMotion()
  const { user, signIn } = useAuth()
  const navigate = useNavigate()

  if (user) return <Navigate to="/dashboard" replace />

  function openWorkspace(nextUser) {
    signIn(nextUser?.email || 'demo@mindtrace.local', nextUser?.name || 'Demo Therapist')
    navigate('/dashboard', { replace: true, state: { fromLogin: true } })
  }

  function enterWorkspace(nextUser) {
    if (isEntering) return
    if (reduceMotion) {
      openWorkspace(nextUser)
      return
    }
    setPendingUser(nextUser)
    setIsEntering(true)
  }

  function submit(event) {
    event.preventDefault()
    setError('')
    if (!email.trim() || !password) {
      setError('Enter an email address and password to continue.')
      return
    }
    if (!/^\S+@\S+\.\S+$/.test(email.trim())) {
      setError('Enter a valid email address.')
      return
    }
    if (isRegister && !name.trim()) {
      setError('Enter your name to continue.')
      return
    }
    if (password.length < 8) {
      setError('Choose a password with at least 8 characters.')
      return
    }
    enterWorkspace({ email: email.trim(), name: name.trim() || 'Dr. Alex Rivera' })
  }

  return (
    <div className="auth-page">
      {isEntering && (
        <div className="auth-page-transition" aria-hidden="true">
          <motion.img
            className="auth-transition-logo"
            src="/logo.svg"
            alt=""
            initial={{ scale: 1, opacity: 0.9, filter: 'blur(0px)' }}
            animate={{ scale: 28, opacity: 0.12, filter: 'blur(14px)' }}
            transition={{ duration: 0.85, ease: [0.4, 0, 0.2, 1] }}
            onAnimationComplete={() => openWorkspace(pendingUser)}
          />
        </div>
      )}
      <section className="auth-visual">
        <img className="auth-background-logo" src="/logo.svg" alt="" aria-hidden="true" />
        <div className="auth-visual-top"><Brand /></div>
        <div className="auth-visual-copy">
          <div className="eyebrow auth-eyebrow"><span className="eyebrow-dot" /> Thoughtful care, clearer insights</div>
          <h1>Make every conversation <span>count.</span></h1>
          <p>A calm, considered workspace for understanding patient conversations and the moments that matter.</p>
          <div className="auth-visual-stage">
            <div className="auth-insight-map" aria-hidden="true">
              <span className="auth-map-orbit auth-map-orbit-outer" />
              <span className="auth-map-orbit auth-map-orbit-inner" />
              <span className="auth-map-core"><Sparkles size={20} /></span>
              <span className="auth-map-chip auth-map-chip-voice">VOICE</span>
              <span className="auth-map-chip auth-map-chip-pattern">PATTERN</span>
              <span className="auth-map-chip auth-map-chip-context">CONTEXT</span>
            </div>
            <div className="auth-preview">
              <div className="preview-top"><span><Sparkles size={14} /> Conversation insight</span><span className="preview-pill">Sample</span></div>
              <p>“I would like to talk about the changes I have noticed this week.”</p>
              <div className="preview-bottom"><span className="preview-bullet" /> Reflection noted <span className="preview-confidence">From conversation</span></div>
            </div>
          </div>
        </div>
        <div className="auth-visual-foot"><ShieldCheck size={15} /> Designed for authorized care teams</div>
      </section>
      <section className="auth-form-side">
        <div className="auth-form-wrap">
          <div className="auth-mobile-brand"><Brand /></div>
          <div className="auth-heading">
            <span className="auth-kicker">{isRegister ? 'GET STARTED' : 'WELCOME BACK'}</span>
            <h2>{isRegister ? 'Create your account' : 'Sign in to MindTrace'}</h2>
            <p>{isRegister ? 'Set up your therapist workspace.' : 'Your patient analysis workspace is ready.'}</p>
          </div>
          <form className="auth-form" onSubmit={submit} noValidate>
            {isRegister && (
              <label className="field-label">Full name
                <span className="input-icon-wrap"><Activity size={17} /><input value={name} onChange={(event) => setName(event.target.value)} placeholder="Your name" autoComplete="name" /></span>
              </label>
            )}
            <label className="field-label">Work email
              <span className="input-icon-wrap"><Mail size={17} /><input value={email} onChange={(event) => setEmail(event.target.value)} type="email" placeholder="you@clinic.com" autoComplete="email" /></span>
            </label>
            <label className="field-label">Password
              <span className="input-icon-wrap"><LockKeyhole size={17} /><input value={password} onChange={(event) => setPassword(event.target.value)} type={showPassword ? 'text' : 'password'} placeholder={isRegister ? 'At least 8 characters' : 'Enter your password'} autoComplete={isRegister ? 'new-password' : 'current-password'} /><button type="button" className="password-toggle" aria-label={showPassword ? 'Hide password' : 'Show password'} onClick={() => setShowPassword((value) => !value)}>{showPassword ? <EyeOff size={16} /> : <Eye size={16} />}</button></span>
            </label>
            {error && <p className="form-message form-error" role="alert">{error}</p>}
            <button className="primary-button auth-submit" type="submit" disabled={isEntering}>{isRegister ? 'Create account' : 'Sign in'} <ArrowRight size={17} /></button>
          </form>
          {!isRegister && <>
            <div className="auth-or"><span />or<span /></div>
            <button className="secondary-button demo-button" type="button" onClick={() => enterWorkspace({ name: 'Demo Therapist', email: 'demo@mindtrace.local' })} disabled={isEntering}><Sparkles size={16} /> Continue with demo access</button>
          </>}
          <p className="auth-switch">{isRegister ? 'Already have an account?' : 'New to MindTrace?'} <Link to={isRegister ? '/login' : '/register'}>{isRegister ? 'Sign in' : 'Create an account'}</Link></p>
          <div className="auth-note"><ShieldCheck size={15} /><span>{mockDataNotice}</span></div>
        </div>
      </section>
    </div>
  )
}
