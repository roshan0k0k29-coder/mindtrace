import { useEffect, useRef, useState } from 'react'
import { AnimatePresence, motion, useReducedMotion } from 'motion/react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import {
  Activity, ChartNoAxesCombined, Files, Layers3, LayoutDashboard, Menu, MessagesSquare,
  Quote, Sparkles, UsersRound, Workflow, X,
} from 'lucide-react'
import { navGroups } from '../data/mockData'
import { useAuth } from '../context/useAuth'
import { Icon } from '../components/ui'

const navIcons = {
  LayoutDashboard,
  UsersRound,
  Files,
  Workflow,
  MessagesSquare,
  Sparkles,
  ChartNoAxesCombined,
  Quote,
  Layers3,
}

function SidebarContents({ close }) {
  const { user, signOut } = useAuth()
  const name = user?.name || 'Demo Therapist'
  const initials = name.split(/\s+/).map((part) => part[0]).join('').slice(0, 2).toUpperCase()
  return (
    <>
      <div className="brand">
        <NavLink to="/dashboard" className="brand-link" onClick={close}>
          <span className="brand-mark"><Activity size={19} strokeWidth={2.5} /></span>
          <span className="brand-name">MindTrace<span>.</span></span>
        </NavLink>
        <button className="icon-button sidebar-close" onClick={close} aria-label="Close navigation"><X size={18} /></button>
      </div>
      <div className="workspace-switcher">
        <span className="workspace-avatar">C</span>
        <span className="workspace-copy"><strong>Care workspace</strong><small>Therapist account</small></span>
        <Icon name="ChevronDown" size={15} />
      </div>
      <nav className="side-nav" aria-label="Main navigation">
        {navGroups.map((group) => (
          <div className="nav-group" key={group.label}>
            <div className="nav-heading">{group.label}</div>
            {group.items.map((item) => {
              const ItemIcon = navIcons[item.icon]
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to === '/dashboard'}
                  onClick={close}
                  className={({ isActive }) => `nav-link dashboard-nav-link ${isActive ? 'nav-link-active' : ''}`}
                >
                  <ItemIcon size={17} strokeWidth={1.8} />
                  <span>{item.label}</span>
                  {item.count && <span className="nav-count">{item.count}</span>}
                </NavLink>
              )
            })}
          </div>
        ))}
      </nav>
      <div className="sidebar-footer">
        <div className="privacy-card">
          <span className="privacy-icon"><Icon name="ShieldCheck" size={16} /></span>
          <span><strong>Private workspace</strong><small>Demo data only</small></span>
        </div>
        <button className="profile-button" onClick={signOut} title="Sign out">
          <span className="profile-avatar">{initials}</span>
          <span className="profile-copy"><strong>{name}</strong><small>Therapist</small></span>
          <Icon name="ChevronDown" size={15} />
        </button>
      </div>
    </>
  )
}

export default function AppShell() {
  const location = useLocation()
  const [showEntryLogo, setShowEntryLogo] = useState(() => location.state?.fromLogin === true)
  const reduceMotion = useReducedMotion()
  const [menuOpen, setMenuOpen] = useState(false)
  const [search, setSearch] = useState('')
  const [searchOpen, setSearchOpen] = useState(false)
  const searchInput = useRef(null)
  const navigate = useNavigate()
  const { signOut, user } = useAuth()
  const initials = (user?.name || 'Demo Therapist').split(/\s+/).map((part) => part[0]).join('').slice(0, 2).toUpperCase()
  const currentLink = navGroups.flatMap((group) => group.items).find((item) => (
    item.to === '/dashboard' ? location.pathname === item.to : location.pathname.startsWith(item.to)
  ))

  useEffect(() => {
    if (searchOpen) searchInput.current?.focus()
  }, [searchOpen])

  function submitSearch(event) {
    event.preventDefault()
    navigate(`/patients${search.trim() ? `?search=${encodeURIComponent(search.trim())}` : ''}`)
    setMenuOpen(false)
    setSearchOpen(false)
  }

  return (
    <div className="app-shell">
      {showEntryLogo && (
        <div className="dashboard-entry-transition" aria-hidden="true">
          <motion.img
            className="dashboard-entry-logo"
            src="/logo.svg"
            alt=""
            initial={reduceMotion ? false : { scale: 28, opacity: 0.12, filter: 'blur(14px)' }}
            animate={{ scale: 1, opacity: 0.12, filter: 'blur(6px)' }}
            transition={{ duration: reduceMotion ? 0 : 1.15, ease: [0.22, 1, 0.36, 1] }}
            onAnimationComplete={() => setShowEntryLogo(false)}
          />
        </div>
      )}
      <img className="dashboard-background-logo" src="/logo.svg" alt="" aria-hidden="true" />
      {menuOpen && <button className="sidebar-scrim" aria-label="Close navigation" onClick={() => setMenuOpen(false)} />}
      <aside className={`sidebar ${menuOpen ? 'sidebar-open' : ''}`}>
        <SidebarContents close={() => setMenuOpen(false)} />
      </aside>
      <main className="main-shell">
        <header className="topbar dashboard-navbar">
          <div className="topbar-left">
            <button className="icon-button mobile-menu" aria-label="Open navigation" onClick={() => setMenuOpen(true)}><Menu size={20} /></button>
            <div className="breadcrumb"><span>Workspace</span><span className="breadcrumb-slash">/</span><strong>{currentLink?.label || 'Overview'}</strong></div>
          </div>
          <div className="topbar-actions">
            <form className={`global-search ${searchOpen ? 'global-search-open' : ''}`} onSubmit={submitSearch}>
              <button type="button" className="search-trigger" aria-label="Search patients" onClick={() => setSearchOpen(true)}><Icon name="Search" size={16} /></button>
              <input ref={searchInput} aria-label="Search patients" placeholder="Search patients..." value={search} onChange={(event) => setSearch(event.target.value)} />
              <kbd>⌘ K</kbd>
            </form>
            <button className="icon-button notification-button" aria-label="Notifications" title="No new notifications"><Icon name="Bell" size={18} /><i /></button>
            <span className="topbar-divider" />
            <button className="topbar-user" onClick={() => { signOut(); navigate('/login', { replace: true }) }} title="Sign out">
              <span className="profile-avatar profile-avatar-small">{initials}</span><Icon name="ChevronDown" size={14} />
            </button>
          </div>
        </header>
        <div className="demo-notice"><Icon name="AlertCircle" size={15} /><span><strong>Demo mode:</strong> sample records are local only; no backend is connected.</span></div>
        <div className="page-content">
          <AnimatePresence mode="wait" initial={false}>
            <motion.div
              className="page-route-transition"
              key={location.pathname}
              initial={reduceMotion ? false : { opacity: 0, y: 14, filter: 'blur(5px)' }}
              animate={{ opacity: 1, y: 0, filter: 'blur(0px)' }}
              exit={reduceMotion ? undefined : { opacity: 0, y: -10, filter: 'blur(4px)' }}
              transition={{ duration: reduceMotion ? 0 : 0.28, ease: 'easeOut' }}
            >
              <Outlet />
            </motion.div>
          </AnimatePresence>
        </div>
        <footer className="app-footer"><span>© 2026 MindTrace</span><span>Patient conversation analysis · Demo workspace</span></footer>
      </main>
    </div>
  )
}
