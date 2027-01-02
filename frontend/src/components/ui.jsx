import {
  Activity, AlertCircle, ArrowDownRight, ArrowRight, ArrowUpRight, AudioLines, BadgeCheck, Bell,
  Check, CheckCircle2, ChevronDown, ChevronLeft, ChevronRight, CircleHelp, Clock3, Download,
  FileAudio2, FileCheck2, FileText, Filter, FolderOpen, HeartPulse, LoaderCircle, LockKeyhole,
  LogOut, Menu, MoreHorizontal, Plus, Search, Settings2, ShieldCheck, Sparkles, Upload,
  UserRound, UserRoundPlus, UsersRound, X,
} from 'lucide-react'

const icons = {
  Activity, AlertCircle, ArrowDownRight, ArrowRight, ArrowUpRight, AudioLines, BadgeCheck, Bell,
  Check, CheckCircle2, ChevronDown, ChevronLeft, ChevronRight, CircleHelp, Clock3, Download,
  FileAudio2, FileCheck2, FileText, Filter, FolderOpen, HeartPulse, LoaderCircle, LockKeyhole,
  LogOut, Menu, MoreHorizontal, Plus, Search, Settings2, ShieldCheck, Sparkles, Upload,
  UserRound, UserRoundPlus, UsersRound, X,
}

export function Icon({ name, size = 18, ...props }) {
  const Component = icons[name] || Activity
  return <Component size={size} strokeWidth={1.8} aria-hidden="true" {...props} />
}

export function Avatar({ initials, color = 'violet', size = 'md' }) {
  return <span className={`avatar avatar-${color} avatar-${size}`}>{initials}</span>
}

export function StatusBadge({ status }) {
  const style = status.toLowerCase().replaceAll(' ', '-')
  return <span className={`status-badge status-${style}`}><span className="status-dot" />{status}</span>
}

export function PageHeading({ eyebrow, title, description, actions }) {
  return (
    <div className="page-heading page-header">
      <div>
        {eyebrow && <div className="eyebrow">{eyebrow}</div>}
        <h1>{title}</h1>
        {description && <p>{description}</p>}
      </div>
      {actions && <div className="heading-actions">{actions}</div>}
    </div>
  )
}

export function Button({ children, variant = 'primary', icon, className = '', ...props }) {
  return (
    <button className={`button button-${variant} ${className}`} {...props}>
      {icon && <Icon name={icon} size={16} />}
      {children}
    </button>
  )
}

export function SearchField({ value, onChange, placeholder = 'Search...', className = '' }) {
  return (
    <label className={`search-field ${className}`}>
      <Icon name="Search" size={17} />
      <input value={value} onChange={(event) => onChange(event.target.value)} placeholder={placeholder} />
      {value && <button type="button" className="search-clear" onClick={() => onChange('')} aria-label="Clear search"><Icon name="X" size={15} /></button>}
    </label>
  )
}

export function Modal({ title, description, onClose, children }) {
  return (
    <div className="modal-backdrop" role="presentation" onMouseDown={(event) => event.target === event.currentTarget && onClose()}>
      <section className="modal-panel" role="dialog" aria-modal="true" aria-labelledby="modal-title">
        <div className="modal-heading">
          <div><h2 id="modal-title">{title}</h2>{description && <p>{description}</p>}</div>
          <button className="icon-button" onClick={onClose} aria-label="Close"><Icon name="X" /></button>
        </div>
        {children}
      </section>
    </div>
  )
}

export function EmptyState({ title, description, action }) {
  return <div className="empty-state"><span className="empty-icon"><Icon name="FolderOpen" size={22} /></span><h3>{title}</h3><p>{description}</p>{action}</div>
}

export function ProgressBar({ value, tone = 'purple' }) {
  return <span className={`progress-track progress-${tone}`}><span style={{ width: `${Math.max(0, Math.min(value, 100))}%` }} /></span>
}
